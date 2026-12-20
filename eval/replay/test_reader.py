import io
import http.client
import json
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler
from unittest.mock import Mock

import pytest

from eval.replay import reader, replay
from eval.replay.test_replay import sample


class Stub(BaseHTTPRequestHandler):
    think = False
    reason = "stop"
    content = '{"status":"insufficient","claims":[],"answer_type":"concise"}'

    def setup(self):
        self.rfile = self.request.request
        self.wfile = self.request.response

    def finish(self):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert self.path == "/v1/chat/completions"
        assert body["chat_template_kwargs"] == {"enable_thinking": self.think}
        if "anyOf" in json.dumps(body["response_format"]):
            assert body["max_tokens"] == (16000 if self.think else 2000)
        time.sleep(0.03)
        self.send_response(200)
        self.end_headers()
        choice = {"finish_reason": self.reason, "message": {"content": self.content}}
        self.wfile.write(json.dumps({"choices": [choice]}).encode())

    def log_message(self, *args):
        pass


class HTTPTransport:
    """Run the HTTP handler in memory where sandbox policy disables TCP."""
    def __init__(self):
        self.request = io.BytesIO()
        self.response = io.BytesIO()

    def sendall(self, data):
        self.request.write(data)

    def makefile(self, mode, *args):
        if mode == "rb":
            self.request.seek(0)
            Stub(self, ("localhost", 0), None)
            self.response.seek(0)
            return self.response
        self.request.seek(0)
        return self.request

    def close(self):
        pass


def test_order_and_deadline(tmp_path, monkeypatch):
    row, chunks = sample()
    for chunk in chunks.values():
        chunk.update(audience="external", doc_type="product_spec")
    rows = [dict(row, id=str(i)) for i in range(20)]
    for directory, file, data in [
            ("index", "lookup_v3.jsonl", []), ("index_mvp3", "chunks.jsonl", chunks.values()),
            ("input", "matrix.jsonl", rows)]:
        (tmp_path / directory).mkdir()
        (tmp_path / directory / file).write_text("".join(json.dumps(r)+"\n" for r in data))
    monkeypatch.setattr(http.client.HTTPConnection, "connect", lambda self: setattr(self, "sock", HTTPTransport()))
    monkeypatch.setattr(replay.assemble, "questions", lambda _: {r["id"]: r["id"] for r in rows})
    # Freeze only timing metadata. The archived output includes timestamps and durations.
    monkeypatch.setattr(time, "perf_counter", lambda: 1.)
    monkeypatch.setattr(replay, "datetime", Mock(wraps=replay.datetime))
    replay.datetime.now.return_value = replay.datetime(2026, 1, 1)

    def run(name, n, *extra):
        out = tmp_path / name
        monkeypatch.setattr(sys, "argv", ["replay", "--index-root", str(tmp_path), "--out", str(out),
            "--matrix", str(tmp_path/"input/matrix.jsonl"), "--model", "stub", "--think", "off",
            "--base-url", "http://127.0.0.1/v1", "--concurrency", str(n), *extra])
        replay.main()
        return (out/"matrix.jsonl").read_bytes()

    serial = run("serial", 1)
    assert len(serial.splitlines()) == 20
    assert serial == run("pool", 4)
    assert not run("expired", 4, "--deadline", "1")
    assert [json.loads(x)["status"] for x in (tmp_path/"expired/issues.jsonl").read_text().splitlines()] == ["not_run"]*20


def test_plan():
    plan = subprocess.check_output(["bash", "flow1s2_launch.sh", "--reader", "--dry-run"], text=True)
    assert plan.count("vllm serve") == 4
    assert plan.count("--concurrency 16") == 8
    assert plan.count("--think on") == 4
    for line in plan.splitlines():
        if "vllm serve" in line:
            length = 32768 if line.startswith(("a1 ", "a3 ")) else 24576
            assert f"--max-model-len {length}" in line
        if "--think" in line:
            fact, s1 = (16000, 16000) if "--think on" in line else (2000, 4000)
            assert f"--fact-max-tokens {fact} --s1-max-tokens {s1}" in line
    assert "/data/gate4-sealed/run/reader/" in plan
    assert "/data/Dexmart/rag/gpu_job/reader1/" in plan
    assert "sudo shutdown -h now" in plan


