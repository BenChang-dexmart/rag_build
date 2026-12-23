"""Deploy-1 items 16 ("Changes") and 20: erasure of one person's text across every retained text store.

  python3 -m deploy.redact person <username> --reason TEXT --actor A --approved-by B

Request, feedback and auth records of that user in the chained log (logstore.redact: close the active day first, redacted
copy, field-by-field check, digest + anchor, then delete the old file), and step 6 in the same redaction:
  packages/<package_id>.json   question and answer fields (evidence text stays: it is document text)
  curation/candidates.jsonl    masked question -> "[redacted]"; a candidate not yet human-checked is dropped
  errata_candidates.jsonl      holds no text: change recorded, nothing rewritten
  reports/rd/                  RD-view files hold aggregates only (examples only via the curator tool): change recorded
  audit_tiers.jsonl            reason text of records targeting the user -> "[redacted]" (redacted_by + content_sha256,
                               original hashes kept; chain verified before replacing)
  outbox/                      a waiting case (deploy/mail.py) of a redacted question is deleted, never sent; a redacted
                               question inside another waiting case is taken out. outbox/results/ holds no text
Backups are not rewritten; they expire after 35 days (item 27).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from deploy import logstore
from deploy.config import Config, write_private

FIELDS = ["question", "question_nfkc", "user.display_name", "correction_text", "answer", "query_tokens", "identifiers", "hit_terms", "package_id",
          "question_asked", "state", "reply", "claims", "flow",  # Prod-1 item 5: schema 2 (t48) text fields; Flow-1: flow (schema 3)
          "trace", "ticket_note", "ticket_answer",  # Cloud-Trial-1: engine trace, ticket texts
          "view",  # the reply as it was shown (conversations.py)
          "contact_name", "contact_email", "case_details"]  # a case sent by mail (deploy/tickets.py)


def request_ids_of(cfg: Config, username: str) -> set[str]:
    ids = set()
    for sg in logstore.segments(cfg.logs):
        for x in logstore.read_records(sg.path)[0]:
            if (x.get("user") or {}).get("username") == username and x.get("request_id"):
                ids.add(x["request_id"])
    return ids


def other_stores_for(cfg: Config, username: str):
    seen: list[str] = []  # package ids found by the dry run (the log copy of package_id is redacted before step 6)

    def run(rid: str, ids: set[str], fields: list[str], dry: bool) -> list[dict]:
        changes = []
        # packages: package ids from the user's answer-mode request records
        pids = []
        for sg in logstore.segments(cfg.logs):
            for x in logstore.read_records(sg.path)[0]:
                if x.get("request_id") in ids and x.get("package_id") and x["package_id"] != logstore.REDACTED:
                    pids.append(x["package_id"])
        if dry:
            seen[:] = pids
        else:
            pids = sorted(set(pids) | set(seen))
        changes.append({"store": "packages", "n_packages": len(set(pids)),  # ids are question hashes: never listed (decision 16)
                        "fields": ["answer_view.question", "answer", "trace.normalized", "trace.binding_sha256",
                                   "trace.ans_input_sha256", "file name"]})
        # curation candidates
        cand_p = cfg.curation / "candidates.jsonl"
        cands = [json.loads(x) for x in cand_p.read_text("utf-8").splitlines() if x.strip()] if cand_p.exists() else []
        hit = [c for c in cands if c["request_id"] in ids]
        changes.append({"store": "curation_candidates", "request_ids": sorted(c["request_id"] for c in hit),
                        "dropped": sorted(c["request_id"] for c in hit if c.get("status") != "labelled_human_checked")})
        changes.append({"store": "errata_candidates", "note": "no text held; nothing rewritten"})
        changes.append({"store": "rd_view", "note": "aggregates only; examples exist only through the curator tool"})
        changes.append({"store": "auth_logs", "note": "auth records are in the chained request log; redacted by request id"})
        aud_p = cfg.state / "audit_tiers.jsonl"
        aud = logstore.read_records(aud_p)[0] if aud_p.exists() else []
        aud_hit = [x["seq"] for x in aud if x.get("target") == username and x.get("reason")]
        changes.append({"store": "audit_tiers", "seqs": aud_hit, "fields": ["reason"]})
        if cfg.outbox.exists():
            changes.append({"store": "outbox", "request_ids": sorted(ids & {p.stem for p in cfg.outbox.glob("*.json")})})
        if dry:
            return changes
        for p in [*cfg.outbox.glob("*.json"), *cfg.outbox.glob("*.tmp")]:
            if p.suffix == ".tmp" or p.stem in ids:
                p.unlink(missing_ok=True)
                continue
            case = json.loads(p.read_text("utf-8"))
            if any(t["request_id"] in ids for t in case["turns"]):
                case["turns"] = [t for t in case["turns"] if t["request_id"] not in ids]
                write_private(p, json.dumps(case, ensure_ascii=False).encode(), 0o640)
        for k_pid, pid in enumerate(sorted(set(pids))):
            p = cfg.packages / f"{pid}.json"
            if p.exists():
                pk = json.loads(p.read_text("utf-8"))
                q = pk.get("answer_view", {}).get("question")
                pk = scrub(pk, q)  # every copy of the question text, wherever it sits
                pk.setdefault("answer_view", {})["question"] = logstore.REDACTED
                tr = pk.get("trace")
                if isinstance(tr, dict) and "normalized" in tr:  # query tokens / appended terms derive from the question
                    tr["normalized"] = logstore.REDACTED
                for k in ("answer", "llm_ans", "claims"):  # generated text may quote the question
                    if k in pk:
                        pk[k] = logstore.REDACTED
                if isinstance(tr, dict):  # hashes over the question would confirm a guess (decision 16)
                    for h in ("binding_sha256", "ans_input_sha256"):
                        if h in tr:
                            tr[h] = logstore.REDACTED
                pk["redacted_by"] = rid
                out = cfg.packages / f"redacted-{rid}-{k_pid}.json"  # the old name is the binding hash
                write_private(out, json.dumps(pk, ensure_ascii=False, sort_keys=True).encode())
                p.unlink()
        if hit:
            keep = []
            for c in cands:
                if c["request_id"] in ids:
                    if c.get("status") != "labelled_human_checked":
                        continue
                    c = c | {"masked_question": logstore.REDACTED, "redacted_by": rid}
                keep.append(c)
            write_private(cand_p, "".join(json.dumps(c, ensure_ascii=False, sort_keys=True) + "\n" for c in keep).encode())
        if aud_hit:
            raw = aud_p.read_bytes().splitlines(keepends=True)
            new = list(raw)
            idx = {}
            for s in aud_hit:
                x = json.loads(raw[s])
                x["reason"] = logstore.REDACTED
                x[logstore.NONCE] = logstore.REDACTED
                x["redacted_by"] = rid
                x["content_sha256"] = logstore.rec_hash(x)
                new[s] = logstore.line(x)
                idx[s] = ["reason", logstore.NONCE]
            logstore.check_redaction(raw, new, idx, rid)  # same field-by-field rule
            write_private(aud_p, b"".join(new))
            logstore.write_handoff(cfg.handoff, {"kind": "audit_tiers_redaction", "segment": "audit_tiers", "file": aud_p.name,
                                                 "file_sha256": logstore.sha256_file(aud_p), "redaction_id": rid})
        return changes
    return run


def scrub(obj, text):
    if not text:
        return obj
    if isinstance(obj, dict):
        return {k: scrub(v, text) for k, v in obj.items()}
    if isinstance(obj, list):
        return [scrub(v, text) for v in obj]
    if isinstance(obj, str) and text in obj:
        return logstore.REDACTED
    return obj


def redact_person(cfg: Config, store: logstore.LogStore, username: str, reason: str, actor: str, approver: str,
                  wait_anchor) -> dict:
    ids = request_ids_of(cfg, username)
    if not ids:
        return {"targets": 0}
    return logstore.redact(store, ids, FIELDS, reason, actor, approver, wait_anchor, other_stores=other_stores_for(cfg, username))


def anchor_waiter(cfg: Config, timeout_s: float = 1500, poll_s: float = 15, clock=None, sleep=None):
    """wait_anchor() for logstore.redact: returns once every handoff file is anchored (the dexrag-anchor timer runs every
    10 minutes); raises RedactionAborted after timeout_s. The check runs once before the timeout is looked at."""
    import time
    clock, sleep = clock or time.time, sleep or time.sleep

    def wait_anchor():
        t0 = clock()
        while True:
            done = {a.get("handoff") for a in logstore.read_anchors(cfg.anchor / "anchors.jsonl")}
            if all(p.name in done for p in cfg.handoff.glob("*.json")):
                return
            if clock() - t0 >= timeout_s:
                raise logstore.RedactionAborted("the anchor did not run within 25 minutes; the older file is kept and "
                                                "the redaction is finished by running it again")
            sleep(poll_s)
    return wait_anchor


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("person")
    p.add_argument("username")
    p.add_argument("--reason", required=True)
    p.add_argument("--actor", required=True)
    p.add_argument("--approved-by", required=True)
    a = ap.parse_args()
    print("The web process is the single log writer: run this only while dexmart-rag-web is stopped.", file=sys.stderr)
    cfg = Config.from_env()

    st = logstore.LogStore(cfg)
    res = redact_person(cfg, st, a.username, a.reason, a.actor, a.approved_by, anchor_waiter(cfg))
    print(json.dumps({k: v for k, v in res.items() if k != "stores"} | {"stores": [s["store"] for s in res.get("stores", [])]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
