"""A2 small test: the stored evidence of the sample read twice, DEXRAG_CASES off (control) and on. No retrieval.

  laptop  python -m eval.a2.run rows ROWS.jsonl            the sample's stored rows with their questions
          python -m eval.a2.run requests ROWS.jsonl        which control requests differ from the stored ones -> control.json
          python -m eval.a2.run replay ROWS.jsonl OUT      no model: off = stored outputs, on = same outputs through the switch
  host    python -m eval.a2.run host DEADLINE              starts vLLM, runs both arms into dev/, stops vLLM
                                                           (gpu_a2.sh then stops the host)

off: the stored output where the request is the stored one, a new one where it differs (control.json) and for the
targets. on: a new output where the request changes with the switch; elsewhere the off arm's output. With a model both
arms also ask the controller and go out as the release sends them (DEXRAG_HR=1)."""
import json
import os
import signal
import subprocess as sp
import sys
import time
import urllib.request
from collections import Counter
from functools import partial
from multiprocessing import get_context
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.update(DEXRAG_MVP="3", DEXRAG_HR="0", DEXRAG_EVCTX="1", DEXRAG_EVQUOTE="1", DEXRAG_TWIN="0", DEXRAG_ROUTE="rule")
from eval.replay import reader, replay as r  # noqa: E402

HERE = Path(__file__).resolve().parent
RAG = Path("/data/Dexmart/rag/gpu_job")
STORED = {"dev": (RAG / "value-v1b/v1/replay/matrix.jsonl", RAG / "value-v1b/gate/questions.jsonl"),
          "g5": (Path("/data/gate5-sealed/run/out/g5_facts/matrix.jsonl"), Path("/data/gate5-sealed/facts.jsonl"))}
DEMO = RAG / "sys1/demo"
DEMO_AT = {"pd-15": "2026-12-21T07:13:40.734Z", "pd-18": "2026-12-21T07:14:06.659Z"}  # the records the ledger judged
MODEL = reader.VALUE["v1"]
ON = r.mvp4.CASES_SCHEMA
UNREAD = "{}"  # stands for a reply cut off or unreadable: the release finds no answer in it


def read(path):
    return [json.loads(x) for x in Path(path).read_text("utf-8").splitlines() if x.strip()]


def sample():
    return json.loads((HERE / "sample.json").read_text("utf-8"))


def stored_rows():
    groups = {}
    for name, ids in sample().items():
        for i in ids:
            groups.setdefault(i, []).append(name)
    out = {}
    for matrix, questions in STORED.values():
        qs = {q["id"]: q for q in read(questions)}
        for row in read(matrix):
            if (i := row["id"]) in groups:
                q = qs[i]
                out[i] = {"id": i, "groups": groups[i], "question": q["question"], "expected": q.get("expected") or q.get("answer") or q.get("answer_value"),
                          "gold": q.get("gold") or q.get("evidence"), "prompt_sha256": row.get("prompt_sha256"),
                          "ctl": row["reply"]["flow"] if "reason" in row["reply"]["flow"] else None, "fact": row["fact"]}
    probes = {p["id"]: p for name in ("probe-drives", "probe-protocol") for p in read(DEMO / f"{name}.jsonl")}
    for rec in read(DEMO / "records-20261221-175606/var/lib/dexmart-rag/logs/req-2026-12-21.jsonl"):
        for i, at in DEMO_AT.items():
            if rec.get("ts_start") == at and rec.get("question") == probes[i]["question"]:
                out[i] = {"id": i, "groups": groups[i], "question": rec["question_asked"] or rec["question"], "expected": probes[i]["expect"], "gold": None,
                          "prompt_sha256": None, "ctl": rec["flow"], "fact": {"status": rec["trace"]["status"], "model": rec["model"], "trace": rec["trace"]}}
    if missing := groups.keys() - out.keys():
        sys.exit(f"no stored row: {sorted(missing)}")
    return [out[i] for i in groups]


def release(row, fact, url, titles_engine):
    """The reply as the release sends it, with the controller's choice on this fact reply (a stored one without a model)."""
    ctl = None if url else row["ctl"] or {"next": "finish", "reason": ""}
    with patch.dict(os.environ, DEXRAG_HR="1"):
        return r.flow.ask(titles_engine, row["question"], fact=fact, ctl=ctl)


def run_one(row):
    """One question in one arm; `prior`: the output to use where this arm sends no request of its own."""
    arm, chunks, titles, url, endpoint, control, prior = _context
    live, unread = [], []

    def ask_model(payload):
        try:
            return r.checked_content(endpoint(**payload))
        except (r.CompletionError, r.ContextLimit) as exc:  # the model's own failure; a broken connection stays an error
            unread.append(str(exc))
            return UNREAD

    def call(**payload):
        changed = payload["response_format"]["json_schema"]["schema"] is ON
        if endpoint and (changed if arm == "on" else row["id"] in control):
            live.append(1)
            return ask_model(payload)
        out = prior[row["id"]] if prior else row["fact"]["trace"]["llm_raw"]
        if out == UNREAD:
            unread.append("as in the off arm")
        return out

    # run_row reads fact, id and the choice; the controller runs below, on the new fact reply
    stored = {"id": row["id"], "fact": row["fact"], "reply": {"flow": {"next": "finish", "reason": ""}}}
    try:
        with patch.dict(os.environ, DEXRAG_CASES="1" if arm == "on" else "0"), patch.object(r.infer_scope, "hr_on", lambda: True):
            got = r.run_row(stored, row["question"], chunks, call, MODEL.repo, "off", titles=titles)
            if "missing" in got:
                return {"id": row["id"], "error": f"passages missing: {got['missing']}"}
            engine = SimpleNamespace(replay=None, model_name="replay", llm_url=url, llm_model=MODEL.repo, rule=r.assemble.retrieve.Analyzer(r.assemble.retrieve.DEFAULT))
            reply = release(row, got["fact"], url, engine)
    except Exception as exc:  # noqa: BLE001 -- one question never ends the run; score.py refuses a run with errors
        return {"id": row["id"], "error": repr(exc)}
    return {"id": row["id"], "arm": arm, "live": bool(live), "wall_s": got["wall_s"], "prompt_sha256": got["prompt_sha256"], "fact": got["fact"], "reply": reply} | ({"no_answer": unread[0]} if unread else {})