def test_session_stub(tmp_path, monkeypatch):
    from pathlib import Path
    from types import SimpleNamespace
    from unittest.mock import MagicMock

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(reader, "GATE", tmp_path/"fixture")
    monkeypatch.setattr(reader.importlib.metadata, "version", lambda _: "stub")
    monkeypatch.setattr(reader, "stop", lambda _: None)
    monkeypatch.setattr(reader.sp, "check_output", lambda _: b"50000000000")
    monkeypatch.setattr(http.client.HTTPConnection, "connect", lambda self: setattr(self, "sock", HTTPTransport()))
    monkeypatch.setattr(replay.assemble.retrieve.benchmark, "CHUNKS", replay.INDEX/"index_mvp3/chunks.jsonl")
    monkeypatch.setenv("DEXRAG_ROWNUM", "0")
    monkeypatch.setattr(Stub, "think", False)
    monkeypatch.setattr(Stub, "reason", "stop")
    Path("commit").write_text("test")
    for directory in ("dev", "g3", "fixture/out/g3_facts", "fixture/sealed", "set", "index", "index_mvp3"):
        Path(directory).mkdir(parents=True)
    Path("dev/fp8.sha").write_text("abc")
    row, chunks = sample()
    Path("index/lookup_v3.jsonl").touch()
    Path("index_mvp3/chunks.jsonl").write_text("".join(
        json.dumps(dict(c, audience="external", doc_type="product_spec"))+"\n" for c in chunks.values()))
    for name in ("set", "fixture/out/g3_facts"):
        Path(name, "matrix.jsonl").write_text(json.dumps(row)+"\n")
    monkeypatch.setattr(replay.assemble, "questions", lambda _: {row["id"]: "test"})
    models = MagicMock()
    models.__enter__.return_value.read.return_value = json.dumps(
        {"data": [{"id": reader.INT4["repo"]}, {"id": reader.FP8}]}).encode()
    original = reader.urllib.request.urlopen
    monkeypatch.setattr(reader.urllib.request, "urlopen", lambda req, **kw:
                        models if isinstance(req, str) else original(req, **kw))
    proc = Mock()
    proc.poll.return_value = None
    proc.wait.return_value = 0
    monkeypatch.setattr(reader.sp, "Popen", Mock(return_value=proc))
    probes = []

    def simulate(command, **kwargs):
        if "smoke" in command:
            probes.append(command[-2:])
            Stub.think = command[-1] == "on"
            Stub.reason = "stop"
            reader.smoke(*command[-2:])
            return SimpleNamespace(returncode=int(len(probes) == 2))
        monkeypatch.setattr(sys, "argv", command[2:])
        if command[-1] == "dev/a2/replay":
            Stub.reason = "length"
            with pytest.raises(SystemExit):
                replay.main()
            return SimpleNamespace(returncode=1)
        replay.main()
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(reader.sp, "run", simulate)
    reader.session(False, int(time.time())+90)
    assert len(probes) == 4
    groups = json.loads(Path("dev/summary.json").read_text())
    assert [groups[f"a{i}"]["truncated"] for i in range(4)] == [0, 0, 1, 0]
    assert groups["a2"]["warning"] and groups["a2"]["total"] == 2
    for group in range(4):
        record = json.loads(Path(f"dev/a{group}/provenance.json").read_text())
        assert record["status"] == ("ok", "failed", "issues", "ok")[group]
        for dataset in reader.SETS:
            summary = json.loads(Path(f"{dataset}/a{group}/replay/summary.json").read_text())
            assert summary["ALL"].get("not_run", 0) == int(group == 1)


@pytest.mark.parametrize("s1", [False, True])
@pytest.mark.parametrize("reason,content,status", [
    ("length", "{}", "truncated"), ("length", "{", "truncated"), ("stop", "{", "parse_error")])
def test_invalid_completion(tmp_path, monkeypatch, reason, content, status, s1):
    row, chunks = sample()
    if s1:
        row["fact"]["trace"].update(searched=[], s1={"searched_groups": []})
    (tmp_path/"index").mkdir()
    (tmp_path/"index/lookup_v3.jsonl").touch()
    (tmp_path/"index_mvp3").mkdir()
    (tmp_path/"index_mvp3/chunks.jsonl").write_text("".join(
        json.dumps(dict(c, audience="external", doc_type="product_spec"))+"\n" for c in chunks.values()))
    matrix = tmp_path/"matrix.jsonl"
    matrix.write_text(json.dumps(row))
    monkeypatch.setattr(replay.assemble, "questions", lambda _: {row["id"]: "test"})
    monkeypatch.setattr(http.client.HTTPConnection, "connect", lambda self: setattr(self, "sock", HTTPTransport()))
    monkeypatch.setattr(Stub, "reason", reason)
    monkeypatch.setattr(Stub, "content", content)
    monkeypatch.setattr(replay.mvp4, "answer", Mock(side_effect=AssertionError("entered postprocessing")))
    out = tmp_path/"out"
    monkeypatch.setattr(sys, "argv", ["replay", "--index-root", str(tmp_path), "--out", str(out),
        "--matrix", str(matrix), "--model", "stub", "--think", "off", "--base-url", "http://127.0.0.1/v1"])
    with pytest.raises(SystemExit):
        replay.main()
    assert not (out/"matrix.jsonl").read_bytes()
    assert json.loads((out/"issues.jsonl").read_text())["status"] == status
    counts = json.loads((out/"summary.json").read_text())["ALL"]
    assert counts[status] == counts["errors"] == 1
    assert counts["truncated"] + counts["parse_error"] == 1


def test_group_warning():
    for n in [2, 3]:
        summary = reader.group_summary([dict(total=20, truncated=1), dict(total=80, truncated=n-1)])
        assert summary["truncated"] == n
        assert bool(summary.get("warning")) == (n > 2)


def test_e1_matches_a2(capsys):
    reader.session(True, 123)
    a2 = capsys.readouterr().out.splitlines()[6:9]
    reader.session(True, 123, e1=True)
    lines = capsys.readouterr().out.splitlines()
    rev = "c3a462cc3d38cf351f3b26cbd763469eeb74ef81"
    assert lines == [
        a2[0].replace("a2 ", "e1 ").replace("'<HF-commit>'", rev),
        *["env DEXRAG_EVCTX=1 " + cmd.replace("/a2/", "/e1/") for cmd in a2[1:]],
    ]


def value_run(tmp_path, monkeypatch, *, v1_fails=False, **only):
    """reader.py --value with stubbed programs: the v2 preparation always fails, v1's only on request."""
    from pathlib import Path
    from types import SimpleNamespace

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(reader, "GATE", tmp_path/"gate4-sealed")
    for folder in ("dev", "logs", "set", "gate4-sealed/sealed"):
        Path(folder).mkdir(parents=True)
    if only.get("g3"):
        for folder in ("g3", "gate4-sealed/out/g3_facts"):
            Path(folder).mkdir(parents=True)
        for name in ("sealed/facts.jsonl", "out/g3_facts/matrix.jsonl"):
            Path("gate4-sealed", name).write_text("{}\n")
    for name, text in (("commit", "test"), ("index.sha256", "00 index/lookup_v3.jsonl\n"), ("set/matrix.jsonl", "{}\n")):
        Path(name).write_text(text)
    monkeypatch.setattr(reader.sp, "check_output", lambda _: b"90000000000")
    monkeypatch.setattr(reader, "stop", lambda _: None)
    monkeypatch.setattr(reader.importlib.metadata, "version", lambda _: "stub")
    monkeypatch.setattr(reader, "weight_hashes", lambda *_: {})
    commands = []

    def popen(command, **kwargs):
        commands.append(command)
        failed = command[-2:] == ["prepare", "v2"] or v1_fails and command[-2:] == ["prepare", "v1"]
        return Mock(**{"wait.return_value": int(failed), "poll.return_value": None})

    def run(command, **kwargs):
        commands.append(command)
        if "--out" in command:
            out = Path(command[command.index("--out")+1])
            out.mkdir(parents=True)
            late = command[command.index("--deadline")+1] == "1"
            (out/"matrix.jsonl").write_text("" if late else '{"wall_s": 1.0, "reply": "SECRET"}\n')
            (out/"summary.json").write_text(json.dumps(
                {"ALL": dict(total=1, truncated=0, parse_error=0, missing=0, not_run=int(late))}))
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(reader.sp, "Popen", popen)
    monkeypatch.setattr(reader.sp, "run", run)
    monkeypatch.setattr(reader.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(
        json.dumps({"data": [{"id": c.repo} for c in reader.VALUE.values()]}).encode()))
    reader.value_session(False, int(time.time())+90, **only)
    return json.loads(Path("dev/summary.json").read_text()), commands