def run_arm(arm, rows, out, index_root, *, endpoint=None, url=None, control=(), prior=None, workers=1, deadline=None):
    global _context
    out.parent.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    with r.assemble.other_index(index_root) as chunks, \
         patch.object(r.assemble.retrieve.benchmark, "CHUNKS", index_root / "index_mvp3/chunks.jsonl"), out.open("x", encoding="utf-8") as f:
        _context = (arm, chunks, {c["doc_id"]: c["title"] for c in chunks.values()}, url, endpoint, set(control), prior)
        pool = get_context("fork").Pool(workers) if workers > 1 else None
        try:
            for got in pool.imap(run_one, rows) if pool else map(run_one, rows):
                counts["errors" if "error" in got else "live" if got["live"] else "stored"] += 1
                counts["no_answer"] += "no_answer" in got
                counts["controller_failed"] += (got.get("reply", {}).get("flow") or {}).get("reason") == "controller_failed"
                print(json.dumps(got, ensure_ascii=False), file=f, flush=True)
                if deadline and time.time() > deadline:
                    raise SystemExit("deadline")
        finally:
            if pool:
                pool.terminate()
    print(arm, dict(counts), flush=True)
    return counts


def raws(path):
    return {x["id"]: x["fact"]["trace"].get("llm_raw") for x in read(path) if "fact" in x}


def requests(rows, index_root):
    """The off arm's prompt hash against the stored one; a row without one is compared by hashes(), run on its own engine."""
    out = []
    own = HERE / "g5_prompt_sha256.json"  # id -> hash of the request fd1471b (the engine of the G5 run) builds
    known = json.loads(own.read_text()) if own.exists() else {}
    for row, sha in zip(rows, hashes(rows, index_root), strict=True):
        if row["fact"]["trace"].get("llm_raw") and sha != (row["prompt_sha256"] or known.get(row["id"])):
            out.append(row["id"])
    return out


def hashes(rows, index_root):
    tmp = Path(os.environ["TMPDIR"]) / f"a2-hash-{os.getpid()}.jsonl"
    run_arm("off", rows, tmp, index_root)
    got = [x.get("prompt_sha256") for x in read(tmp)]
    tmp.unlink()
    return got


def host(deadline):
    """In the unpacked job folder. vLLM is this job's own and is stopped at the end; gpu_a2.sh stops the machine."""
    dev, rows = Path("dev"), read("rows.jsonl")
    control = json.loads((HERE / "control.json").read_text())
    command = reader.serve(MODEL.repo, MODEL.revision, "off", **reader.serving(MODEL))
    (dev / "provenance.json").write_text(json.dumps({"commit": Path("commit").read_text().strip(), "serve": command, "rows": len(rows)}, indent=1) + "\n")
    server, me = None, os.getpid()

    def ended(*_):  # the job's time limit: vLLM must not outlive the job
        sys.exit("ended by the time limit") if os.getpid() == me else os._exit(1)

    signal.signal(signal.SIGTERM, ended)
    try:
        with Path("logs/vllm.log").open("a") as log:
            server = sp.Popen(command, stdout=log, stderr=sp.STDOUT, start_new_session=True)
        while True:
            try:
                with urllib.request.urlopen(reader.URL + "/v1/models", timeout=5) as resp:
                    if MODEL.repo in [m["id"] for m in json.load(resp)["data"]]:
                        break
            except OSError:
                pass
            if server.poll() is not None or time.time() > min(deadline, _started + 900):
                raise SystemExit("vLLM unavailable")
            time.sleep(3)
        endpoint = partial(r.complete, reader.URL + "/v1")
        args = dict(endpoint=endpoint, url=reader.URL, workers=16, deadline=deadline)
        counts = {"off": run_arm("off", rows, dev / "off.jsonl", Path("."), control=control, **args)}
        counts["on"] = run_arm("on", rows, dev / "on.jsonl", Path("."), prior=raws(dev / "off.jsonl"), **args)
        (dev / "counts.json").write_text(json.dumps(counts, indent=1) + "\n")
    finally:
        reader.stop(server)


_started = time.time()


def main():
    what, *rest = sys.argv[1:]
    if what == "rows":
        Path(rest[0]).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in stored_rows()), "utf-8")
    elif what == "requests":
        rows = read(rest[0])
        differ = requests(rows, r.INDEX)
        always = [x["id"] for x in rows if "target" in x["groups"]]  # a target is rescued only when the control fails
        (HERE / "control.json").write_text(json.dumps(sorted({*differ, *always})) + "\n")
        print("control requests that differ:", len(differ), differ, "| run again:", len({*differ, *always}))
    elif what == "replay":
        rows, out = read(rest[0]), Path(rest[1])
        run_arm("off", rows, out / "off.jsonl", r.INDEX)
        run_arm("on", rows, out / "on.jsonl", r.INDEX)
    elif what == "host":
        host(int(rest[0]))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