def test_value_failed_v2_install_keeps_v1(tmp_path, monkeypatch):
    groups, commands = value_run(tmp_path, monkeypatch)
    assert list(groups) == ["v1", "v2"]
    assert groups["v1"]["status"] == "ok" and groups["v1"]["evctx"] == 1
    assert groups["v2"]["status"].startswith("install or download failed") and groups["v2"]["vllm"] is None
    assert [c[2] for c in commands if c[1:2] == ["serve"]] == [reader.VALUE["v1"].repo]


def test_value_failed_v1_download_does_not_stop_v2s_turn(tmp_path, monkeypatch):
    groups, commands = value_run(tmp_path, monkeypatch, v1_fails=True)
    assert all(g["status"].startswith("install or download failed") for g in groups.values())
    assert not [c for c in commands if c[1:2] == ["serve"]]


def test_value_reaches_no_sealed_path(tmp_path, monkeypatch):
    from pathlib import Path

    _, commands = value_run(tmp_path, monkeypatch)
    used = " ".join(" ".join(c) for c in commands).replace(str(tmp_path), "")  # the folder carries this test's name
    assert "sealed" not in used and "gate" not in used and "g3" not in used
    assert not list(Path("gate4-sealed").rglob("*.*"))
    monkeypatch.undo()
    plan = subprocess.check_output(["bash", "gpu_value.sh", "--dry-run"], text=True)
    assert "sealed" not in plan and "gate4" not in plan and "g3" not in plan
    assert plan.count("vllm serve") == 2 and plan.count("env DEXRAG_EVCTX=1") == 2
    assert "23af0959d2c3a48290e57392f450dfcdce98246f" in plan and "5f1cb9bfee0a7fbb373f0afd1d17ab69c507ce42" in plan
    code = [line for line in Path("gpu_value.sh").read_text().splitlines() if not line.startswith("#")]
    assert not [line for line in code if "sealed" in line or "gate4" in line or "/g3" in line]


def test_value_never_installs_into_the_existing_venv(monkeypatch):
    commands = []
    monkeypatch.setattr(reader.sp, "run", lambda command, **kw: commands.append(command))
    hub = Mock()
    monkeypatch.setitem(sys.modules, "huggingface_hub", hub)
    reader.prepare("v1")
    assert commands == []
    reader.prepare("v2")
    install = next(c for c in commands if "install" in c)
    assert install[install.index("--python")+1] == "/home/ubuntu/value/.venv-v2/bin/python" and install[-1] == "vllm==0.35.0"
    assert [c.kwargs["revision"] for c in hub.snapshot_download.call_args_list] == [c.revision for c in reader.VALUE.values()]


SERVE_TAIL = ("--seed 0 --generation-config vllm --port 8000 --host 127.0.0.1 --max-model-len 24576 --max-num-seqs 16 "
              "--gpu-memory-utilization 0.92")


def serve_line(binary, repo, revision, *extra):
    return " ".join([binary+"vllm serve", repo, "--revision", revision, "--tokenizer-revision", revision, SERVE_TAIL, *extra])


V1_SERVE = serve_line("/home/ubuntu/rag/.venv-llm/bin/", "RedHatAI/Qwen3.8-27B-INT4",
                      "23af0959d2c3a48290e57392f450dfcdce98246f", "--language-model-only", "--kv-cache-dtype bfloat16")
V2_SERVE = serve_line("/home/ubuntu/value/.venv-v2/bin/", "openbmb/MiniCPM5-15B-A2.5B-GPTQ",
                      "5f1cb9bfee0a7fbb373f0afd1d17ab69c507ce42")


def test_value_serve_commands():
    plan = subprocess.check_output(["bash", "gpu_value.sh", "--dry-run"], text=True).splitlines()
    assert [line for line in plan if "vllm serve" in line] == [
        f"v1 {V1_SERVE} then anyOf smoke", f"v2 {V2_SERVE} then anyOf smoke"]
    assert " ".join(reader.serve(reader.FP8, "abc", "off")) == serve_line(
        "/home/ubuntu/rag/.venv-llm/bin/", "Qwen/Qwen3.8-27B-FP8", "abc", "--language-model-only")


def test_value_only_v1_runs_one_group_and_records_its_command(tmp_path, monkeypatch):
    from pathlib import Path

    groups, commands = value_run(tmp_path, monkeypatch, only="v1")
    assert list(groups) == ["v1"] and groups["v1"]["status"] == "ok"
    assert [c[-1] for c in commands if "prepare" in c] == ["v1"]
    assert not Path("dev/v2").exists()
    served = [c for c in commands if c[1:2] == ["serve"]]
    assert served == [V1_SERVE.split()]
    assert json.loads(Path("dev/v1/provenance.json").read_text())["serve"] == served[0]


def test_value_group_that_never_started_records_no_command(tmp_path, monkeypatch):
    groups, _ = value_run(tmp_path, monkeypatch)
    assert groups["v1"]["serve"] and groups["v2"]["serve"] is None


def test_value_only_v1_plan():
    plan = subprocess.check_output(["bash", "gpu_value.sh", "--dry-run", "--only", "v1", "21:00", "60"], text=True)
    assert "Taiwan 21:00 cap 60m" in plan and "/gpu_job/value-v1b/" in plan and "/gpu_job/value/" not in plan
    assert plan.count("vllm serve") == 1 and f"v1 {V1_SERVE} then anyOf smoke" in plan.splitlines()
    assert "v2" not in plan and "MiniCPM" not in plan


@pytest.mark.parametrize("args", [["--only"], ["--only", "v2"], ["--only", "v3", "21:00"]])
def test_value_unknown_group_is_refused(args):
    assert subprocess.run(["bash", "gpu_value.sh", "--dry-run", *args], capture_output=True).returncode == 2
    bad = subprocess.run([sys.executable, "-m", "eval.replay.reader", "--dry-run", "--value", "v3"], capture_output=True)
    assert bad.returncode and not bad.stdout


def launcher(tmp_path, *args):
    """gpu_value.sh in a repository without commits, so it stops right after it has reserved the host root.
    ssh, sudo, date and timeout are stand-ins; /home/ubuntu and gpu_job are folders below tmp_path."""
    import os
    from pathlib import Path

    work, stubs = tmp_path/"home/value-launch", tmp_path/"stubs"
    for folder in (work/"eval/replay", stubs, tmp_path/"gpu_job"):
        folder.mkdir(parents=True, exist_ok=True)
    (work/"eval/replay/reader.py").write_text(f"print({str(tmp_path/'private')+'/'!r})\n")  # stands in for g3-out
    text = Path("gpu_value.sh").read_text()
    text = text.replace("/home/ubuntu/value", f"{tmp_path}/home/value").replace("/data/Dexmart/rag/gpu_job", f"{tmp_path}/gpu_job")
    (work/"gpu_value.sh").write_text(text)
    for name, body in {"ssh": 'for last; do :; done; exec bash -c "$last"',
                       "sudo": f'echo "$@" >>{tmp_path}/sudo.log',
                       "date": 'case "$*" in *today*) echo $((EPOCHSECONDS+3000));; *) exec /usr/bin/date "$@";; esac',
                       "timeout": f'echo "$@" >>{tmp_path}/timeout.log'}.items():
        (stubs/name).write_text("#!/usr/bin/env bash\n"+body+"\n")
        (stubs/name).chmod(0o755)
    env = dict(os.environ, PATH=f"{stubs}:{os.environ['PATH']}")
    subprocess.run(["git", "init", "-q", str(work)], check=True)
    return subprocess.run(["bash", str(work/"gpu_value.sh"), *args], env=env, capture_output=True, text=True)


def test_launcher_keeps_a_finished_host_run(tmp_path):
    import os

    root = tmp_path/"home/value"
    (root/"dev").mkdir(parents=True)
    (root/"dev/DONE").write_text("0\n")
    stamp = time.mktime((2026, 12, 20, 12, 45, 7, 0, 0, -1))
    os.utime(root/"dev/DONE", (stamp, stamp))
    launcher(tmp_path, "--only", "v1", "21:00", "60")
    assert (tmp_path/"home/value-20261220T124507/dev/DONE").read_text() == "0\n"
    assert root.is_dir() and not list(root.iterdir())
    assert "--on-active" in (tmp_path/"sudo.log").read_text()


def test_launcher_refuses_an_unfinished_host_run(tmp_path):
    root = tmp_path/"home/value"
    (root/"dev").mkdir(parents=True)
    assert launcher(tmp_path, "--only", "v1").returncode == 3
    assert (root/"dev").is_dir() and sorted(p.name for p in (tmp_path/"home").iterdir()) == ["value", "value-launch"]
    assert not (tmp_path/"sudo.log").exists()  # the running job's host is not shut down


@pytest.mark.parametrize("args,folder,refused", [
    (["--only", "v1"], "value", False), (["--only", "v1"], "value-v1b", True), ([], "value", True)])
def test_launcher_never_fetches_over_finished_results(tmp_path, args, folder, refused):
    (tmp_path/"gpu_job"/folder).mkdir(parents=True)
    (tmp_path/"gpu_job"/folder/"DONE").write_text("1\n")
    result = launcher(tmp_path, *args)
    assert ("results exist" in result.stderr) == refused
    assert (tmp_path/"home/value").exists() != refused
    assert (tmp_path/"gpu_job"/folder/"DONE").read_text() == "1\n"


@pytest.mark.parametrize("group", [[], ["v1"], ["v1", "--g3"]])
def test_host_passes_the_group_to_the_reader(tmp_path, group):
    import os

    launcher(tmp_path)  # only for the stand-ins and the edited script
    root, stubs = tmp_path/"home/value", tmp_path/"stubs"
    for name in ("sha256sum", "tar", "systemctl"):
        (stubs/name).write_text("#!/usr/bin/env bash\n")
        (stubs/name).chmod(0o755)
    for name in ("commit", "inputs.sha256", "index.sha256", "FETCHED"):
        (root/name).touch()
    (root/"gpu_value.sh").write_text((tmp_path/"home/value-launch/gpu_value.sh").read_text())
    env = dict(os.environ, PATH=f"{stubs}:{os.environ['PATH']}")
    end = str(int(time.time())+1000)
    assert subprocess.run(["bash", str(root/"gpu_value.sh"), "--host", end, *group], env=env).returncode == 0
    reader_call = (tmp_path/"timeout.log").read_text().splitlines()[-1]
    assert reader_call.split("eval.replay.reader ")[1].split() == [str(int(end)-75), "--value", *group]
    assert (root/"dev/DONE").read_text() == "0\n"


G3_ARGS = ["--only", "v1", "--g3"]


def test_g3_plan_is_the_v1_plan_on_the_g3_set_only():
    def plan(*args):
        return subprocess.check_output(["bash", "gpu_value.sh", "--dry-run", *args], text=True).splitlines()

    v1, g3 = plan("--only", "v1"), plan(*G3_ARGS)
    assert len(g3) == len(v1) == 5
    assert g3[0] == v1[0] and g3[2:4] == v1[2:4] and g3[3] == f"v1 {V1_SERVE} then anyOf smoke"
    assert "/gpu_job/value-g3/ ;" in g3[1] and "logs -> /data/gate4-sealed/run/reader/v1-int4/ ;" in g3[1]
    rows = "--matrix /home/ubuntu/gate4/out/g3_facts/matrix.jsonl --questions /home/ubuntu/gate4/sealed/facts.jsonl"
    assert g3[4] == v1[4].replace("--matrix '*/matrix.jsonl'", rows).replace("dev/v1/replay", "g3/v1/replay")


def test_g3_replies_and_logs_stay_out_of_dev(tmp_path, monkeypatch, capfd):
    from pathlib import Path

    groups, commands = value_run(tmp_path, monkeypatch, only="v1", g3=True)
    assert groups["v1"]["status"] == "ok" and groups["v1"]["completed"] == 1
    replays = [c for c in commands if "--out" in c]
    assert len(replays) == 1 and replays[0][replays[0].index("--out")+1] == "g3/v1/replay"
    assert [c for c in commands if c[1:2] == ["serve"]] == [V1_SERVE.split()]
    assert "SECRET" in Path("g3/v1/replay/matrix.jsonl").read_text()
    assert sorted(str(p) for p in Path("dev").rglob("*") if p.is_file()) == [
        "dev/summary.json", "dev/v1/gpumem.csv", "dev/v1/provenance.json"]
    assert not any("SECRET" in p.read_text() for p in Path("dev").rglob("*") if p.is_file())
    assert "SECRET" not in "".join(capfd.readouterr())
    assert not list(Path("logs").iterdir())
    assert Path("g3/prepare_v1.log").exists() and Path("g3/v1/vllm.log").exists()


@pytest.mark.parametrize("args", [["--g3"], ["--g3", "--only", "v1"], ["--only", "v2", "--g3"]])
def test_g3_needs_only_v1(args):
    assert subprocess.run(["bash", "gpu_value.sh", "--dry-run", *args], capture_output=True).returncode == 2
    for group in ([], ["v2"]):
        bad = subprocess.run([sys.executable, "-m", "eval.replay.reader", "--dry-run", "--value", *group, "--g3"],
                             capture_output=True)
        assert bad.returncode and not bad.stdout


@pytest.mark.parametrize("folder", ["private/v1/replay", "private/v1/partial", "home/value/g3/v1/replay",
                                    "home/value-20261220T124507/g3/v1/replay"])
@pytest.mark.parametrize("reply", ["", "{}\n"])
def test_g3_is_read_once_but_a_start_without_a_reply_can_be_repeated(tmp_path, folder, reply):
    (tmp_path/folder).mkdir(parents=True)
    (tmp_path/folder/"matrix.jsonl").write_text(reply)
    for done in (tmp_path/"home/value/dev/DONE", tmp_path/"gpu_job/value-g3/DONE"):
        done.parent.mkdir(parents=True, exist_ok=True)
        done.write_text("1\n")
    result = launcher(tmp_path, *G3_ARGS)
    reserved = "--on-active" in (tmp_path/"sudo.log").read_text()
    assert reserved != bool(reply)
    assert ("g3 was already read" in result.stderr) == bool(reply)
    assert (tmp_path/"home/value/dev").exists() == bool(reply)
    assert "shutdown -h now" in (tmp_path/"sudo.log").read_text().splitlines()[-1]


def test_g3_does_not_touch_a_running_host_job(tmp_path):
    (tmp_path/"home/value/dev").mkdir(parents=True)
    assert launcher(tmp_path, *G3_ARGS).returncode == 3
    assert (tmp_path/"home/value/dev").is_dir() and not (tmp_path/"sudo.log").exists()
