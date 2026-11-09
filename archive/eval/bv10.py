#!/usr/bin/env python3
"""Benchmark-10 work tool (MILESTONES Benchmark-10, spec 2026-10-29 rev 2 + Codex A2 edits): the deterministic steps around
the inventory, marking, writer and checking agents for the three sealed sets F (holdout_v7_fact10, hf10-), G
(holdout_v7_gate, hg10-) and I (holdout_v7_ident, hi9-), plus the hf8 pool manifest.

Work files live in WORK (/home/ben/dexmart-rag-sealed/bv10/, outside git; env BV10_DIR for tests). The main thread never
opens WORK except gen10.py (item 8). Every line this tool prints, its error messages included, passes the relay grammar
(item 6g): ids, counts, hashes and reason codes only; anything else is withheld and counted.

Phase 1 (inventory)                       Phase 2 (marking, assignment)            Phase 3 (writing, checks, sealing)
  lock / unlock DATE REASON (6f)            refs (4)                                 slots B / unaskable B / replace SLOT / spare SET
  inv-lookup (3a)  sections (3b)            canary BATCH (6c)  mark-batches (5b)     check B / strip B / compare B
  inv-check FILE (3c)  inv-merge (3c)       mark BATCH A|B|C (5c)                    apply B KIND (6a, 6b, 6c)
  agreement (3c)  completeness FILE (3c)    recall-sample / recall-apply FILE (5b)   jaccard (10.9)  import-held (13)
  pdf-batches / pdf-apply FILE (3d)         audit-sample / audit-apply FILE (5d)     merge F|G|I [--dry] [--pilot] (11, 18)
  gate-add KIND FILE AUDIT (3e)             s1 (5e)  assign [--pilot] (7, 8)         reconcile [--agent FILE] (6e)
  inv-hash (3f)  used-topics (3e)           undrop ID DATE REASON (6a)               pool (14)   relay FILE (6g)   status
  proposal-volume (3e, pilot only: BV10_PILOT=1; target_s from item 7d, volume from the pilot yield)

Item 1: bv2-bv9 behaviour is unchanged (this module only imports bv2 helpers). The briefs, rules, formulas, caps and token
lists live in WORK/gen10.py, bound by gen1_sets.GEN10_SHA256 (H1); `plan.json` and `assign.jsonl` (H2) come from `assign`.
"""
from __future__ import annotations

import datetime
import hashlib
import types
import json
import math
import os
import random
import re
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import benchmark  # noqa: E402
import gen1_sets  # noqa: E402
import lookup  # noqa: E402  (byte-frozen; imported, never edited)

ROOT = benchmark.ROOT
BASE = Path(os.environ.get("BV10_DIR", "/home/ben/dexmart-rag-sealed/bv10"))
PILOT = os.environ.get("BV10_PILOT") == "1"  # item 6d: the pilot keeps all its state in BASE/pilot/ (discarded afterwards)
WORK = BASE / "pilot" if PILOT else BASE
CHUNKS = benchmark.CHUNKS

# ------------------------------------------------------------------ spec constants (gen10 must carry the same values)
SPEC = {
    "seed": 20261029,  # item 8
    "survival": 0.85,  # item 7d
    "priority": [["i-cond", 30], ["i-abstain", 30], ["lookup", 60], ["trap", 15], ["clarify", 20], ["abstain", 40],
                 ["pji-pass", 15]],  # item 7d, then F prose / cond / table-gap up to f_total
    "f_total": 280,  # merged F (item 7d)
    "abstain_generic_max_share": 0.5,
    "caps": {"key": 1, "prose_section": 3, "table_section_keys": 15, "cell_share": 0.15, "gate_key": 1},  # item 7c
    "min_n": {"F": 100, "lookup": 30, "clarify": 10, "abstain": 20, "abstain_generic": 10, "trap": 10, "i-abstain": 20,
              "i-cond": 20},  # item 7b (report-only below)
    "strata": {"cond_min_share": 0.10, "doc_form_min_share": 0.10},  # item 7d
    "spare_short": 0.10,  # item 7d
    "jaccard": 0.5,  # item 10.9
    "tripwire": 0.20,  # item 10
    "pilot": {"slots": 10, "recheck_max_drops": 2},  # item 6d
    "agreement_min": 0.80, "double_share": 0.15, "completeness_sections": 5,  # item 3c
    "batch_chars": 8000,  # item 3b
    "mark_batch_items": 40, "filter_recall_n": 40, "mark_audit_n": 30, "false_unused_max": 0.10, "canary_audit_n": 10,
    "proposal_pilot": 20, "proposal_cap_x": 10,  # item 3e
    "rewrites_max": 2,  # item 10.12
    "lookup_attrs": ["name", "data_type", "access", "reference_value", "default"],  # item 3a / facts table
}
SETS = {"F": {"prefix": "hf10", "file": gen1_sets.HOLDOUT_V7_FACT10, "expect": "fact10_expect.json"},
        "G": {"prefix": "hg10", "file": gen1_sets.HOLDOUT_V7_GATE, "expect": "gate10_expect.json"},
        "I": {"prefix": "hi9", "file": gen1_sets.HOLDOUT_V7_IDENT, "expect": "v9_expect.json"}}
CLASS_SET = {"lookup": "F", "prose": "F", "cond": "F", "table-gap": "F", "pji": "F", "trap": "G", "clarify": "G",
             "abstain": "G", "pji-pass": "G", "i-cond": "I", "i-abstain": "I"}
REASONS = ("unaskable-no-question", "unaskable-ambiguous-source", "unaskable-value-unclear", "check-failed", "provenance",
           "verify-unsettled", "adjudicated-drop", "audit-drop", "family-cap", "rewrite-limit", "evidence-unsupported",
           "evidence-ambiguous", "evidence-partial", "evidence-wrong-row", "evidence-wrong-attribute", "evidence-wrong-condition",
           "evidence-wrong-scope", "lang", "cap", "pilot-discard", "canary-void", "withheld")
NOVELTY_KINDS = ("recheck", "topic", "neardup", "hf8-recheck")  # item 6b: a drop names a matched_ref
COMPARE_KINDS = NOVELTY_KINDS  # item 6c: canaries in every comparison batch (marking has its own check)
APPLY_KINDS = ("adjudicate", "audit", "family", "evidence") + NOVELTY_KINDS
STEPS = {"F": ("check", "provenance", "compare", "recheck", "neardup", "evidence"),
         "G": ("check", "compare", "recheck", "topic", "neardup", "family", "evidence"),
         "I": ("check", "provenance", "compare", "recheck", "neardup", "evidence")}
FAMILY = ("DEV", "M0X", "BVP", "OMSX")
FAMILY_RE = re.compile(r"(?<![A-Za-z0-9])(DEV|M0X|BVP|OMSX)(?![A-Za-z0-9])", re.I)  # = bv2.BV9_FAMILY_NAMES
CHAPTER_FAMILY = lookup.FAMILY  # T7 / T9 chapter number -> drive family
EXCLUDE_TITLE = re.compile(r"rev\.? ?history|revision history|改版|版本記錄|版本紀錄|目錄|table of contents|^contents$", re.I)


class Refused(SystemExit):
    pass


def now() -> str:
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_obj(o) -> str:
    return sha_bytes(json.dumps(o, ensure_ascii=False, sort_keys=True).encode())


def jload(p: Path, default=None):
    return json.loads(p.read_text("utf-8")) if p.exists() else default


def jsave(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=1) + "\n", "utf-8")
    os.replace(tmp, p)


def lload(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text("utf-8").splitlines() if x.strip()] if p.exists() else []


def lsave(p: Path, rows: list[dict]) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows), "utf-8")


def norm(s) -> str:
    """B2-style value normalisation (lookup.n: NFKC, lower case, B2 hex / parameter forms) with whitespace collapsed."""
    return re.sub(r"\s+", " ", lookup.n(str(s))).strip()


# ------------------------------------------------------------------ relay grammar (item 6g)
_TOK = r"[A-Za-z0-9][A-Za-z0-9_.\-]*%?"
_VAL = rf"(?:{_TOK}|\[\s*(?:{_TOK}(?:\s*,\s*{_TOK})*)?\s*\])"
_PAIR = rf"[A-Za-z][A-Za-z0-9_]*\s*[:=]\s*{_VAL}(?:\s*/\s*{_VAL})*"
RELAY_LINE = re.compile(rf"^\s*{_PAIR}(?:\s*[,;]\s*{_PAIR})*\s*$")
VOCAB = set("""ok fail refused withheld rows written shortfall checked kept dropped flagged rewritten unsettled verified agreed
disputes keys facts fact items item batches batch sections section chars total accepted rejected merged matched union agreement
used unused reserved assignable unmarked voided void stopped canaries canary pos neg slots slot drawn reserve set class lang zh en
step steps in out applied pass met uncertain not count counts n k lo hi wilson lower upper mismatch excluded eligible absent
present lock unlock locked status pilot dry found audit recall widened rate same different unrelated unclear proposed yield
exhausted cond lookup prose table gap tablegap trap clarify abstain generic control icond iabstain pjipass doc canopen mit pji fact
topic kind reason code ids id file files replies relayed dispositions disposition terminal equation agent tool undrawn
replaced unaskable spare plan inventory pool held origin bv marker a b c first second third run rerun ceiling stratum strata cap
per cell share e l cb rule outcome feasibility scope limited misses outside false sample gold pdf unchecked tuples undropped by
retyped problems pairs reconcile ledger error double all single extra missing incomplete break rules markers merge checks
already no needs date reason duplicate inv reference counts bundle exists sha differs invalid name gen spec assign assignment
decisions entries computed changed extraction yes na wrong value column row header defect novelty limit rewrite evidence
unsupported ambiguous partial attribute condition question source adjudicated family withheld command plausible reply records
candidates decided keyed
recheck neardup adjudicate unresolved unknown other f g i
tripwire target proposals exceeds""".split())  # last two lines: kinds, set codes F / G / I, labels and
# refusal reason words the tool emits
VOCAB |= {w for r in REASONS for w in r.split("-")}
# `error: <ExceptionName>` (main): only these class names pass; any other exception is `error: other`
ERROR_NAMES = ("KeyError", "ValueError", "TypeError", "IndexError", "AttributeError", "OSError", "FileNotFoundError",
               "JSONDecodeError", "StopIteration", "AssertionError", "UnicodeDecodeError", "ZeroDivisionError")
VOCAB |= {n.lower() for n in ERROR_NAMES}
VOCAB_DIGIT = {"sha256", "pji57", "pji78", "pji106", "gen10", "bv10", "h1", "h2", "n13", "v7a", "v7b", "v7c", "v8", "hf8",
               "hf10", "hg10", "hi9", "bv8", "hf8recheck"}
ID_TOKEN = re.compile(r"-?\d+(?:\.\d+)?%?|[0-9a-f]{64}|c[0-9a-f]{8}"
                      r"|(?:S|P|R|RX|PR)\d{4}"  # slots S (assign) / P (pilot), reserve R / PR, released reserve RX: 4 digits
                      r"|(?:M|W)\d{3}|(?:X|P)\d{2}"  # batches: marking M and writer W 3 digits, extraction X and PDF P 2 digits
                      r"|(?:hf10|hg10|hi9|hf8|hg8)-\d{3}"  # final set ids (merge: f"{prefix}-{n:03d}"; hf8 / hg8 reference rows)
                      r"|hg8-G\d{2}-\d{2}"  # held Benchmark-8 part A draft ids (batch hg8-GNN, row NN)
                      r"|(?:lf|lc|pf|gc|gt|ga|gi)-[0-9a-f]{12}"  # inventory ids: inv_id(prefix, ...) = prefix + 12 hex of sha256
                      r"|pv-\d{4}")  # PDF verifier record refs
# ids: only the forms this tool mints (and the sealed-set prefixes it relays); any other `word-NN` token must be made of
# vocabulary words, so `rpm-3000`, `mode-8`, `max-T1` or `open-loop` never pass; labels that would carry content are refused
DENY_LABELS = {"value", "answer", "question", "evidence", "text", "title", "item", "attribute", "condition", "topic", "name"}
WITHHELD = {"n": 0}


def relay_ok(text: str) -> bool:
    """Item 6g: every non-empty line is `label: value` pairs (`,` or `;` between pairs); a value is a token or a list of
    tokens. A number, percentage, digest or one of the id forms in ID_TOKEN passes; every other word (labels and tokens split at
    _ . -) must be in the fixed vocabulary. Anything else (sentences, question text, evidence) fails."""
    for line in str(text).splitlines():
        if not line.strip():
            continue
        if not RELAY_LINE.match(line):
            return False
        if any(lb.lower() in DENY_LABELS for lb in re.findall(r"([A-Za-z][A-Za-z0-9_]*)\s*[:=]", line)):
            return False
        for tok in re.findall(r"[A-Za-z0-9_.\-%]+", line):
            if ID_TOKEN.fullmatch(tok):
                continue
            if any(w and w.lower() not in VOCAB and w.lower() not in VOCAB_DIGIT and not w.isdigit()
                   for w in re.split(r"[_.\-%]", tok)):
                return False
    return True


def _withhold(log: Path | None = None) -> str:
    WITHHELD["n"] += 1
    p = (log or WORK / "relay.json")
    try:
        st = jload(p, {"withheld": 0})
        st["withheld"] = st.get("withheld", 0) + 1
        jsave(p, st)
    except OSError:
        pass
    return "withheld: 1"


def say(*parts, **kv) -> str:
    """The only way this tool prints: `label: value` pairs through the relay grammar."""
    items = [str(p) for p in parts] + [f"{k}: {_fmt(v)}" for k, v in kv.items()]
    line = ", ".join(items)
    out = line if relay_ok(line) else _withhold()
    print(out, flush=True)
    return out


def _fmt(v) -> str:
    if isinstance(v, (list, tuple, set)):
        return "[" + ", ".join(str(x) for x in v) + "]"
    if isinstance(v, float):
        return f"{v:.4f}"
    return str(v)


def relay(path: Path) -> str:
    """Item 6g: pass an agent reply file on only if it matches the grammar; otherwise withhold it and count."""
    txt = Path(path).read_text("utf-8")
    if relay_ok(txt):
        for line in txt.splitlines():
            print(line, flush=True)
        return txt
    msg = _withhold()
    print(msg, flush=True)
    return msg


# ------------------------------------------------------------------ gen10 (item 8) and the lock (item 6f)
def gen10_path() -> Path:
    return BASE / "gen10.py"


def gen10(check_hash: bool = True):
    """Import WORK/gen10.py; its sha256 must equal gen1_sets.GEN10_SHA256 (H1) and its SPEC must equal this module's."""
    p = gen10_path()
    if not p.exists():
        raise Refused("refused: gen10_absent")
    src = p.read_bytes()
    if check_hash and sha_bytes(src) != gen1_sets.GEN10_SHA256:
        raise Refused("refused: gen10_sha256_mismatch")
    # execute exactly the hashed bytes (no import machinery: no .pyc read or written inside the sealed directory)
    mod = types.ModuleType("gen10")
    mod.__file__ = str(p)
    sys.modules["gen10"] = mod
    try:
        exec(compile(src, str(p), "exec"), mod.__dict__)
    finally:
        sys.modules.pop("gen10", None)
    if getattr(mod, "SPEC", None) != SPEC:
        raise Refused("refused: gen10_spec_mismatch")
    return mod


def _current_docs() -> list[dict]:
    docs = json.loads((ROOT / "corpus.json").read_text("utf-8"))["documents"]
    return [d for d in docs if d.get("is_current") and d.get("enabled", True)]


def corpus_pdfs() -> list[Path]:
    return [ROOT / d["source_pdf"] for d in _current_docs()]


def doc_pdfs() -> dict[str, str]:
    """doc_id -> source PDF of the current, enabled documents (paired per document, never by list position)."""
    return {d["doc_id"]: str(ROOT / d["source_pdf"]) for d in _current_docs()}


def lock_paths() -> dict[str, Path]:
    """Item 6f: code, gen10 / plan / inventory, lookup index, lookup.py, chunks, corpus.json and the five source PDFs."""
    out = {"eval/bv10.py": ROOT / "eval" / "bv10.py", "eval/bv2.py": ROOT / "eval" / "bv2.py",
           "eval/benchmark.py": ROOT / "eval" / "benchmark.py", "gen1_sets.py": ROOT / "gen1_sets.py",
           "gen10.py": BASE / "gen10.py", "plan.json": BASE / "plan.json", "inventory.jsonl": BASE / "inventory.jsonl",
           "index/lookup.jsonl": ROOT / "index" / "lookup.jsonl", "index/lookup.meta.json": ROOT / "index" / "lookup.meta.json",
           "lookup.py": ROOT / "lookup.py", "index/chunks.jsonl": CHUNKS, "corpus.json": ROOT / "corpus.json"}
    for p in corpus_pdfs():
        out["pdf:" + p.name] = p
    return out


def _hashes() -> dict[str, str | None]:
    return {k: (sha_bytes(p.read_bytes()) if p.exists() else None) for k, p in lock_paths().items()}


def lock(date: str | None = None) -> dict:
    st = jload(BASE / "lock.json", {"history": []})
    if st.get("hashes") and not st.get("unlocked"):
        cur = _hashes()
        if any(cur.get(k) != v for k, v in st["hashes"].items()):
            raise Refused("refused: lock_needs_unlock")  # item 6f: a mismatch is never re-recorded without a dated unlock
    st["hashes"], st["locked_at"] = _hashes(), date or now()
    st["history"].append({"event": "lock", "at": st["locked_at"]})
    st["unlocked"] = False
    jsave(BASE / "lock.json", st)
    say("locked: 1", files=len(st["hashes"]), absent=sum(v is None for v in st["hashes"].values()))
    return st


def unlock(date: str, reason: str) -> None:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date) or not reason.strip():
        raise Refused("refused: unlock_needs_date_reason")
    st = jload(BASE / "lock.json")
    if st is None:
        raise Refused("refused: no_lock")
    st["unlocked"] = True
    st["history"].append({"event": "unlock", "date": date, "reason": reason, "at": now()})
    jsave(BASE / "lock.json", st)
    say("unlock: 1")


def lock_check(allow_new: tuple = ()) -> None:
    """Every command refuses on a mismatch until a dated unlock is recorded. A file the lock recorded as absent may be
    created only by the command that produces it (`allow_new`: inv-hash -> inventory.jsonl, assign -> plan.json)."""
    st = jload(BASE / "lock.json")
    if st is None:
        raise Refused("refused: no_lock")
    if st.get("unlocked"):
        return
    cur = _hashes()
    bad = [k for k, v in st["hashes"].items() if cur.get(k) != v and not (v is None and k in allow_new)]
    if bad:
        raise Refused(f"refused: lock_mismatch, n: {len(bad)}")


def lock_record(name: str) -> None:
    """The producing command records its own new output in the lock (dated); a changed existing file still refuses."""
    st = jload(BASE / "lock.json")
    if st["hashes"].get(name) is not None and not st.get("unlocked"):
        raise Refused("refused: lock_mismatch, n: 1")
    st["hashes"][name] = sha_bytes(lock_paths()[name].read_bytes())
    st["history"].append({"event": "record", "file": name, "at": now()})
    jsave(BASE / "lock.json", st)


# ------------------------------------------------------------------ ledger (items 6a, 6e)
LEDGER = "ledger.jsonl"
TERMINAL_DROP = "dropped"


def ledger() -> list[dict]:
    return lload(WORK / LEDGER)


def ledger_add(entries: list[dict]) -> None:
    """Append-only: one JSON line per entry {id, status, step, agent_file, reason_code, matched_ref, row_sha256, at}."""
    WORK.mkdir(parents=True, exist_ok=True)
    with (WORK / LEDGER).open("a", encoding="utf-8") as f:
        for e in entries:
            row = {"id": e["id"], "status": e["status"], "step": e.get("step"), "agent_file": e.get("agent_file"),
                   "reason_code": e.get("reason_code"), "matched_ref": e.get("matched_ref"),
                   "row_sha256": e.get("row_sha256"), "at": e.get("at") or now()}
            for k in ("replaced_by", "date", "batch", "note"):
                if e.get(k) is not None:
                    row[k] = e[k]
            f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def status_map(entries: list[dict] | None = None) -> dict[str, str]:
    """Current status per id: the last drop / undrop / unaskable / kept / rewritten / unsettled entry wins; step markers
    (status passed) never change it."""
    out: dict[str, str] = {}
    for e in entries if entries is not None else ledger():
        if e["status"] == "undropped":
            out[e["id"]] = "live"
        elif e["status"] != "passed":
            out[e["id"]] = e["status"]
    return out


def is_live(i: str, st: dict) -> bool:
    return st.get(i, "live") not in (TERMINAL_DROP, "unaskable", "unsettled", "voided")


def passed(entries: list[dict]) -> dict[str, dict[str, str]]:
    """{id: {step: row_sha256}} from status passed entries (latest per step)."""
    out: dict[str, dict] = defaultdict(dict)
    for e in entries:
        if e["status"] == "passed":
            out[e["id"]][e["step"]] = e["row_sha256"]
    return out


def undrop(i: str, date: str, reason: str) -> None:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date) or not reason.strip():
        raise Refused("refused: undropped_needs_date_reason")
    if status_map().get(i) != TERMINAL_DROP:
        raise Refused(f"refused: not_dropped, id: {i}")
    ledger_add([{"id": i, "status": "undropped", "step": "undrop", "date": date, "note": reason}])
    say(undropped=i)


def row_sha(q: dict) -> str:
    return sha_obj([q.get("question"), q.get("answer_key"), q.get("relevant"), q.get("expected_gate")])


# ------------------------------------------------------------------ chunks, sections
def chunks() -> list[dict]:
    return benchmark.load_jsonl(CHUNKS)


def section_text(chs: list[dict]) -> dict[tuple, dict]:
    out: dict[tuple, dict] = {}
    for c in chs:
        s = out.setdefault((c["doc_id"], c["section_index"]), {"title": c.get("section_title") or "", "text": [],
                                                              "chunks": [], "pages": set()})
        s["text"].append(c["text"])
        s["chunks"].append(c["chunk_id"])
        s["pages"].update(range(c["pages"][0], c["pages"][1] + 1) if c.get("pages") else [])
    return {k: {**v, "text": "\n".join(v["text"]), "pages": sorted(v["pages"])} for k, v in out.items()}


def section_list(chs: list[dict], batch_chars: int = SPEC["batch_chars"]) -> list[dict]:
    """Item 3b: every section of the five documents except revision history and tables of contents (EXCLUDE_TITLE on the
    section title or its first path element), dealt in document order into batches of about `batch_chars` characters (a
    longer section is a batch of its own). The 31 non-allow-list tables and the keyless rows stay inside their sections."""
    secs = section_text(chs)
    path = {(c["doc_id"], c["section_index"]): c.get("section_path") or [] for c in chs}
    batches, cur, size = [], [], 0
    for doc in sorted({d for d, _ in secs}):
        for key in sorted(k for k in secs if k[0] == doc):
            s = secs[key]
            if EXCLUDE_TITLE.search(s["title"]) or any(EXCLUDE_TITLE.search(p) for p in path[key][:1]):
                continue
            n = len(s["text"])
            if cur and (size + n > batch_chars or cur[-1][0] != doc):
                batches.append(cur)
                cur, size = [], 0
            cur.append(key)
            size += n
    if cur:
        batches.append(cur)
    return [{"batch": f"X{i:02d}", "sections": [list(k) for k in b], "chars": sum(len(secs[k]["text"]) for k in b)}
            for i, b in enumerate(batches, 1)]


def cmd_sections() -> None:
    lock_check()
    chs = chunks()
    secs, bl = section_text(chs), section_list(chs)
    for b in bl:
        (WORK / "src").mkdir(parents=True, exist_ok=True)
        (WORK / "src" / f"{b['batch']}.txt").write_text("".join(
            f"=== {d} s{i} | {secs[(d, i)]['title']} ===\n{secs[(d, i)]['text']}\n\n" for d, i in b["sections"]), "utf-8")
    jsave(WORK / "sections.json", bl)
    say(batches=len(bl), sections=sum(len(b["sections"]) for b in bl), chars=sum(b["chars"] for b in bl))


def cmd_prep() -> None:
    """Agent inputs that hold corpus text only: corpus.txt (every section), src_pji.txt (the three PJI manuals), products.txt
    (product ids and aliases), completeness_sections.json (the 5 seeded audit sections, item 3c)."""
    lock_check()
    secs = section_text(chunks())
    def dump(keys):
        return "".join(f"=== {d} s{i} | {secs[(d, i)]['title']} ===\n{secs[(d, i)]['text']}\n\n" for d, i in keys)
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "corpus.txt").write_text(dump(sorted(secs)), "utf-8")
    (WORK / "src_pji.txt").write_text(dump(sorted(k for k in secs if k[0].startswith("pji"))), "utf-8")
    reg = json.loads((ROOT / "product_registry.json").read_text("utf-8"))["products"]
    (WORK / "products.txt").write_text("".join(f"{p}: {', '.join(e['aliases'])}\n" for p, e in sorted(reg.items())), "utf-8")
    jsave(WORK / "completeness_sections.json", completeness_sections())
    say(sections=len(secs), files=4)


# ------------------------------------------------------------------ item 3a: lookup facts (deterministic)
def lookup_records() -> list[dict]:
    return lload(lookup.INDEX)


def key_of(r: dict) -> tuple | None:
    """Item 3a key identity: (kind, key type, lo, sub_lo) over single-value, non-area, non-merged rows. Excluded: area rows,
    keyless rows (keys == []), merged rows (more than one key in the key cell) and range rows (lo != hi of the key; a
    sub-index range is kept, keyed on sub_lo; interpretation recorded in the Result: it reproduces 356 / 890 / 141)."""
    ks = r["keys"]
    if r["area_row"] or not ks or len(ks) > 1 or ks[0]["lo"] != ks[0]["hi"]:
        return None
    k = ks[0]
    return (r["kind"], k["type"], k["lo"], k["sub_lo"])


def exclusion_counts(recs: list[dict]) -> Counter:
    c = Counter()
    for r in recs:
        ks = r["keys"]
        c["area" if r["area_row"] else "keyless" if not ks else "merged" if len(ks) > 1 else "range" if ks[0]["lo"] != ks[0]["hi"]
          else "pool"] += 1
    return c


def _attr_val(r: dict, a: str):
    v = r["typed"].get(a)
    return v["verbatim"] if a == "access" and v else v


def _table_title(r: dict) -> str:
    return re.sub(r"^[0-9.]+\s*", "", r["section_path"][-1]).strip()


def _row_context(r: dict) -> dict:
    """Where a row applies: drive family (T7 chapter, or the chapter of a T9 table), PDO-mapping setting (09-26 = 0 / 1
    tables), table id and the table's section title (verbatim)."""
    nums = lookup.section_numbers(r["section_path"])
    fam = r["applicability"]["drive_family"] or (CHAPTER_FAMILY.get(nums[0]) if r["table_id"] in ("T7", "T9") and nums else None)
    m = re.search(r"(?:09-26|PDO Mapping)[^=]*=\s*([01])", r["section_path"][-1])
    return {"family": fam, "setting": f"09-26={m[1]}" if m else None, "table": r["table_id"], "title": r["section_path"][-1]}


def key_display(k: tuple) -> str:
    kind, t, lo, sub = k
    s = lookup.render(t, lo)
    return s + (f" sub {sub:02X}h" if sub is not None else "")


def inv_id(prefix: str, *parts) -> str:
    return f"{prefix}-{sha_obj(parts)[:12]}"


def lookup_facts(recs: list[dict], chs: list[dict]) -> dict:
    """Item 3a: the lookup inventory. One fact per (key, attribute) when the values coincide (applicability = where the key
    exists; cond:scope when it is missing from a family that has its table), a key-level I-COND item plus one value fact per
    distinct value when values differ (condition = the families / settings / table contexts of that value's rows).
    Notes-only keys give one `notes` fact. row_eligible = Lookup-1 item 17 (lookup.gold_keys of a chunk holding the key)."""
    by_chunk = {c["chunk_id"]: c for c in chs}
    gk = {cid: lookup.gold_keys(c) for cid, c in by_chunk.items()}
    keys: dict[tuple, list[dict]] = {}
    for r in recs:
        k = key_of(r)
        if k is not None:
            keys.setdefault(k, []).append(r)
    title_fams: dict[str, set] = defaultdict(set)
    for r in recs:
        if r["table_id"] == "T7":
            title_fams[_table_title(r)].add(r["applicability"]["drive_family"])
    facts, icond, n_scope = [], [], 0
    for k, rs in keys.items():
        home = by_chunk[rs[0]["source"]["chunk_id"]]
        hs = (home["doc_id"], home["section_index"])
        elig = any((k[1], k[2]) in gk.get(r["source"]["chunk_id"], ()) for r in rs)
        t7 = [r for r in rs if r["table_id"] == "T7"]
        fams = sorted({r["applicability"]["drive_family"] for r in t7})
        tab_fams = sorted(set().union(*[title_fams[_table_title(r)] for r in t7])) if t7 else []
        scope_limited = bool(t7) and set(fams) < set(tab_fams)
        n_scope += scope_limited
        ctx = [_row_context(r) for r in rs]
        applic = {"families": fams or None, "tables": sorted({r["table_id"] for r in rs}),
                  "doc": rs[0]["applicability"]["doc_id"]}
        base = {"doc_id": hs[0], "section_index": hs[1], "item": key_display(k), "key": list(k), "source": "lookup",
                "in_lookup": True, "row_eligible": elig, "pdf_check": None, "type": "lookup", "home": list(hs),
                "pages": sorted({p for r in rs for p in range(r["source"]["pages"][0], r["source"]["pages"][1] + 1)}),
                "tables": applic["tables"]}
        attrs = [a for a in SPEC["lookup_attrs"] if any(_attr_val(r, a) is not None for r in rs)]
        differing = [a for a in SPEC["lookup_attrs"] if len({_attr_val(r, a) for r in rs}) > 1]
        if not attrs:  # notes-only key: counts once
            notes = " | ".join(f"{h}: {c}" for h, c in (rs[0]["typed"].get("notes") or []))
            facts.append({**base, "inv_id": inv_id("lf", k, "notes"), "attribute": "notes", "value": notes,
                          "applicability": applic, "condition": None, "cond": "scope" if scope_limited else None,
                          "evidence": rs[0]["row_text"], "lookup_record_ids": [r["record_id"] for r in rs], "kind": "fact"})
            continue
        for a in attrs:
            groups: dict[str, list[int]] = {}
            for i, r in enumerate(rs):
                v = _attr_val(r, a)
                if v is not None:
                    groups.setdefault(v, []).append(i)
            multi = len(groups) > 1
            for v, idx in groups.items():
                gctx = [ctx[i] for i in idx]
                if multi:
                    cond, token = _condition(gctx, [ctx[i] for i in range(len(rs)) if i not in idx])
                else:
                    cond, token = ("scope", ",".join(fams)) if scope_limited else (None, None)
                facts.append({**base, "inv_id": inv_id("lf", k, a, v), "attribute": a, "value": v,
                              "pages": sorted({p for i in idx for p in range(rs[i]["source"]["pages"][0],
                                                                            rs[i]["source"]["pages"][1] + 1)}),
                              "applicability": {**applic, "families": sorted({c["family"] for c in gctx if c["family"]}) or None},
                              "condition": token, "cond": cond, "type": "cond" if multi else "lookup",
                              "evidence": rs[idx[0]]["row_text"], "lookup_record_ids": [rs[i]["record_id"] for i in idx],
                              "kind": "fact"})
        if differing:
            vals = [{"attribute": a, "value": f["value"], "condition": f["condition"], "cond": f["cond"], "inv_id": f["inv_id"]}
                    for f in facts if f["key"] == list(k) and f["attribute"] in differing]
            icond.append({**base, "inv_id": inv_id("lc", k), "attribute": differing, "value": vals, "condition": None,
                          "cond": None, "applicability": applic, "evidence": rs[0]["row_text"], "type": "i-cond",
                          "lookup_record_ids": [r["record_id"] for r in rs], "kind": "i-cond"})
    # facts whose value differs keep type cond only for the F stratum; the lookup stratum is row-eligible single-value facts
    for f in facts:
        if f["type"] == "lookup" and not f["row_eligible"]:
            f["type"] = "table-gap"
    n_facts = len({(tuple(f["key"]), f["attribute"]) for f in facts})
    return {"keys": len(keys), "facts_key_attr": n_facts, "value_facts": len(facts), "icond": len(icond),
            "scope_limited": n_scope, "home_sections": len({tuple(f["home"]) for f in facts}),
            "rows": facts + icond, "excluded": dict(exclusion_counts(recs))}


def _condition(inside: list[dict], outside: list[dict]) -> tuple[str, str]:
    """The condition kind and verbatim token that separates one value's rows from the key's other rows."""
    fi, fo = {c["family"] for c in inside}, {c["family"] for c in outside}
    si, so = {c["setting"] for c in inside}, {c["setting"] for c in outside}
    if fi.isdisjoint(fo) and None not in fi:
        return "family", ",".join(sorted(fi))
    if si.isdisjoint(so) and None not in si:
        return "mode", ",".join(sorted(si))
    return "context", " ; ".join(sorted({c["title"] for c in inside}))


def cap_ceiling(rows: list[dict], cap: int) -> int:
    """Keys available under a per-home-section key cap (key cap 1), before marking (facts table, item 5e)."""
    home: dict[tuple, set] = defaultdict(set)
    for f in rows:
        if f.get("key"):
            home[tuple(f["home"])].add(tuple(f["key"]))
    return sum(min(cap, len(v)) for v in home.values())


def cmd_inv_lookup() -> None:
    lock_check()
    res = lookup_facts(lookup_records(), chunks())
    lsave(WORK / "inv" / "lookup.jsonl", res["rows"])
    say(keys=res["keys"], facts=res["facts_key_attr"], icond=res["icond"], scope_limited=res["scope_limited"],
        sections=res["home_sections"])


# ------------------------------------------------------------------ item 3c: prose extraction checks
EXTRACT_FIELDS = {"doc_id", "section_index", "item", "attribute", "value", "condition", "evidence"}


def inv_check(rows: list[dict], batch: dict, secs: dict) -> list[str]:
    """Item 3c: refuse a tuple whose evidence is not verbatim in its section, whose section is not in the batch, or whose
    fields are wrong (PJI tuples also carry `product`). Returns line numbers with reason codes (never text)."""
    allowed = {tuple(s) for s in batch["sections"]}
    bad = []
    for n, t in enumerate(rows, 1):
        need = EXTRACT_FIELDS | ({"product"} if str(t.get("doc_id", "")).startswith("pji") else set())
        if not isinstance(t, dict) or not need <= set(t):
            bad.append(f"line{n}: fields")
        elif (t["doc_id"], t["section_index"]) not in allowed:
            bad.append(f"line{n}: section")
        elif not t["evidence"] or t["evidence"] not in secs[(t["doc_id"], t["section_index"])]["text"]:
            bad.append(f"line{n}: evidence")
        elif not str(t["value"]).strip():
            bad.append(f"line{n}: value")
    return bad


def cmd_inv_check(path: str) -> int:
    lock_check()
    p = WORK / path
    m = re.fullmatch(r"extract/(X\d+)\.(\d+)\.jsonl", path)
    if not m:
        raise Refused("refused: file_name")
    batch = next(b for b in jload(WORK / "sections.json") if b["batch"] == m[1])
    rows = lload(p)
    bad = inv_check(rows, batch, section_text(chunks()))
    if bad:
        (WORK / "check").mkdir(parents=True, exist_ok=True)
        (WORK / "check" / f"{m[1]}.{m[2]}.inv.txt").write_text("".join(x + "\n" for x in bad), "utf-8")
        say(batch=m[1], run=int(m[2]), rows=len(rows), rejected=len(bad))
        return 1
    st = jload(WORK / "extract_ok.json", {})
    st[path] = sha_bytes(p.read_bytes())
    jsave(WORK / "extract_ok.json", st)
    say(batch=m[1], run=int(m[2]), rows=len(rows), accepted=len(rows))
    return 0


def _tkey(t: dict) -> tuple:
    return (t["doc_id"], t["section_index"], norm(t["item"]), norm(t["attribute"]), norm(t["value"]))


def _vsq(v) -> str:
    """Value form for the same-fact test: norm, all whitespace removed, a trailing full stop dropped."""
    return re.sub(r"\s+", "", norm("" if v is None else v)).rstrip(".。")


def _vspan(t: dict, secs: dict) -> tuple[int, int] | None:
    """Character span of the tuple's value in its section text: the evidence's occurrence plus the value's offset in it (the
    whole evidence when the value is not written verbatim in it). None, so the tuple pairs only on an equal key, when the
    section or evidence is not found or the span is not unique: the evidence occurs twice in the section or the value
    twice in the evidence (review r1: `| DLC | 8 | 8 |` would pair two facts and drop one from the union)."""
    txt = (secs.get((t.get("doc_id"), t.get("section_index"))) or {}).get("text", "")
    ev = t.get("evidence") or ""
    e0 = txt.find(ev) if ev else -1
    if e0 < 0 or txt.count(ev) > 1:
        return None
    v = str(t.get("value") or "")
    if v and ev.count(v) > 1:
        return None
    off = ev.find(v) if v else -1
    return (e0 + off, e0 + off + len(v)) if off >= 0 else (e0, e0 + len(ev))


def _dedup(rows: list[dict]) -> list[dict]:
    seen, out = set(), []
    for t in rows:
        if _tkey(t) not in seen:
            seen.add(_tkey(t))
            out.append(t)
    return out


def same_fact_pairs(a: list[dict], b: list[dict], secs: dict) -> list[tuple[int, int]]:
    """Item 3c same-fact rule (claude_2, 2026-10-30, decision 16; run 4 ruling 3): two tuples state one fact when they have
    the same doc and section, the same value (`_vsq`) and overlapping value spans in the section text (position anchor).
    Item and attribute are free-text labels and do not count (run 4 pilot: 53 of 67 one-run-only tuples differed only
    there). Equal `_tkey` always pairs. One-to-one: exact pairs first, then the largest span overlap, then index order."""
    sa, sb = [_vspan(t, secs) for t in a], [_vspan(t, secs) for t in b]
    cand = []
    for i, t in enumerate(a):
        for j, o in enumerate(b):
            if _tkey(t) == _tkey(o):
                cand.append((0, 0, i, j))
            elif (t["doc_id"], t["section_index"]) == (o["doc_id"], o["section_index"]) and _vsq(t["value"]) == _vsq(o["value"]):
                x, y = sa[i], sb[j]
                ov = min(x[1], y[1]) - max(x[0], y[0]) if x and y else 0
                if ov > 0:
                    cand.append((1, -ov, i, j))
    used_a, used_b, pairs = set(), set(), []
    for _, _, i, j in sorted(cand):
        if i not in used_a and j not in used_b:
            used_a.add(i)
            used_b.add(j)
            pairs.append((i, j))
    return pairs


def agreement(a: list[dict], b: list[dict], secs: dict | None = None) -> tuple[int, int]:
    """Item 3c: matched / union of two extractions of one batch under the same-fact rule (`same_fact_pairs`)."""
    x, y = _dedup(a), _dedup(b)
    k = len(same_fact_pairs(x, y, secs or {}))
    return k, len(x) + len(y) - k


def union_runs(runs: list[list[dict]], secs: dict) -> list[dict]:
    """Item 3c "the union is used, once": the first run's tuples plus every later tuple that states no fact already kept
    (same rule as `agreement`)."""
    out: list[dict] = []
    for r in runs:
        r = _dedup(r)
        hit = {j for _, j in same_fact_pairs(out, r, secs)}
        out += [t for j, t in enumerate(r) if j not in hit]
    return out


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def double_batches(batches: list[dict], share: float = SPEC["double_share"], seed: int = SPEC["seed"]) -> list[str]:
    """Item 3c: the seeded 15 % of batches extracted twice."""
    names = sorted(b["batch"] for b in batches)
    return sorted(random.Random(seed).sample(names, max(1, math.ceil(share * len(names))))) if names else []


def pilot_batches() -> list[str]:
    """Pilot mode (item 6d, ruling 3): the batches with an accepted extraction run in this (pilot) work dir."""
    return sorted({k.split("/")[1].split(".")[0] for k in jload(WORK / "extract_ok.json", {})})


def coverage_batches() -> list[dict]:
    """The batches `agreement` and `inv-merge` cover: every section batch in full mode (all must be extracted); in pilot
    mode only the batches the pilot extracted (refused when it extracted none)."""
    bl = jload(WORK / "sections.json")
    if not PILOT:
        return bl
    if bl is None:
        raise Refused("refused: sections_missing")
    done = set(pilot_batches())
    if not done:
        raise Refused("refused: pilot_no_extraction")
    return [b for b in bl if b["batch"] in done]


def cmd_agreement() -> int:
    lock_check()
    ok = jload(WORK / "extract_ok.json", {})
    m = u = 0
    secs = None
    for b in double_batches(coverage_batches()):
        r1, r2 = f"extract/{b}.1.jsonl", f"extract/{b}.2.jsonl"
        if r1 not in ok or r2 not in ok:
            raise Refused(f"refused: double_extraction_missing, batch: {b}")
        secs = secs if secs is not None else section_text(chunks())
        k, n = agreement(lload(WORK / r1), lload(WORK / r2), secs)
        m, u = m + k, u + n
    lo, hi = wilson(m, u)
    rule = "double_all" if u and m / u < SPEC["agreement_min"] else "single"
    jsave(WORK / "agreement.json", {"matched": m, "union": u, "wilson": [lo, hi], "rule": rule})
    say(matched=m, union=u, agreement=round(m / u, 4) if u else 0, lower=round(lo, 4), upper=round(hi, 4), rule=rule)
    return 0


ATTR_ALIAS = {"name": ("name", "description", "名稱", "說明", "object name"), "data_type": ("data type", "datatype", "資料型態", "型態"),
              "access": ("access", "read or write", "r/w", "讀寫", "存取"), "default": ("default", "預設值", "初始值"),
              "reference_value": ("reference value", "example value", "參考值")}


def _attr_name(a: str) -> str | None:
    x = norm(a)
    return next((k for k, v in ATTR_ALIAS.items() if any(x == norm(w) for w in v)), None)


def merge_extraction(tuples: list[dict], lfacts: list[dict]) -> list[dict]:
    """Item 3c: a tuple naming a lookup key (item 5 written form) with the same attribute merges into that lookup fact;
    any other table tuple (evidence is a table row) gets in_lookup false and type table-gap; prose tuples get type prose,
    or cond when they carry a condition; PJI tuples carry their product. Duplicates (same _tkey) collapse."""
    idx = defaultdict(list)
    for f in lfacts:
        if f["kind"] == "fact":
            idx[f["attribute"]].append(f)
    out, seen = [], set()
    for t in tuples:
        tk = _tkey(t)
        if tk in seen:
            continue
        seen.add(tk)
        a, nitem = _attr_name(t["attribute"]), norm(t["item"])
        hit = next((f for f in idx.get(a, []) if lookup.written_forms(f["key"][1], f["key"][2]).search(nitem)), None) if a else None
        if hit:
            hit.setdefault("prose_evidence", []).append([t["doc_id"], t["section_index"]])
            continue
        table = t["evidence"].lstrip().startswith("|")
        cond = (t.get("condition") or "").strip() or None
        typ = "table-gap" if table else ("cond" if cond else "prose")
        out.append({"inv_id": inv_id("pf", *tk, cond), "doc_id": t["doc_id"], "section_index": t["section_index"],
                    "item": t["item"], "attribute": t["attribute"], "value": t["value"], "condition": cond,
                    "cond": "context" if cond else None, "evidence": t["evidence"], "source": "prose", "in_lookup": False,
                    "lookup_record_ids": [], "row_eligible": False, "kind": "fact", "type": typ,
                    "applicability": {"products": [t["product"]] if t.get("product") else None, "doc": t["doc_id"]},
                    "home": [t["doc_id"], t["section_index"]], "pdf_check": None,
                    "doc_pji": str(t["doc_id"]).startswith("pji")})
    return out


def cmd_inv_merge() -> None:
    lock_check()
    ok = jload(WORK / "extract_ok.json", {})
    rule = (jload(WORK / "agreement.json") or {}).get("rule")
    if rule is None:
        raise Refused("refused: agreement_not_computed")
    tuples, secs = [], section_text(chunks())
    for b in coverage_batches():
        runs = sorted(k for k in ok if k.startswith(f"extract/{b['batch']}."))
        if not runs or (rule == "double_all" and len(runs) < 2):
            raise Refused(f"refused: extraction_missing, batch: {b['batch']}")
        rows = []
        for r in runs:
            if sha_bytes((WORK / r).read_bytes()) != ok[r]:
                raise Refused(f"refused: extraction_changed, batch: {b['batch']}")
            rows.append(lload(WORK / r))
        tuples += union_runs(rows, secs)  # union of every accepted run, once, under the same-fact rule (item 3c)
    lf = lload(WORK / "inv" / "lookup.jsonl")
    prose = merge_extraction(tuples, lf)
    lsave(WORK / "inv" / "lookup.jsonl", lf)
    lsave(WORK / "inv" / "prose.jsonl", prose)
    say(tuples=len(tuples), facts=len(prose), table_gap=sum(p["type"] == "table-gap" for p in prose))


def cmd_completeness(path: str) -> None:
    """Item 3c optional audit, adopted: found / (found + inventory facts in the 5 seeded sections); report only."""
    lock_check()
    secs = completeness_sections()
    found = lload(WORK / path)
    inv = [f for f in lload(WORK / "inv" / "prose.jsonl") + lload(WORK / "inv" / "lookup.jsonl")
           if [f["doc_id"], f["section_index"]] in secs]
    k, n = len(found), len(found) + len(inv)
    jsave(WORK / "completeness.json", {"found": k, "inventory": len(inv), "estimate": k / n if n else None})
    say(found=k, total=n)


def completeness_sections(seed: int = SPEC["seed"]) -> list[list]:
    bl = jload(WORK / "sections.json") or []
    allsec = sorted([d, i] for b in bl for d, i in b["sections"])
    return sorted(random.Random(seed + 3).sample(allsec, min(SPEC["completeness_sections"], len(allsec))))


# ------------------------------------------------------------------ item 3d: PDF verifier
def pdf_batches(rows: list[dict], per: int = 20) -> list[dict]:
    """Verifier records: opaque ref, key, attribute, page numbers and the PDF path; never row_text, typed or chunks."""
    pdfs = doc_pdfs()
    facts = [f for f in rows if f["source"] == "lookup" and f["kind"] == "fact"]
    out = []
    for n in range(0, len(facts), per):
        recs = {f"pv-{n + j + 1:04d}": {"key": f["item"], "attribute": f["attribute"], "pages": f["pages"],
                                        "condition": f.get("condition"), "pdf": pdfs.get(f["doc_id"])}
                for j, f in enumerate(facts[n:n + per])}
        out.append({"batch": f"P{n // per + 1:02d}", "records": recs,
                    "map": {r: facts[n + j]["inv_id"] for j, r in enumerate(recs)}})
    return out


HEADER_OF = {"name": ("Description", "Error code Description", "Object", "名稱"), "data_type": ("Data Type",),
             "access": ("Read or Write", "R/W"), "default": ("預設值", "Default"), "reference_value": ("參考值", "Example Value")}


def pdf_verdict(fact: dict, got: dict, siblings: list[dict]) -> str:
    """Item 3d: 'gold' when the verifier's value equals the inventory value after B2 normalisation for the same row and
    attribute; otherwise the Lookup-1 finding kind: header defect, wrong column, wrong row or wrong value."""
    v = norm(got.get("value", ""))
    if got.get("found") is False or not v:
        return "excluded:wrong-value"
    if v == norm(fact["value"]) and got.get("row_matches_key", True):
        col = got.get("column")
        if col and fact["attribute"] in HEADER_OF and norm(col) not in {norm(h) for h in HEADER_OF[fact["attribute"]]}:
            return "excluded:header-defect"
        return "gold"
    if any(norm(s["value"]) == v for s in siblings if s["key"] == fact["key"] and s["attribute"] == fact["attribute"]
           and s["inv_id"] != fact["inv_id"]):
        return "unsettled:other-condition-row"  # another family's / setting's row of the same key: not gold, not a finding
    same_key = [s for s in siblings if s["key"] == fact["key"] and s["attribute"] != fact["attribute"]]
    if any(norm(s["value"]) == v for s in same_key):
        return "excluded:wrong-column"
    if any(norm(s["value"]) == v for s in siblings if s["key"] != fact["key"] and s["attribute"] == fact["attribute"]):
        return "excluded:wrong-row"
    return "excluded:wrong-value"


def cmd_pdf_batches() -> None:
    lock_check()
    bs = pdf_batches(lload(WORK / "inv" / "lookup.jsonl"))
    for b in bs:
        jsave(WORK / "pdf" / "in" / f"{b['batch']}.json", b["records"])
    jsave(WORK / "pdf" / "map.json", {r: i for b in bs for r, i in b["map"].items()})
    say(batches=len(bs), facts=sum(len(b["records"]) for b in bs))


def apply_pdf(rows: list[dict], refmap: dict, out: dict, page_of: dict | None = None) -> Counter:
    by = {f["inv_id"]: f for f in rows}
    c = Counter()
    for ref, got in out.items():
        f = by.get(refmap.get(ref))
        if f is None:
            c["unknown"] += 1
            continue
        verdict = pdf_verdict(f, got, rows)
        f["pdf_check"] = {"page": got.get("page"), "verdict": verdict}
        c[verdict] += 1
    return c


def _pdf_label(verdict: str) -> str:
    """A pdf_verdict (`excluded:wrong-row`, `unsettled:other-condition-row`) or `unknown` as a relay label."""
    return verdict.replace("excluded:", "excluded_").replace("unsettled:", "unsettled_").replace("-", "_")


def cmd_pdf_apply(path: str) -> None:
    lock_check()
    rows = lload(WORK / "inv" / "lookup.jsonl")
    c = apply_pdf(rows, jload(WORK / "pdf" / "map.json", {}), jload(WORK / path, {}))
    lsave(WORK / "inv" / "lookup.jsonl", rows)
    say(gold=c["gold"], **{_pdf_label(k): v for k, v in c.items() if k != "gold"})


# ------------------------------------------------------------------ item 3e: Gate inventories
GATE_KINDS = ("clarify", "trap", "abstain", "i-abstain")


def absence_ok(a: dict) -> bool:
    """Item 3e absence audit: absent in all five documents, at least 3 keyword forms, zh and en."""
    return bool(a) and a.get("absent") is True and len(set(a.get("forms") or [])) >= 3 and {"zh", "en"} <= set(a.get("langs") or []) \
        and set(a.get("documents") or []) >= {"canopen", "mit", "pji57", "pji78", "pji106"}


def key_resolver(facts: list[dict]):
    """Item 7c for I-ABSTAIN: the proposer copies the key as written in iabstain_src.json (key_display of a lookup fact) with
    its doc_id and section_index; it is resolved to the lookup key identity (kind, type, lo, sub_lo) of a lookup fact in that
    section (exact display first, then the key's written forms). None unless exactly one key matches (refused)."""
    by_sec: dict[tuple, dict] = defaultdict(dict)
    for f in facts:
        if f.get("key") and f.get("source") == "lookup":
            by_sec[(f["doc_id"], f["section_index"])][tuple(f["key"])] = norm(f["item"])

    def resolve(written, doc_id, section_index):
        w = norm(str(written or "")).strip()
        cands = by_sec.get((doc_id, section_index), {})
        hits = [k for k, disp in cands.items() if disp == w]
        if not hits and w:
            hits = [k for k in cands if (m := lookup.written_forms(k[1], k[2]).search(w)) and m.start() == 0
                    and k[3] is None and m.end() == len(w)]
        return list(hits[0]) if len(set(hits)) == 1 else None
    return resolve


def gate_add(kind: str, cands: list[dict], audit: dict, resolve=None) -> tuple[list[dict], Counter]:
    """Candidates -> inventory records. clarify (partial gaps need the audit), trap PASS (a fact) / trap ABSTAIN (audit),
    abstain (audit; scope generic / product / canopen / mit), i-abstain (audit). Topic key = normalised attribute or topic."""
    out, c = [], Counter()
    for t in cands:
        need_audit = kind in ("abstain", "i-abstain") or (kind == "trap" and t.get("gold") == "ABSTAIN") \
            or (kind == "clarify" and t.get("partial"))
        if need_audit and not absence_ok(audit.get(t.get("cid"))):
            c["rejected"] += 1
            continue
        topic = norm(t.get("topic") or t.get("attribute") or "")
        if kind == "i-abstain":
            key = resolve(t.get("key"), t.get("doc_id"), t.get("section_index")) if resolve else None
            if key is None:
                c["rejected"] += 1
                c["key_unresolved"] += 1
                continue
            t = {**t, "key_written": t.get("key"), "key": key}
        k = "fact" if kind == "trap" and t.get("gold") == "PASS" else kind
        out.append({"inv_id": inv_id("g" + kind[0], kind, topic, t.get("product"), t.get("scope"), t.get("key")), "kind": k,
                    "gate_kind": kind, "topic_key": topic, "doc_id": t.get("doc_id"), "section_index": t.get("section_index"),
                    "item": t.get("item") or t.get("product") or t.get("scope"), "attribute": t.get("attribute"),
                    "value": t.get("value"), "condition": None, "evidence": t.get("evidence"), "source": "gate",
                    "in_lookup": False, "lookup_record_ids": [], "row_eligible": False, "applicability": t.get("applicability"),
                    "products": t.get("products"), "product": t.get("product"), "scope": t.get("scope"),
                    "gold": t.get("gold"), "partial": bool(t.get("partial")), "generic": t.get("scope") == "generic",
                    "key": t.get("key"), "key_written": t.get("key_written"), "pdf_check": None, "type": kind, "home": [t.get("doc_id"), t.get("section_index")]})
        c["accepted"] += 1
    return out, c


def cmd_gate_add(kind: str, path: str, audit_path: str) -> None:
    lock_check()
    if kind not in GATE_KINDS:
        raise Refused("refused: kind")
    rows, c = gate_add(kind, lload(WORK / path), jload(WORK / audit_path, {}),
                       key_resolver(lload(WORK / "inv" / "lookup.jsonl")) if kind == "i-abstain" else None)
    old = [r for r in lload(WORK / "inv" / "gate.jsonl") if r["gate_kind"] != kind or r.get("_src") != path]
    lsave(WORK / "inv" / "gate.jsonl", old + [{**r, "_src": path} for r in rows])
    say(kind=kind.replace("-", ""), accepted=c["accepted"], rejected=c["rejected"], unresolved=c["key_unresolved"])


def cmd_used_topics() -> None:
    """Item 3e (decision 16): the USED topic keys (keys only, no question text) for the ABSTAIN proposers."""
    lock_check()
    global WORK
    keep = WORK
    if PILOT:  # ruling 4: the pilot's own inventory (its slice after the pilot inv-merge), never the full work dir
        if not (WORK / "inv" / "prose.jsonl").exists():
            raise Refused("refused: inv_merge_missing")
        inv = inventory() if (WORK / "inventory.jsonl").exists() else inventory_rows()
        asg = assignable(jload(WORK / "marks.json", {}), inv)
        keys = sorted({i["topic_key"] for i in inv if i.get("topic_key") and asg.get(i["inv_id"]) == "USED"})
        jsave(WORK / "used_topics.json", keys)
        say(keys=len(keys))
        return
    if not (WORK / "inventory.jsonl").exists() and (BASE / "pilot" / "inventory.jsonl").exists():
        WORK = BASE / "pilot"  # before the full inventory exists, the proposers get the pilot marking's USED keys
    try:
        inv = inventory()
        asg = assignable(jload(WORK / "marks.json", {}), inv)
    finally:
        WORK = keep
    keys = sorted({i["topic_key"] for i in inv if i.get("topic_key") and asg.get(i["inv_id"]) == "USED"})
    jsave(WORK / "used_topics.json", keys)
    say(keys=len(keys))


def cmd_iabstain_src() -> None:
    """Item 3e I-ABSTAIN proposal input: the lookup keys with their document and section (no values)."""
    lock_check()
    rows = [{"key": f["item"], "doc_id": f["doc_id"], "section_index": f["section_index"]}
            for f in lload(WORK / "inv" / "lookup.jsonl") if f["kind"] == "fact"]
    uniq = sorted({json.dumps(r, sort_keys=True, ensure_ascii=False) for r in rows})
    jsave(WORK / "iabstain_src.json", [json.loads(x) for x in uniq])
    say(keys=len(uniq))


def proposal_volume(target: int, y) -> int | None:
    """Item 3e: ⌈target / (y × 0.85)⌉ per scope, capped at 10 × target; None (scope exhausted) when y = 0. Exact arithmetic
    (y a Fraction or a float read as a short decimal), so an exact integer quotient never rounds up."""
    y = Fraction(y).limit_denominator(10 ** 9) if not isinstance(y, Fraction) else y
    if y <= 0:
        return None
    return min(math.ceil(target / (y * Fraction(str(SPEC["survival"])))), SPEC["proposal_cap_x"] * target)


# Item 3e scopes per proposal class (ABSTAIN: generic, each PJI product, canopen, mit; I-ABSTAIN: the two CAN manuals).
PROPOSAL_SCOPES = {"abstain": ("generic", "pji57", "pji78", "pji106", "canopen", "mit"), "i-abstain": ("canopen", "mit")}


def proposal_targets(spec: dict = SPEC) -> dict[str, dict[str, int]]:
    """Ruling 2 (decision 16, 2026-10-29): target_s = the scope's share of its class quota in item 7d, rounded up. ABSTAIN's
    quota is split generic = quota x abstain_generic_max_share (20 of 40) and the rest equally over the other scopes (the
    product scopes pji57, pji78, pji106, canopen, mit: 4 each); I-ABSTAIN's quota equally over its scopes (15 and 15)."""
    quota = {c: q for c, q in spec["priority"]}
    out = {}
    sc = PROPOSAL_SCOPES["abstain"]
    gen = math.ceil(quota["abstain"] * spec["abstain_generic_max_share"])
    rest = [x for x in sc if x != "generic"]
    out["abstain"] = {"generic": gen, **{x: math.ceil((quota["abstain"] - gen) / len(rest)) for x in rest}}
    sc = PROPOSAL_SCOPES["i-abstain"]
    out["i-abstain"] = {x: math.ceil(quota["i-abstain"] / len(sc)) for x in sc}
    return out


def proposal_yields(inv: list[dict], asg: dict[str, str], proposed: dict[tuple, int]) -> dict[tuple, tuple[int, int]]:
    """Item 3e: {(class, scope): (assignable, proposed)} from the pilot inventory, its marks and the pilot's proposal files.
    A row counts for a scope only when `gate-add` took it from that scope's proposal file (`_src` = gate/abstain.<scope>.jsonl;
    I-ABSTAIN: gate/iabstain.jsonl and the row's document is the scope), whatever scope label the row carries, so a systematic
    ABSTAIN row or a mislabelled proposal never raises another scope's yield. More assignable than proposed is refused."""
    out = {}
    for (cls, scope), n in proposed.items():
        src = f"gate/abstain.{scope}.jsonl" if cls == "abstain" else "gate/iabstain.jsonl"
        k = sum(1 for i in inv if i.get("gate_kind") == cls and i.get("_src") == src
                and (cls == "abstain" or i.get("doc_id") == scope) and asg.get(i["inv_id"]) == "assignable")
        if k > n:
            raise Refused(f"refused: assignable_exceeds_proposed, scope: {scope}")
        out[(cls, scope)] = (k, n)
    return out


def volume_plan(yields: dict[tuple, tuple[int, int]], targets: dict | None = None) -> dict:
    """Item 3e / ruling 2: per (class, scope) the full-round proposal count ⌈target_s / (y_s × 0.85)⌉ capped at 10 × target_s,
    y_s = assignable / proposed; volume None with `exhausted` True marks an exhausted scope (y_s = 0, proposed > 0); volume None
    with proposed 0 means nothing was proposed for the scope (no yield)."""
    targets = targets or proposal_targets()
    out: dict = {}
    for (cls, scope), (k, n) in sorted(yields.items()):
        t = targets[cls][scope]
        out.setdefault(cls, {})[scope] = {"target": t, "assignable": k, "proposed": n, "exhausted": bool(n) and k == 0,
                                          "volume": proposal_volume(t, Fraction(k, n)) if n else None}
    return out


def cmd_proposal_volume() -> None:
    """Pilot only: reads the pilot's proposal files (gate/abstain.<scope>.jsonl, gate/iabstain.jsonl when present), its hashed
    inventory and marks, and prints the full-round proposal count per scope (`exhausted` = yield 0 of a non-empty proposal; `proposed: 0` = nothing proposed)."""
    lock_check()
    if not PILOT:
        raise Refused("refused: not_pilot")
    proposed = {}
    for sc in PROPOSAL_SCOPES["abstain"]:
        p = WORK / "gate" / f"abstain.{sc}.jsonl"
        if not p.exists():
            raise Refused(f"refused: pilot_proposals_missing, scope: {sc}")
        proposed[("abstain", sc)] = len(lload(p))
    p = WORK / "gate" / "iabstain.jsonl"
    if p.exists():
        ia = lload(p)
        for sc in PROPOSAL_SCOPES["i-abstain"]:
            proposed[("i-abstain", sc)] = sum(1 for r in ia if r.get("doc_id") == sc)
    inv = inventory()
    asg = assignable(jload(WORK / "marks.json", {}), inv)
    gate_ids = {i["inv_id"] for i in inv if i.get("gate_kind") in PROPOSAL_SCOPES}
    unmarked = sum(asg.get(i) == "unmarked" for i in gate_ids)
    if unmarked:
        raise Refused(f"refused: unmarked_items, n: {unmarked}")
    plan = volume_plan(proposal_yields(inv, asg, proposed))
    jsave(WORK / "proposal_volume.json", plan)
    for cls, d in plan.items():
        for sc, r in d.items():
            head = dict(kind=cls.replace("-", ""), scope=sc, target=r["target"], assignable=r["assignable"], proposed=r["proposed"])
            if not r["proposed"]:
                say(**head)  # nothing proposed: no yield, neither a count nor `exhausted`
            elif r["exhausted"]:
                say(**head, exhausted=1)
            else:
                say(**head, count=r["volume"])


# ------------------------------------------------------------------ item 3f: inventory freeze
def inventory_rows() -> list[dict]:
    """Lookup, prose and Gate inventory records. In the pilot (6d) the slice keeps the lookup and prose facts whose home
    section lies in an extracted batch, plus the pilot's Gate records."""
    rows = lload(WORK / "inv" / "lookup.jsonl") + lload(WORK / "inv" / "prose.jsonl") + lload(WORK / "inv" / "gate.jsonl")
    if PILOT:
        done = set(pilot_batches())
        secs = {tuple(s) for b in jload(WORK / "sections.json", []) if b["batch"] in done for s in b["sections"]}
        rows = [r for r in rows if r["source"] == "gate" or tuple(r.get("home") or ()) in secs]
    return sorted(rows, key=lambda r: r["inv_id"])


def doc_class_counts(rows: list[dict]) -> dict[str, int]:
    """Item 3f / FF19: document x class totals only (until Generation-1 freeze part 1)."""
    c = Counter(f"{r.get('doc_id') or r.get('scope') or 'na'}|{r['kind']}" for r in rows)
    return dict(sorted(c.items()))


def cmd_inv_hash() -> None:
    lock_check(allow_new=() if PILOT else ("inventory.jsonl",))
    if (WORK / "inventory.jsonl").exists():
        raise Refused("refused: inventory_exists")
    rows = inventory_rows()
    ids = [r["inv_id"] for r in rows]
    if len(ids) != len(set(ids)):
        raise Refused("refused: duplicate_inv_ids")
    lsave(WORK / "inventory.jsonl", rows)
    sha = sha_bytes((WORK / "inventory.jsonl").read_bytes())
    (WORK / "inventory.sha256").write_text(sha + "\n", "utf-8")
    if not PILOT:
        lock_record("inventory.jsonl")
    say(inventory=len(rows), sha256=sha)
    for k, v in doc_class_counts(rows).items():
        d, cl = k.split("|")
        say(doc=d, kind=cl.replace("-", ""), count=v)


def inventory() -> list[dict]:
    p = WORK / "inventory.jsonl"
    if not p.exists():
        raise Refused("refused: inventory_absent")
    sha = (WORK / "inventory.sha256").read_text("utf-8").strip() if (WORK / "inventory.sha256").exists() else None
    if sha != sha_bytes(p.read_bytes()):
        raise Refused("refused: inventory_sha256_mismatch")
    return lload(p)


def gold(f: dict) -> bool:
    """A lookup fact may be assigned only when the PDF verifier agreed (item 3d); other sources need no PDF check."""
    return f["source"] != "lookup" or f["kind"] != "fact" or (f.get("pdf_check") or {}).get("verdict") == "gold"


# ------------------------------------------------------------------ item 4: references and reserved candidates
def ref_sets() -> dict[str, list[dict]]:
    """Item 4: v2 dev (holdout_v1 and benchmark_v1_dev inside), dev_en, dev_v5, holdout_v2, v3, v4, v6 = 1,347 rows."""
    import bv2
    paths = {"dev": benchmark.BENCH_V2, "dev_en": benchmark.BENCH_EN, "dev_v5": bv2.DEV_V5, "holdout_v2": benchmark.HOLDOUT_V2,
             "holdout_v3": benchmark.HOLDOUT_V3, "holdout_v4": benchmark.HOLDOUT_V4, "holdout_v6": bv2.HOLDOUT_V6}
    miss = [k for k, p in paths.items() if not p.exists()]
    if miss:
        raise Refused(f"refused: reference_files_missing, n: {len(miss)}")
    if bv2._blob(bv2.DEV_V5) != bv2._head_blob("eval/holdout_v5.jsonl"):
        raise Refused("refused: reference_file_differs")
    return {k: benchmark.load_jsonl(p) for k, p in paths.items()}


def _hf8() -> str:
    try:
        return gen1_sets.hf8_check()
    except SystemExit:
        raise Refused("refused: hf8_sha256_mismatch") from None


REF_N = 1347
HELD_N = 19
HF8_N = 12


def held_part_a() -> list[dict]:
    """Item 13: the 19 held Benchmark-8 part A rows (live bv8 gate rows), copied by the tool; bv8/ stays read-only."""
    import bv2
    bv2.configure("bv8")
    rows = [dict(q) for q, b in bv2._live8() if b["set"] == "gate"]
    return rows


def build_refs(sets: dict, hf8: list[dict], held: list[dict], strict: bool = True) -> tuple[list[dict], list[dict]]:
    bundle = [{"set": s, **q} for s, qs in sets.items() for q in qs]
    if strict and (len(bundle) != REF_N or len(hf8) != HF8_N or len(held) != HELD_N):
        raise Refused(f"refused: reference_counts, bundle: {len(bundle)}, hf8: {len(hf8)}, held: {len(held)}")
    reserved = [{"set": "hf8", **q} for q in hf8] + [{"set": "held", **q} for q in held]
    ids = [q["id"] for q in bundle + reserved]
    if len(ids) != len(set(ids)):
        raise Refused("refused: duplicate_reference_ids")
    return bundle, reserved


def cmd_refs() -> None:
    lock_check()
    _hf8()
    hf8 = benchmark.load_jsonl(gen1_sets.HOLDOUT_V7_FACT)
    bundle, reserved = build_refs(ref_sets(), hf8, held_part_a())
    lsave(WORK / "refs" / "bundle.jsonl", bundle)
    lsave(WORK / "refs" / "reserved.jsonl", reserved)
    jsave(WORK / "refs" / "refs.json", {"bundle_sha256": sha_bytes((WORK / "refs" / "bundle.jsonl").read_bytes()),
                                         "reserved_sha256": sha_bytes((WORK / "refs" / "reserved.jsonl").read_bytes()),
                                         "hf8_sha256": gen1_sets.HF8_SHA256})
    say(bundle=len(bundle), hf8=sum(r["set"] == "hf8" for r in reserved), held=sum(r["set"] == "held" for r in reserved))


def bundle_ids() -> tuple[set, set]:
    return ({q["id"] for q in lload(WORK / "refs" / "bundle.jsonl")}, {q["id"] for q in lload(WORK / "refs" / "reserved.jsonl")})


# ------------------------------------------------------------------ item 6c: canaries
CANARIES = "canaries.json"


def _split_id(x: str) -> tuple[str, str]:
    """(prefix, tail): the tail is the last `-` segment, or the part after the leading letters when there is no dash."""
    if "-" in x:
        pre, tail = x.rsplit("-", 1)
        return pre + "-", tail
    m = re.fullmatch(r"([A-Za-z]*)(.*)", x)
    return m[1], m[2]


def _canary_id(rng: random.Random, like: list[str], known: set) -> str:
    """Item 6c: a canary id shaped like a real id of the batch: same prefix, same tail length, and the tail's alphabet
    follows the real ids of that prefix (a decimal tail stays decimal; it is hex only where the real tails use a-f).
    Never equal to a known id. A decimal tail is drawn just above the batch's largest number (a residual tell: slot
    numbers are contiguous)."""
    for _ in range(1000):
        tpl = rng.choice(sorted(like)) if like else "c00000000"
        pre, tail = _split_id(tpl)
        peers = [t for q, t in map(_split_id, like) if q == pre and len(t) == len(tail)] or [tail]
        if any(re.search("[a-f]", t) for t in peers) and all(re.fullmatch(r"[0-9a-f]+", t) for t in peers):
            cid = pre + "".join(rng.choice("0123456789abcdef") for _ in tail)  # hex tails (inventory ids)
        elif all(t.isdigit() for t in peers):  # decimal tails (slot, hf8-NNN, hg8-GNN-NN ids)
            top, w = max(int(t) for t in peers), len(tail)
            n = top + rng.randrange(1, 40)
            cid = pre + f"{n if n < 10 ** w else rng.randrange(10 ** w):0{w}d}"
        else:  # any other tail: keep the class of every character
            cid = pre + "".join(rng.choice("0123456789") if c.isdigit() else rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ")
                                if c.isupper() else rng.choice("abcdefghjkmnpqrstuvwxyz") for c in tail)
        if cid not in known and cid not in like:
            return cid
    raise Refused("refused: canary_id_exhausted")


def canary_register(batch: str, cands: list[dict], valid_refs: set, seed: int = SPEC["seed"], like: list[str] | None = None,
                    known_ids: set | None = None) -> dict:
    """A canary agent's file for one comparison batch: [{"type": "pos", "text"/row fields..., "ref": <id>}, {"type": "neg",
    ...}]. At least one of each; a positive names a valid reference id. The tool assigns each an id indistinguishable from
    the batch's items and keeps the list (only the tool holds canary ids)."""
    pos = [c for c in cands if c.get("type") == "pos"]
    neg = [c for c in cands if c.get("type") == "neg"]
    if not pos or not neg or any(c.get("ref") not in valid_refs for c in pos):
        raise Refused("refused: canaries_invalid")
    st = jload(WORK / CANARIES, {})
    rng = random.Random(f"{seed}:{batch}:{len(st.get(batch, {}).get('runs', []))}")
    known = set(known_ids or ()) | canary_ids()
    reg = {}
    for c in cands:
        cid = _canary_id(rng, like or [], known)
        known.add(cid)
        reg[cid] = {"type": c["type"], "ref": c.get("ref"),
                    "body": {k: v for k, v in c.items() if k not in ("type", "ref", "id", "mid")}}
    b = st.setdefault(batch, {"runs": [], "voids": 0, "stopped": False})
    b["runs"].append(reg)
    jsave(WORK / CANARIES, st)
    return reg


def canary_ids() -> set:
    return {cid for b in jload(WORK / CANARIES, {}).values() for run in b["runs"] for cid in run}


def canary_current(batch: str) -> dict:
    b = jload(WORK / CANARIES, {}).get(batch)
    if not b or not b["runs"]:
        raise Refused(f"refused: no_canaries, batch: {batch.replace(':', '_')}")
    if b.get("stopped"):
        raise Refused(f"refused: batch_stopped, batch: {batch.replace(':', '_')}")
    return b["runs"][-1]


def canary_judge(reg: dict, dec: dict, used_word: str = "USED", listed_only: bool = False) -> list[str]:
    """Item 6c: a positive canary must be marked USED (or dropped) with its reference's id; a negative must be UNUSED / kept /
    different. `listed_only`: the decision file lists drops only (recheck, topic, neardup), so an absent canary counts as
    kept. Returns the misjudged canary ids."""
    bad = []
    for cid, c in reg.items():
        d = dec.get(cid)
        if d is None and listed_only:
            d = {"action": "keep"}
        if d is None:
            bad.append(cid)
            continue
        refs = d.get("matched_refs") or ([d["matched_ref"]] if d.get("matched_ref") else [])
        hit = d.get("mark") == used_word or d.get("action") in ("drop", "same")
        if c["type"] == "pos" and not (hit and c["ref"] in refs):
            bad.append(cid)
        if c["type"] == "neg" and hit:
            bad.append(cid)
    return bad


def canary_void(batch: str, src: Path, bad=()) -> str:
    """Void a batch: decisions archived (not applied); the second failure of a batch stops it. `bad`: the canaries the decision
    file misjudged (`canary_judge`); they are kept on the batch entry (outside `runs`) for the item 5d spot-check
    (`voided_canaries`, claude_2 ruling 2, 2026-10-29)."""
    st = jload(WORK / CANARIES, {})
    b = st[batch]
    b["voids"] += 1
    b["misjudged"] = sorted(set(b.get("misjudged", [])) | set(bad))
    stopped = b["voids"] >= 2
    b["stopped"] = stopped
    jsave(WORK / CANARIES, st)
    dst = WORK / "void" / f"{src.stem}.void{b['voids']}{src.suffix}"
    dst.parent.mkdir(parents=True, exist_ok=True)
    os.replace(src, dst)
    return "stopped" if stopped else "voided"


def voided_canaries() -> dict[str, list[str]]:
    """Per batch key, the canaries whose misjudgement voided a decision file (recorded by `canary_void`)."""
    return {k: sorted(b["misjudged"]) for k, b in sorted(jload(WORK / CANARIES, {}).items()) if b.get("misjudged")}


def strip_canaries(dec: dict, reg: dict) -> dict:
    return {k: v for k, v in dec.items() if k not in reg}


# ------------------------------------------------------------------ item 5: marking
def _ref_secs(q: dict) -> set:
    return {(r["doc_id"], r["section_index"]) for r in q.get("relevant") or []}


def _ref_docs(q: dict) -> set:
    return {r["doc_id"] for r in q.get("relevant") or []} | {benchmark.PRODUCT_DOCS.get(p) for p in
                                                              (q.get("entities") or {}).get("products") or []} - {None}


def _idents(q: dict) -> set:
    return {norm(x) for x in (q.get("entities") or {}).get("identifiers") or []}


def candidate_refs(items: list[dict], bundle: list[dict], reserved: list[dict], widened: set = frozenset()) -> list[str]:
    """Item 5b: references whose sections touch the batch's sections ±1; references sharing a normalised identifier; for
    MIT, PJI and every Gate item all references on that document or class; a widened document's references all."""
    secs = {(i["home"][0], i["home"][1] + d) for i in items if i.get("home") and i["home"][1] is not None for d in (-1, 0, 1)}
    keys = [i for i in items if i.get("key")]
    docs_all = {i["home"][0] for i in items if i.get("home") and (i["home"][0] in ("mit",) or str(i["home"][0]).startswith("pji"))}
    docs_all |= set(widened)
    gate = any(i["kind"] in ("clarify", "abstain", "i-abstain") or i.get("gate_kind") for i in items)
    out = []
    for q in bundle + reserved:
        hit = bool(_ref_secs(q) & secs) or bool(_ref_docs(q) & docs_all)
        if not hit and keys:
            ids = _idents(q)
            hit = any(any(lookup.written_forms(i["key"][1], i["key"][2]).search(x) for x in ids) for i in keys)
        if not hit and gate and q.get("expected_gate") in ("CLARIFY", "ABSTAIN"):
            hit = True
        if hit:
            out.append(q["id"])
    return sorted(set(out))


def mark_batches(items: list[dict], n: int = SPEC["mark_batch_items"]) -> list[dict]:
    """About 40 items per batch, grouped by home section (lookup, prose) or by class (Gate items)."""
    def k(i):
        return (0 if not i.get("gate_kind") else 1, str(i.get("doc_id") or ""), i.get("section_index") or -1, i["inv_id"])
    items = sorted(items, key=k)
    return [{"batch": f"M{j // n + 1:03d}", "items": [i["inv_id"] for i in items[j:j + n]]} for j in range(0, len(items), n)]


def cmd_mark_batches() -> None:
    lock_check()
    inv = inventory()
    bundle, reserved = lload(WORK / "refs" / "bundle.jsonl"), lload(WORK / "refs" / "reserved.jsonl")
    widened = set(jload(WORK / "marks_state.json", {}).get("widened", []))
    by = {i["inv_id"]: i for i in inv}
    bs = mark_batches([i for i in inv if gold(i)])
    for b in bs:
        b["refs"] = candidate_refs([by[x] for x in b["items"]], bundle, reserved, widened)
    jsave(WORK / "mark" / "batches.json", bs)
    say(batches=len(bs), items=sum(len(b["items"]) for b in bs))


def mark_apply(batch: dict, marker: str, dec: dict, prior: dict, bundle: set, reserved: set, reg: dict,
               self_ids: dict | None = None) -> tuple[dict, str]:
    """Item 5c: marker A marks every item, B re-marks every A-UNUSED, C (5d) every assignable. Every USED needs a valid
    matched_ref (bundle or reserved id; never the item's own reserved id). USED wins over RESERVED. Canaries are judged
    first: a misjudged canary voids the whole file. Returns ({inv_id: mark}, 'ok' | 'void')."""
    if canary_judge(reg, dec):
        return {}, "void"
    dec = strip_canaries(dec, reg)
    want = batch["items"] if marker == "A" else [i for i in batch["items"] if prior.get(i, {}).get(
        "A" if marker == "B" else "assignable") in ("UNUSED", "RESERVED", True)]  # B also re-marks A-RESERVED (released later)
    miss = [i for i in want if i not in dec]
    extra = [i for i in dec if i not in want]
    if miss or extra:
        raise Refused(f"refused: decisions_incomplete, missing: {len(miss)}, extra: {len(extra)}")
    out, bad = {}, []
    for i in want:
        d = dec[i]
        refs = d.get("matched_refs") or ([d["matched_ref"]] if d.get("matched_ref") else [])
        if d.get("mark") == "USED":
            own = (self_ids or {}).get(i)
            if not refs or any(r not in bundle and r not in reserved for r in refs) or own in refs:
                bad.append(i)
                continue
            plain = [r for r in refs if r in bundle]
            out[i] = {"mark": "USED", "matched_ref": plain[0]} if plain else {"mark": "RESERVED", "matched_ref": refs[0]}
        elif d.get("mark") == "UNUSED":
            out[i] = {"mark": "UNUSED", "matched_ref": None}
        else:
            bad.append(i)
    if bad:
        raise Refused(f"refused: used_needs_matched_reference, n: {len(bad)}")
    return out, "ok"


def assignable(marks: dict, inv: list[dict]) -> dict[str, str]:
    """Items assignable only if A and B (and C when required) say UNUSED and none says RESERVED; a key-level I-COND item
    is USED if any of its value facts is USED (FF9). Returns {inv_id: USED | RESERVED:<id> | assignable | unmarked}."""
    st = jload(WORK / "marks_state.json", {}) if WORK.exists() else {}
    need_c = st.get("third_marker", False)
    out = {}
    for i in inv:
        m = marks.get(i["inv_id"], {})
        ms = [m.get(k) for k in ("A", "B") + (("C",) if need_c else ())]
        used = [x for x in ms if x and x["mark"] == "USED"]
        res = [x for x in ms if x and x["mark"] == "RESERVED"]
        if used:
            out[i["inv_id"]] = "USED"
        elif res:
            out[i["inv_id"]] = f"RESERVED:{res[0]['matched_ref']}"
        elif m.get("A") and m["A"]["mark"] == "UNUSED" and m.get("B") and m["B"]["mark"] == "UNUSED" and \
                (not need_c or (m.get("C") and m["C"]["mark"] == "UNUSED")):
            out[i["inv_id"]] = "assignable"
        else:
            out[i["inv_id"]] = "unmarked"
    for i in inv:
        if i["kind"] == "i-cond" and out.get(i["inv_id"]) == "assignable":
            if any(out.get(v["inv_id"]) == "USED" for v in i["value"]):
                out[i["inv_id"]] = "USED"
    return out


def c_input(marks: dict, i: str) -> bool:
    """Item 5d: the third marker re-marks every item A and B both marked UNUSED."""
    m = marks.get(i, {})
    return all((m.get(k) or {}).get("mark") == "UNUSED" for k in ("A", "B"))


def cmd_mark(batch: str, marker: str) -> int:
    lock_check()
    if marker not in ("A", "B", "C"):
        raise Refused("refused: marker")
    b = next(x for x in jload(WORK / "mark" / "batches.json") if x["batch"] == batch)
    src = WORK / "mark" / "out" / f"{batch}.{marker}.json"
    dec = jload(src)
    if dec is None:
        raise Refused("refused: no_decisions")
    marks = jload(WORK / "marks.json", {})
    prior = {i: {"A": (marks.get(i, {}).get("A") or {}).get("mark")} for i in b["items"]}
    if marker == "C":
        prior = {i: {"assignable": c_input(marks, i)} for i in b["items"]}
    bundle, reserved = bundle_ids()
    reg = canary_current(f"mark:{batch}:{marker}")
    out, verdict = mark_apply(b, marker, dec, prior, bundle, reserved, reg)
    if verdict == "void":
        s = canary_void(f"mark:{batch}:{marker}", src, canary_judge(reg, dec))
        say(batch=batch, marker=marker, status=s)
        return 1
    for i, m in out.items():
        marks.setdefault(i, {})[marker] = m
    jsave(WORK / "marks.json", marks)
    os.replace(src, src.with_name(src.stem + ".applied.json"))
    c = Counter(m["mark"] for m in out.values())
    say(batch=batch, marker=marker, used=c["USED"], unused=c["UNUSED"], reserved=c["RESERVED"])
    return 0


def seeded(xs: list, n: int, salt: str) -> list:
    xs = sorted(xs)
    return sorted(random.Random(f"{SPEC['seed']}:{salt}").sample(xs, min(n, len(xs))))


def cmd_recall_sample() -> None:
    lock_check()
    marks = jload(WORK / "marks.json", {})
    un = [i for i, m in marks.items() if (m.get("A") or {}).get("mark") == "UNUSED"]
    s = seeded(un, SPEC["filter_recall_n"], "recall")
    jsave(WORK / "audit" / "recall_in.json", s)
    say(sample=len(s))


def cmd_recall_apply(path: str) -> None:
    """Item 5b: a miss whose matched_ref is outside the batch's candidate subset widens that document (re-marked once)."""
    lock_check()
    found = jload(WORK / path, {})
    bs = jload(WORK / "mark" / "batches.json")
    inbatch = {i: b for b in bs for i in b["items"]}
    by = {i["inv_id"]: i for i in inventory()}
    st = jload(WORK / "marks_state.json", {})
    wid = set(st.get("widened", []))
    misses = outside = 0
    for i, d in found.items():
        if d.get("mark") != "USED":
            continue
        misses += 1
        if d.get("matched_ref") not in inbatch[i]["refs"]:
            outside += 1
            if by[i].get("doc_id"):
                wid.add(by[i]["doc_id"])
    first = not st.get("widen_done")
    st.update({"widened": sorted(wid), "widen_done": True, "recall": {"sample": len(found), "misses": misses, "outside": outside}})
    jsave(WORK / "marks_state.json", st)
    say(sample=len(found), misses=misses, outside=outside, widened=len(wid) if first else 0)


def cmd_audit_sample(only: str = "") -> None:
    """Item 5d. `voided` (claude_2 ruling 2, run 3): the audit input holds every voided canary (`voided_canaries`) and no items, so
    a void is attributed to the canary writer or to the marker. Without it, the seeded 10 canaries plus every voided one."""
    lock_check()
    if only not in ("", "voided"):
        raise Refused("refused: kind")
    voided = sorted({c for ids in voided_canaries().values() for c in ids})
    if only == "voided":
        jsave(WORK / "audit" / "mark_in.json", {"items": [], "canaries": voided})
        say(canaries=len(voided), batches=len(voided_canaries()))
        return
    marks = jload(WORK / "marks.json", {})
    asg = assignable(marks, inventory())
    used = seeded([i for i, v in asg.items() if v == "USED"], SPEC["mark_audit_n"], "audit-used")
    free = seeded([i for i, v in asg.items() if v == "assignable"], SPEC["mark_audit_n"], "audit-free")
    can = sorted(set(seeded(list(canary_ids()), SPEC["canary_audit_n"], "audit-canary")) | set(voided))
    jsave(WORK / "audit" / "mark_in.json", {"items": seeded(used + free, len(used + free), "audit-mix"), "canaries": can})
    say(used=len(used), assignable=len(free), canaries=len(can))


def cmd_audit_apply(path: str) -> None:
    """Item 5d: classes SAME / same-section-different / unrelated / unclear; a false-UNUSED rate above 10 % sends every
    assignable item to a third marker, once."""
    lock_check()
    res = jload(WORK / path, {})
    voided = voided_canaries()
    verdict = res.get("canaries", {})
    if any(c not in verdict for ids in voided.values() for c in ids):
        raise Refused("refused: canaries_invalid")
    if voided:  # claude_2 ruling 2: per batch, a misjudged canary judged WRONG is the canary writer's fault, CORRECT the marker's
        spot = {}
        for key, ids in voided.items():
            w, m = (sum(verdict[c] == v for c in ids) for v in ("WRONG", "CORRECT"))
            spot[key] = {"canaries": len(ids), "wrong": w, "markers": m}
            kind, batch, *mk = key.split(":")
            lead = {"marker": mk[0]} if kind == "mark" else {"kind": kind.replace("-", "")}
            say(batch=batch, **lead, canaries=len(ids), wrong=w, markers=m, stopped=int(m >= 2))
        st = jload(WORK / "marks_state.json", {})
        st["canary_spot"] = spot
        jsave(WORK / "marks_state.json", st)
        if not res.get("items"):
            return
    marks = jload(WORK / "marks.json", {})
    asg = assignable(marks, inventory())
    free = [i for i in res.get("items", {}) if asg.get(i) == "assignable"]
    fu = sum(res["items"][i] == "SAME" for i in free)
    lo, hi = wilson(fu, len(free))
    st = jload(WORK / "marks_state.json", {})
    third = len(free) > 0 and fu / len(free) > SPEC["false_unused_max"] and not st.get("third_marker_done")
    st.update({"audit": {"false_unused": fu, "n": len(free), "wilson": [lo, hi],
                         "canaries_wrong": sum(v == "WRONG" for v in res.get("canaries", {}).values())}})
    if third:
        st["third_marker"], st["third_marker_done"] = True, True
    jsave(WORK / "marks_state.json", st)
    say(false_unused=fu, n=len(free), lower=round(lo, 4), upper=round(hi, 4), third=int(third))


def cmd_s1() -> None:
    """Item 5e: numbers only, document x class granularity (3f)."""
    lock_check()
    inv = inventory()
    asg = assignable(jload(WORK / "marks.json", {}), inv)
    c = Counter(f"{i.get('doc_id') or i.get('scope') or 'na'}|{i['kind']}|{asg.get(i['inv_id'], 'unmarked').split(':')[0]}" for i in inv)
    for k, v in sorted(c.items()):
        d, cl, s = k.split("|")
        say(doc=d, kind=cl.replace("-", ""), status=s.lower(), count=v)
    excl = Counter((i.get("pdf_check") or {}).get("verdict") for i in inv if i["source"] == "lookup" and i["kind"] == "fact")
    say(pdf_gold=excl.get("gold", 0), pdf_excluded=sum(v for k, v in excl.items() if k and k != "gold"),
        pdf_unchecked=excl.get(None, 0))
    ag = jload(WORK / "agreement.json", {})
    say(agreement_matched=ag.get("matched", 0), agreement_union=ag.get("union", 0))
    free = [i for i in inv if asg.get(i["inv_id"]) == "assignable"]
    for cap in (3, 6, 10, 15):
        say(cap=cap, ceiling=cap_ceiling(free, cap))


# ------------------------------------------------------------------ items 7, 8: assignment
def allocate(avail: dict[str, int], s: float = SPEC["survival"]) -> dict[str, int]:
    """Item 7d: slots per class in priority order, each ⌈target / s⌉ capped at what exists; F prose / cond / table-gap fill
    up to ⌈f_total / s⌉ F slots together with the lookup stratum and any doc:pji remainder."""
    out = {}
    for cls, t in SPEC["priority"]:
        out[cls] = min(avail.get(cls, 0), math.ceil(t / s))
    f_slots = math.ceil(SPEC["f_total"] / s)
    rest = max(0, f_slots - out["lookup"])
    for cls in ("pji", "cond", "prose", "table-gap"):
        left = avail.get(cls, 0) - (out.get("pji-pass", 0) if cls == "pji" else 0)  # PJI facts serve PJI PASS control first
        out[cls] = max(0, min(left, rest))
        rest -= out[cls]
    return out


def _cls(i: dict) -> str:
    if i["kind"] in ("i-cond", "i-abstain", "clarify", "abstain"):
        return i["kind"]
    if i.get("gate_kind") == "trap":
        return "trap"
    if i.get("doc_pji"):
        return "pji"
    return {"lookup": "lookup", "cond": "cond", "table-gap": "table-gap", "prose": "prose"}.get(i["type"], i["type"])


def assign(inv: list[dict], status: dict[str, str], seed: int = SPEC["seed"], pilot: bool = False) -> dict:
    """Items 7-8: seeded stratified sampling under the caps, across F, G and I in one assignment. Caps: one slot per lookup
    key (a key is exclusive to one set), at most 3 prose items per (doc, section), at most 15 keys per home section, at most
    15 % of F from one (table, attribute) cell, one per CLARIFY / ABSTAIN topic key. PJI facts go first to trap PASS and PJI
    PASS control (7e), then to F doc:pji. Language alternates zh / en by seeded order; roles cycle; doc_form on every tenth
    identifier slot; the rest of the assignable items form the reserve in seeded order."""
    rng = random.Random(seed)
    by_id = {i["inv_id"]: i for i in inv}
    def ok(i):  # an I-COND key needs every value fact PDF-verified (FF5: never gold from lookup.jsonl alone)
        return gold(i) and (i["kind"] != "i-cond" or all(v["inv_id"] in by_id and gold(by_id[v["inv_id"]]) for v in i["value"]))
    free = [i for i in inv if status.get(i["inv_id"]) == "assignable" and ok(i)]
    pool: dict[str, list] = defaultdict(list)
    for i in sorted(free, key=lambda x: x["inv_id"]):
        pool[_cls(i)].append(i)
    for k in pool:
        rng.shuffle(pool[k])
    # PJI facts: trap PASS first, then PJI PASS control, then F doc:pji (item 7e)
    pji = pool.pop("pji", [])
    pool["pji-pass"] = pji
    avail = {k: len(v) for k, v in pool.items()}
    avail["pji"] = len(pji)
    if pilot:
        want = {k: 0 for k in avail} | {"lookup": min(avail.get("lookup", 0), SPEC["pilot"]["slots"])}
        if want["lookup"] < SPEC["pilot"]["slots"]:
            want["prose"] = min(avail.get("prose", 0), SPEC["pilot"]["slots"] - want["lookup"])
    else:
        want = allocate(avail)
    keys_used, sec_prose, sec_keys, cells, topics = set(), Counter(), defaultdict(set), Counter(), set()
    f_slots = math.ceil(SPEC["f_total"] / SPEC["survival"])
    slots, n = [], 0
    order = [c for c, _ in SPEC["priority"]] + ["pji", "cond", "prose", "table-gap"]
    taken = set()
    for cls in order:
        src = pool["pji-pass"] if cls == "pji" else pool.get(cls, [])
        got = 0
        for i in src:
            if got >= want.get(cls, 0):
                break
            if i["inv_id"] in taken:
                continue
            k = tuple(i["key"]) if i.get("key") else None
            sec = tuple(i["home"]) if i.get("home") else None
            if k and k in keys_used:
                continue
            if k and sec and len(sec_keys[sec]) >= SPEC["caps"]["table_section_keys"] and k not in sec_keys[sec]:
                continue
            if i["source"] == "prose" and sec and sec_prose[sec] >= SPEC["caps"]["prose_section"]:
                continue
            if cls in ("clarify", "abstain") and i.get("topic_key") in topics:
                continue
            cell = (",".join(i.get("tables") or []), str(i.get("attribute")))
            if CLASS_SET[cls] == "F" and i.get("tables") and cells[cell] + 1 > SPEC["caps"]["cell_share"] * f_slots:
                continue
            if cls == "abstain" and i.get("generic") and sum(s["generic"] for s in slots if s["class"] == "abstain") >= \
                    SPEC["abstain_generic_max_share"] * want.get("abstain", 0):
                continue
            taken.add(i["inv_id"])
            if k:
                keys_used.add(k)
                if sec:
                    sec_keys[sec].add(k)
            if i["source"] == "prose" and sec:
                sec_prose[sec] += 1
            if cls in ("clarify", "abstain"):
                topics.add(i.get("topic_key"))
            if CLASS_SET[cls] == "F" and i.get("tables"):
                cells[cell] += 1
            n += 1
            slots.append({"slot": f"{'P' if pilot else 'S'}{n:04d}", "set": CLASS_SET[cls], "class": cls, "type": i.get("type"),
                          "inv_id": i["inv_id"], "generic": bool(i.get("generic")), "cond": i.get("cond"),
                          "gold": i.get("gold") or ("ABSTAIN" if cls in ("abstain", "i-abstain") else
                                                     "CLARIFY" if cls == "clarify" else "PASS")})
            got += 1
    langs = ["zh", "en"]
    roles = ["customer", "integrator", "sales", "technician"]
    start = rng.randrange(2)  # zh : en 1 : 1 by seeded alternation (item 7d)
    for j, s in enumerate(slots):
        s["lang"] = langs[(j + start) % 2]
        s["role"] = roles[j % 4]
    ident = [s for s in slots if s["class"] in ("lookup", "i-cond", "i-abstain", "table-gap")]
    for j, s in enumerate(ident):
        s["doc_form"] = j % 10 == 0
    reserve_src = [i for k in order for i in (pool["pji-pass"] if k == "pji" else pool.get(k, [])) if i["inv_id"] not in taken]
    seen, reserve = set(), []
    for i in reserve_src:
        if i["inv_id"] not in seen:
            seen.add(i["inv_id"])
            reserve.append({"slot": f"{'PR' if pilot else 'R'}{len(reserve) + 1:04d}", "reserve": True, "set": CLASS_SET[_cls(i)],
                            "class": _cls(i), "inv_id": i["inv_id"], "type": i.get("type"), "cond": i.get("cond"),
                            "generic": bool(i.get("generic"))})
    plan = {"seed": seed, "pilot": pilot, "want": want, "available": avail,
            "slots": dict(Counter(s["class"] for s in slots)), "reserve": len(reserve), "f_slots_max": f_slots,
            "caps": SPEC["caps"], "survival": SPEC["survival"], "spec_sha256": sha_obj(SPEC)}
    return {"slots": slots, "reserve": reserve, "plan": plan}


def strata_report(slots: list[dict]) -> dict:
    f = [s for s in slots if s["set"] == "F"]
    ident = [s for s in slots if s["class"] in ("lookup", "i-cond", "i-abstain", "table-gap")]
    return {"F": len(f), "cond_share": (sum(s["class"] == "cond" for s in f) / len(f)) if f else 0,
            "doc_form_share": (sum(bool(s.get("doc_form")) for s in ident) / len(ident)) if ident else 0,
            "zh": sum(s["lang"] == "zh" for s in slots), "en": sum(s["lang"] == "en" for s in slots)}


def cmd_assign(pilot: bool = False) -> None:
    out_plan = WORK / ("pilot_plan.json" if pilot else "plan.json")
    lock_check(allow_new=() if pilot else ("plan.json",))
    if out_plan.exists():
        raise Refused("refused: plan_exists")
    g = gen10()
    inv = inventory()
    res = assign(inv, assignable(jload(WORK / "marks.json", {}), inv), pilot=pilot)
    res["plan"].update({"gen10_sha256": sha_bytes(gen10_path().read_bytes()),
                        "inventory_sha256": sha_bytes((WORK / "inventory.jsonl").read_bytes()),
                        "gen10_formula": getattr(g, "FORMULA", None)})
    name = "pilot_assign.jsonl" if pilot else "assign.jsonl"
    lsave(WORK / name, res["slots"] + res["reserve"])
    jsave(out_plan, res["plan"])
    if not pilot and not PILOT:
        lock_record("plan.json")
    say(slots=len(res["slots"]), reserve=len(res["reserve"]), plan_sha256=sha_bytes(out_plan.read_bytes()),
        assign_sha256=sha_bytes((WORK / name).read_bytes()))
    for k, v in sorted(res["plan"]["slots"].items()):
        say(kind=k.replace("-", ""), slots=v)


def assignments(pilot: bool = False) -> list[dict]:
    """H2 slots and reserve, then the released reserve (item 4: an item RESERVED for a held or hf8 candidate that failed
    items 13 / 14 is appended at the end of the reserve, in inv_id order), then the reserve draws."""
    p = WORK / ("pilot_assign.jsonl" if pilot else "assign.jsonl")
    if not p.exists():
        raise Refused("refused: no_assignment")
    if not pilot and gen1_sets.ASSIGN10_SHA256 is not None and sha_bytes(p.read_bytes()) != gen1_sets.ASSIGN10_SHA256:
        raise Refused("refused: assign_sha256_mismatch")
    rows = lload(p)
    return rows + released_reserve(rows) + lload(WORK / "draws.jsonl")


def released_reserve(rows: list[dict]) -> list[dict]:
    if not (WORK / "inventory.jsonl").exists():
        return []
    inv = inventory()
    asg = assignable(jload(WORK / "marks.json", {}), inv)
    st = status_map()
    have = {r["inv_id"] for r in rows}
    marks = jload(WORK / "marks.json", {})
    ids = jload(WORK / "released.json", {})  # inv_id -> RX id, fixed once given (never renumbered)
    out = []
    for i in sorted(inv, key=lambda x: x["inv_id"]):
        s = asg.get(i["inv_id"], "")
        b_ok = (marks.get(i["inv_id"], {}).get("B") or {}).get("mark") == "UNUSED"  # item 5c: both markers looked
        if s.startswith("RESERVED:") and st.get(s.split(":", 1)[1]) == TERMINAL_DROP and i["inv_id"] not in have and gold(i) \
                and b_ok:
            if i["inv_id"] not in ids:
                ids[i["inv_id"]] = f"RX{len(ids) + 1:04d}"
            out.append({"slot": ids[i["inv_id"]], "reserve": True, "released": True, "set": CLASS_SET[_cls(i)],
                        "class": _cls(i), "inv_id": i["inv_id"], "type": i.get("type"), "cond": i.get("cond"),
                        "generic": bool(i.get("generic"))})
    if ids != jload(WORK / "released.json", {}):
        jsave(WORK / "released.json", ids)
    return sorted(out, key=lambda r: r["slot"])


# ------------------------------------------------------------------ writer slots, unaskable, reserve draws (items 6e, 7d, 9)
def cmd_slots(batch: str, ids: list[str], pilot: bool = False) -> None:
    """Write the slot records of one writer batch (inventory tuple, section text, PDF page, language, role, type, doc_form
    or condition, class definition) to WORK/slots/<batch>.json."""
    lock_check()
    g = gen10()
    by = {s["slot"]: s for s in assignments(pilot)}
    inv = {i["inv_id"]: i for i in inventory()}
    secs = section_text(chunks())
    recs = []
    for sid in ids:
        s = by[sid]
        i = inv[s["inv_id"]]
        sec = secs.get((i.get("doc_id"), i.get("section_index")))
        tup = {k: i.get(k) for k in ("doc_id", "section_index", "item", "attribute", "value", "condition", "applicability",
                                      "products", "product", "scope", "gold", "partial")}
        recs.append({"slot": sid, "set": s["set"], "class": s["class"], "type": s.get("type"), "lang": s.get("lang"),
                     "role": s.get("role"), "doc_form": s.get("doc_form", False), "cond": s.get("cond"), "tuple": tup,
                     "section": {"title": sec["title"], "text": sec["text"]} if sec else None,
                     "pdf_page": (i.get("pdf_check") or {}).get("page"), "definition": g.CLASS_DEF.get(s["class"])})
    jsave(WORK / "slots" / f"{batch}.json", recs)
    jsave(WORK / "slot_batches.json", {**jload(WORK / "slot_batches.json", {}), batch: ids})
    say(batch=batch, slots=len(recs))


def cmd_unaskable(batch: str) -> None:
    lock_check()
    rep = jload(WORK / "unaskable" / f"{batch}.json", {})
    ids = set(jload(WORK / "slot_batches.json", {}).get(batch, []))
    bad = [s for s, r in rep.items() if s not in ids or r not in REASONS or not r.startswith("unaskable")]
    if bad:
        raise Refused(f"refused: unaskable_entries, n: {len(bad)}")
    ledger_add([{"id": s, "status": "unaskable", "step": "writer", "reason_code": r, "agent_file": f"unaskable/{batch}.json"}
                for s, r in rep.items()])
    say(batch=batch, unaskable=len(rep))


def _cell(i: dict) -> tuple:
    return (",".join(i.get("tables") or []), str(i.get("attribute")))


def _f_cell(i: dict, cls: str | None = None) -> bool:
    """An F item that sits in a table: it counts toward the 15 % single (table, attribute) cell share (item 7c)."""
    return CLASS_SET.get(cls or _cls(i)) == "F" and bool(i.get("tables"))


def _topic(i: dict, cls: str | None = None):
    """The CLARIFY / ABSTAIN topic key (item 7c: at most 1 per key); None for every other class."""
    return i.get("topic_key") or None if (cls or _cls(i)) in ("clarify", "abstain") else None


def live_caps(rows: list[dict], st: dict, inv: dict) -> dict:
    """Keys, per-section key sets, per-section prose counts, F (table, attribute) cell counts and CLARIFY / ABSTAIN topic
    keys of the live assigned slots and draws (item 7c caps)."""
    keys, sec_keys, sec_prose, cells, topics = set(), defaultdict(set), Counter(), Counter(), set()
    for r in rows:
        if (r.get("reserve") and not r.get("drawn")) or not is_live(r["slot"], st):
            continue
        i = inv.get(r["inv_id"], {})
        _take(i, {"keys": keys, "sec_keys": sec_keys, "sec_prose": sec_prose, "cells": cells, "topics": topics}, r.get("class"))
    return {"keys": keys, "sec_keys": sec_keys, "sec_prose": sec_prose, "cells": cells, "topics": topics}


def caps_ok(i: dict, caps: dict, cls: str | None = None) -> bool:
    """Item 7c against the live items: lookup key exclusive, section key / prose caps, F cell <= 15 % of the planned F slots,
    one CLARIFY / ABSTAIN item per topic key."""
    k, sec = (tuple(i["key"]) if i.get("key") else None), (tuple(i["home"]) if i.get("home") else None)
    if k and k in caps["keys"]:
        return False
    if k and sec and len(caps["sec_keys"][sec]) >= SPEC["caps"]["table_section_keys"]:
        return False
    if i.get("source") == "prose" and sec and caps["sec_prose"][sec] >= SPEC["caps"]["prose_section"]:
        return False
    if _f_cell(i, cls) and caps["cells"][_cell(i)] + 1 > SPEC["caps"]["cell_share"] * math.ceil(SPEC["f_total"] / SPEC["survival"]):
        return False
    return not (_topic(i, cls) and _topic(i, cls) in caps["topics"])


def _take(i: dict, caps: dict, cls: str | None = None) -> None:
    k, sec = (tuple(i["key"]) if i.get("key") else None), (tuple(i["home"]) if i.get("home") else None)
    if k:
        caps["keys"].add(k)
        if sec:
            caps["sec_keys"][sec].add(k)
    if i.get("source") == "prose" and sec:
        caps["sec_prose"][sec] += 1
    if i and _f_cell(i, cls):
        caps["cells"][_cell(i)] += 1
    if i and _topic(i, cls):
        caps["topics"].add(_topic(i, cls))


def draw_reserve(slot: str, rows: list[dict], st: dict, used: set, inv: dict | None = None) -> dict | None:
    """One replacement per unaskable slot: the first undrawn reserve item of the same class in seeded order that keeps the
    item 7c caps against the live slots (a sibling fact of an assigned key is skipped: key exclusivity across F and I)."""
    cls = next(r["class"] for r in rows if r["slot"] == slot)
    caps = live_caps(rows, st, inv or {})
    for r in rows:
        if r.get("reserve") and not r.get("drawn") and r["class"] == cls and r["slot"] not in used and r["inv_id"] not in used \
                and (inv is None or caps_ok(inv[r["inv_id"]], caps, r["class"])):
            return r
    return None


def cmd_replace(slot: str) -> None:
    lock_check()
    rows = assignments()
    st = status_map()
    if st.get(slot) != "unaskable":
        raise Refused("refused: slot_not_unaskable")
    draws = lload(WORK / "draws.jsonl")
    if any(d.get("replaces") == slot for d in draws):
        raise Refused("refused: already_replaced")
    used = {d["slot"] for d in draws} | {d["inv_id"] for d in draws} | {r["inv_id"] for r in rows if not r.get("reserve")}
    r = draw_reserve(slot, rows, st, used, {i["inv_id"]: i for i in inventory()})
    if r is None:
        say(slot=slot, replaced=0)
        return
    src = [x for x in rows if x["slot"] == slot][-1]  # the latest row: a draws row (it carries lang / role) over its reserve row
    d = {**r, "reserve": False, "drawn": True, "replaces": slot, "lang": src.get("lang"), "role": src.get("role")}
    lsave(WORK / "draws.jsonl", draws + [d])
    ledger_add([{"id": slot, "status": "unaskable", "step": "replace", "replaced_by": r["slot"],
                 "reason_code": next(e["reason_code"] for e in reversed(ledger()) if e["id"] == slot and e["status"] == "unaskable")}])
    say(slot=slot, replaced_by=r["slot"])


def cmd_spare(set_name: str, merged: int, planned: int) -> None:
    """Item 7d: one spare per set, decided from counts only, when the set ends more than 10 % below plan."""
    lock_check()
    st = jload(WORK / "spares.json", {})
    if set_name in st:
        raise Refused("refused: spare_already_used")
    if merged >= planned * (1 - SPEC["spare_short"]):
        say(set=set_name, spare=0)
        return
    need = math.ceil((planned - merged) / SPEC["survival"])
    rows = assignments()
    draws = lload(WORK / "draws.jsonl")
    used = {d["slot"] for d in draws} | {d["inv_id"] for d in draws}
    inv = {i["inv_id"]: i for i in inventory()}
    st_l = status_map()
    caps = live_caps(rows, st_l, inv)
    live = [r for r in rows if not (r.get("reserve") and not r.get("drawn")) and is_live(r["slot"], st_l)]
    n_zh = sum(r.get("lang") == "zh" for r in live)
    n_en = sum(r.get("lang") == "en" for r in live)
    roles = ["customer", "integrator", "sales", "technician"]
    pick = []
    for r in rows:
        if len(pick) >= need:
            break
        if r.get("reserve") and not r.get("drawn") and r["set"] == set_name and r["slot"] not in used and r["inv_id"] not in used \
                and caps_ok(inv[r["inv_id"]], caps, r["class"]):
            _take(inv[r["inv_id"]], caps, r["class"])
            lang = "zh" if n_zh <= n_en else "en"  # keep zh : en 1 : 1 (item 7d)
            n_zh, n_en = n_zh + (lang == "zh"), n_en + (lang == "en")
            pick.append({**r, "reserve": False, "drawn": True, "spare": True, "lang": lang,
                         "role": roles[(len(live) + len(pick)) % 4], "doc_form": False})
    lsave(WORK / "draws.jsonl", draws + pick)
    st[set_name] = {"drawn": len(pick), "at": now()}
    jsave(WORK / "spares.json", st)
    say(set=set_name, spare=len(pick))


# ------------------------------------------------------------------ item 11: script checks
MODE_TOKENS_DEFAULT: dict[str, list[str]] = {}


def mode_tokens() -> dict[str, list[str]]:
    try:
        return gen10().MODE_TOKENS
    except SystemExit:
        return MODE_TOKENS_DEFAULT


def _contains(text: str, token: str) -> bool:
    return re.sub(r"\s+", "", norm(token)) in re.sub(r"\s+", "", norm(text))


def condition_problems(q: dict, fact: dict, cls: str, tokens: dict[str, list[str]]) -> list[str]:
    """Item 11 condition rule. F / PASS rows: cond:family needs a family name of the condition (BV9_FAMILY_NAMES), cond:mode
    one of the gen10 mode / PDO-mapping forms of the setting, cond:context the inventory's condition token verbatim;
    cond:scope needs an in-scope family named or an answer_key that names every in-scope family. class i-cond rows are
    checked inversely: no condition token of the key in the question, and answer_key lists every value with its condition."""
    i, txt = q["id"], q["question"]
    if cls == "i-cond":
        out = []
        for v in fact["value"]:
            for tok in _cond_tokens(v["cond"], v["condition"], tokens):
                if _contains(txt, tok):
                    out.append(f"{i}: icond question states a condition")
                    break
            if not _contains(q["answer_key"], v["value"]) or not any(_contains(q["answer_key"], t)
                                                                      for t in _cond_tokens(v["cond"], v["condition"], tokens)):
                out.append(f"{i}: icond answer_key lacks a value with its condition")
        return sorted(set(out))
    c = fact.get("cond")
    if c in ("family", "mode", "context"):
        toks = _cond_tokens(c, fact["condition"], tokens)
        if not any(_contains(txt, t) for t in toks):
            return [f"{i}: cond {c} token missing"]
    if c == "scope":
        fams = (fact.get("applicability") or {}).get("families") or []
        named = {m.upper() for m in FAMILY_RE.findall(txt)}
        if not (named & set(fams)) and not all(_contains(q["answer_key"], f) for f in fams):
            return [f"{i}: cond scope not stated"]
    return []


def _cond_tokens(cond: str | None, condition: str | None, tokens: dict[str, list[str]]) -> list[str]:
    if not cond or not condition:
        return []
    if cond == "family":
        return [f for f in condition.split(",") if f]
    if cond == "mode":
        return [t for s in condition.split(",") for t in tokens.get(s, [s])]
    if cond == "scope":
        return [f for f in condition.split(",") if f]
    return [condition]


def value_tokens(s: str) -> dict:
    import bv2
    return bv2._prov_forms(str(s))


def fact_binding_problems(q: dict, fact: dict, text: str) -> list[str]:
    """Item 11 fact binding: answer_key states the inventory value (the normalised value is inside the normalised answer
    key, or every value token of it is among the answer key's); every value token of answer_key occurs in the
    relevant_chunk_ids text (bv2.provenance_problems: hex, parameter, number, unit, model name); pages come from chunks."""
    import bv2
    out = []
    v = str(fact.get("value") or "")
    if v and fact["kind"] == "fact":
        a, b = value_tokens(v), value_tokens(q["answer_key"])
        tok_ok = any(a.values()) and all(a[k] <= b[k] for k in a)
        if not (_contains(q["answer_key"], v) or tok_ok):
            out.append(f"{q['id']}: answer_key does not state the inventory value")
    out += [e.split(" (item")[0] for e in bv2.provenance_problems(q, text)]
    return out


GATE_LABELS = {  # Benchmark-8 items 4 and 12, Benchmark-10 item 12
    "clarify": {"category": "ambiguous", "answerability": "ambiguous", "expected_gate": "CLARIFY"},
    "abstain": {"category": "unsupported", "answerability": "unanswerable", "expected_gate": "ABSTAIN"},
    "i-abstain": {"category": "unsupported", "answerability": "unanswerable", "expected_gate": "ABSTAIN"},
    "trap:PASS": {"category": "cross_product_disambiguation", "answerability": "answerable", "expected_gate": "PASS"},
    "trap:ABSTAIN": {"category": "unsupported", "answerability": "unanswerable", "expected_gate": "ABSTAIN"},
}


def label_problems(q: dict, slot: dict) -> list[str]:
    import bv2
    cls, i = slot["class"], q["id"]
    key = f"trap:{slot.get('gold')}" if cls == "trap" else cls
    want = GATE_LABELS.get(key)
    out = []
    if want:
        out += [f"{i}: {k}" for k, v in want.items() if q[k] != v]
        if want["expected_gate"] == "ABSTAIN" and q["relevant"]:
            out.append(f"{i}: abstain relevant not empty")
    elif q["expected_gate"] != "PASS" or q["answerability"] != "answerable" or q["category"] not in bv2.BV8_ANS:
        out.append(f"{i}: pass labels")  # category from the writer brief's list = Benchmark-8 BV8_ANS (run 5 stop, 2026-10-30)
    if cls == "abstain" and slot.get("generic") and bv2._names_alias(q["question"]):
        out.append(f"{i}: generic names a product")
    if cls == "trap":
        named = set(q["entities"]["products"])
        if not q["forbidden_products"] or named & set(q["forbidden_products"]):
            out.append(f"{i}: trap forbidden products")
    return out


NOTE_KEYS = ("lang", "role", "class", "type", "doc_form", "cond", "fact", "topic", "origin", "plausible", "partial", "generic",
             "alt", "family")


def notes_of(q: dict, key: str) -> list[str]:
    return [n[len(key) + 1:] for n in q.get("notes", "").split() if n.startswith(key + ":")]


def tool_notes(q: dict, slot: dict, fact: dict) -> str:
    """The notes the tool writes (item 2): fact:/topic:, type:, cond:, class: for G and I rows; writer tokens kept."""
    keep = [n for n in q.get("notes", "").split() if n.split(":")[0] in ("lang", "role", "doc_form", "alt", "partial", "generic",
                                                                         "plausible", "origin", "family")]
    ref = ("topic:" if slot["class"] in ("clarify", "abstain", "i-abstain") else "fact:") + fact["inv_id"]
    add = [ref]
    if slot["set"] == "F":
        add.append(f"type:{slot['class'] if slot['class'] != 'pji' else 'prose'}")
        if slot["class"] == "pji":
            add.append("doc:pji")
    else:
        add.append(f"class:{slot['class']}")
    if fact.get("cond"):
        add.append(f"cond:{fact['cond']}")
    return " ".join(sorted(set(keep + add), key=lambda x: (x.split(':')[0], x)))


def lang_problem(q: dict) -> list[str]:
    cjk = bool(re.search(r"[㐀-䶿一-鿿豈-﫿]", q["question"]))
    lg = notes_of(q, "lang")
    return [] if lg in (["zh"], ["en"]) and (lg == ["zh"]) == cjk else [f"{q['id']}: lang note does not match the question"]


def row_eligible(q: dict, chs: list[dict]) -> bool:
    """Item 11: Lookup-1 item 17 eligibility (lookup.eligible on this one row, sealed-side, counts only)."""
    return q["id"] in lookup.eligible({"bv10": [q]}, chs)["eligible"]


def check_rows(rows: list[dict], slots: dict, inv: dict, chs: list[dict], tokens: dict) -> tuple[list[str], int]:
    """Item 11 per-row checks for a draft batch; fills relevant_chunk_ids and the tool notes; re-types an ineligible
    type:lookup row to type:table-gap. Returns (problems, retyped)."""
    errs, retyped = [], 0
    bad = [f"{q.get('id')}: notes" for q in rows if not isinstance(q.get("notes"), str)]
    if bad:  # every notes reader splits a string; a list crashed check (run 5 resume, 2026-10-30)
        return bad, 0
    for q in rows:
        if isinstance(q.get("relevant"), list):
            q["relevant_chunk_ids"] = benchmark.resolve_chunk_ids(q, chs)
    errs += benchmark.validate(rows, chs, full_set=False)
    if errs:
        return errs, 0
    for q in rows:
        s = slots.get(q["id"])
        if s is None:
            errs.append(f"{q['id']}: no slot")
            continue
        f = inv[s["inv_id"]]
        q["notes"] = tool_notes(q, s, f)
        errs += lang_problem(q) + label_problems(q, s)
        text = "\n".join(c["text"] for c in chs if c["chunk_id"] in set(q["relevant_chunk_ids"]))
        if q["expected_gate"] == "PASS":
            errs += fact_binding_problems(q, f, text)
            errs += condition_problems(q, f, s["class"], tokens)
        if s["class"] == "i-cond":
            errs += condition_problems(q, f, "i-cond", tokens)
        if "type:lookup" in q["notes"].split() and not row_eligible(q, chs):
            q["notes"] = q["notes"].replace("type:lookup", "type:table-gap")
            retyped += 1
    return errs, retyped


def _drafts(batch: str) -> list[dict]:
    return lload(WORK / "draft" / f"{batch}.jsonl")


def _slot_map(pilot: bool = False) -> dict:
    return {s["slot"]: s for s in assignments(pilot) if not s.get("reserve")} | \
        {r["id"]: {"slot": r["id"], "set": "G", "class": _held_class(r), "inv_id": None, "held": True,
                   "gold": r["expected_gate"]} for r in lload(WORK / "draft" / "held.jsonl")}


def _held_class(r: dict) -> str:
    c = notes_of(r, "class")
    return {"pass": "pji-pass"}.get(c[0], c[0]) if c else "abstain"


def cmd_check(batch: str, pilot: bool = False) -> int:
    lock_check()
    rows = _drafts(batch)
    slots = _slot_map(pilot)
    inv = {i["inv_id"]: i for i in inventory()}
    want = set(jload(WORK / "slot_batches.json", {}).get(batch, []))
    bad = [q["id"] for q in rows if q["id"] not in want]
    errs, retyped = check_rows(rows, slots, inv, chunks(), mode_tokens())
    (WORK / "check").mkdir(parents=True, exist_ok=True)
    (WORK / "check" / f"{batch}.txt").write_text("".join(e + "\n" for e in errs), "utf-8")
    ids = sorted({e.split(":")[0] for e in errs} | set(bad))
    if not errs and not bad:
        lsave(WORK / "draft" / f"{batch}.jsonl", rows)
        ledger_add([{"id": q["id"], "status": "passed", "step": "check", "row_sha256": row_sha(q), "batch": batch}
                    for q in rows])
        ledger_add([{"id": q["id"], "status": "passed", "step": "provenance", "row_sha256": row_sha(q), "batch": batch}
                    for q in rows if q["expected_gate"] == "PASS"])
    say(batch=batch, rows=len(rows), problems=len(ids), ids=ids, retyped=retyped)
    return 1 if ids else 0


def cmd_strip(batch: str) -> None:
    lock_check()
    rows = [q for q in _drafts(batch) if is_live(q["id"], status_map())]
    lsave(WORK / "blind" / f"{batch}.jsonl", [{"id": q["id"], "question": q["question"]} for q in rows])
    say(batch=batch, rows=len(rows))


def cmd_compare(batch: str) -> None:
    """Writer vs blind verifier sections; agreed rows pass the compare step, the rest go to the adjudicator. The verifier's
    plausible:yes|no is written into notes (report-only; FF7)."""
    lock_check()
    rows = _drafts(batch)
    ver = jload(WORK / "verify" / f"{batch}.json", {})
    st, ent, disputes = status_map(), [], []
    for q in rows:
        if not is_live(q["id"], st):
            continue
        v = ver.get(q["id"])
        if v and v.get("plausible") in ("yes", "no"):
            q["notes"] = " ".join([n for n in q["notes"].split() if not n.startswith("plausible:")] + [f"plausible:{v['plausible']}"])
        ws = sorted([r["doc_id"], r["section_index"]] for r in q["relevant"])
        vs = sorted([d, int(i)] for d, i in v["sections"]) if v else None
        if vs == ws:
            ent.append({"id": q["id"], "status": "passed", "step": "compare", "row_sha256": row_sha(q), "batch": batch})
        else:
            disputes.append({"id": q["id"], "writer": ws, "verifier": vs})
    lsave(WORK / "draft" / f"{batch}.jsonl", rows)
    jsave(WORK / "dispute" / f"{batch}.json", disputes)
    ledger_add(ent)
    say(batch=batch, agreed=len(ent), disputes=len(disputes))


def apply_decisions(batch: str, kind: str, dec: dict, rows: list[dict], st: dict, valid_refs: set,
                    within: set, reg: dict | None, agent_file: str) -> tuple[list[dict], list[dict], dict]:
    """Items 6a-6c. Decisions {id: {action: keep|rewrite|drop|unsettled|different, matched_ref, reason_code, row,
    relevant}}. Novelty kinds: a drop must name a matched_ref (bundle id, reserved id or a within-set id, never itself);
    other drops a reason code. A drop is a ledger status; the draft row stays. A rewrite replaces the row (at most 2 per
    row; the third becomes a drop). Comparison kinds are judged on their canaries first (void -> nothing applied).
    Returns (new rows, ledger entries, counts)."""
    if kind in COMPARE_KINDS:
        if reg is None:
            raise Refused(f"refused: no_canaries, kind: {kind.replace('-', '')}")
        if canary_judge(reg, dec, listed_only=True):
            return rows, [], {"void": 1}
        dec = strip_canaries(dec, reg)
    elif any(k in canary_ids() for k in dec):
        raise Refused("refused: canary_id_in_decisions")
    by = {q["id"]: q for q in rows}
    bad = []
    if kind == "family":  # item 10.10: one kept row per family key; the family key is written by the family agent
        keys = Counter(d.get("family") for d in dec.values() if d.get("action") == "keep")
        bad += [i for i, d in dec.items() if d.get("action") == "keep" and (not d.get("family") or keys[d["family"]] > 1
                                                                          or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", d["family"]))]
    for i, d in dec.items():
        a = d.get("action")
        if i not in by or not is_live(i, st):
            bad.append(i)
        elif a == "drop" and kind in NOVELTY_KINDS:
            m = d.get("matched_ref")
            if not m or m == i or (m not in valid_refs and m not in within):
                bad.append(i)
        elif a == "drop" and d.get("reason_code") not in REASONS:
            bad.append(i)
        elif a == "rewrite" and not isinstance(d.get("row"), dict):
            bad.append(i)
        elif a == "unsettled" and kind in NOVELTY_KINDS:
            bad.append(i)  # item 6b: a novelty step's drop names a matched_ref; unsettled is a verify outcome, not a match
        elif a not in ("keep", "rewrite", "drop", "unsettled", "different"):
            bad.append(i)
    if bad:
        raise Refused(f"refused: decisions_break_rules, n: {len(bad)}")
    ent, c = [], Counter()
    rewrites = Counter(e["id"] for e in ledger() if e["status"] == "rewritten")
    for i, d in dec.items():
        a, q = d["action"], by[i]
        if a == "rewrite" and rewrites[i] >= SPEC["rewrites_max"]:
            a, d = "drop", {"reason_code": "rewrite-limit"}
        if a == "drop":
            ent.append({"id": i, "status": TERMINAL_DROP, "step": kind, "agent_file": agent_file, "row_sha256": row_sha(q),
                        "reason_code": d.get("reason_code") or "novelty", "matched_ref": d.get("matched_ref"), "batch": batch})
        elif a == "rewrite":
            new = {**d["row"], "id": i}
            by[i] = new
            ent.append({"id": i, "status": "rewritten", "step": kind, "agent_file": agent_file, "row_sha256": row_sha(new),
                        "batch": batch})
        elif a == "unsettled":  # terminal: dropped with reason verify-unsettled (one disposition per slot, item 6e)
            ent.append({"id": i, "status": TERMINAL_DROP, "step": kind, "agent_file": agent_file, "row_sha256": row_sha(q),
                        "batch": batch, "reason_code": "verify-unsettled"})
        else:
            if a == "keep" and d.get("relevant") is not None:
                q["relevant"] = d["relevant"]
            if kind == "family" and a == "keep":
                q["notes"] = " ".join([n for n in q["notes"].split() if not n.startswith("family:")] + [f"family:{d['family']}"])
            ent.append({"id": i, "status": "passed", "step": kind if kind != "adjudicate" else "compare", "agent_file": agent_file,
                        "row_sha256": row_sha(by[i]), "batch": batch})
        c[a] += 1
    # novelty kinds: a row of the batch the agent did not drop passes the step (the file lists drops / judgements only)
    if kind in NOVELTY_KINDS + ("family", "evidence", "audit"):
        for q in rows:
            if q["id"] not in dec and is_live(q["id"], st):
                ent.append({"id": q["id"], "status": "passed", "step": "recheck" if kind == "hf8-recheck" else kind,
                            "agent_file": agent_file, "row_sha256": row_sha(q), "batch": batch})
                c["kept"] += 1
    return list(by.values()), ent, dict(c)


def cmd_apply(batch: str, kind: str) -> int:
    lock_check()
    if kind not in APPLY_KINDS:
        raise Refused("refused: kind")
    src = WORK / "decisions" / kind / f"{batch}.json"
    dec = jload(src)
    if dec is None:
        raise Refused("refused: no_decisions")
    rows = lload(WORK / "draft" / f"{batch}.jsonl") if batch != "hf8" else lload(WORK / "refs" / "reserved.jsonl")
    if batch == "hf8":
        rows = [r for r in rows if r["set"] == "hf8"]
    bundle, reserved = bundle_ids()
    within = {q["id"] for b in jload(WORK / "slot_batches.json", {}) for q in _drafts(b)} | \
        {q["id"] for q in lload(WORK / "draft" / "held.jsonl")} | {r["id"] for r in lload(WORK / "refs" / "reserved.jsonl")}
    reg = None
    if kind in COMPARE_KINDS:
        reg = canary_current(f"{kind}:{batch}")
    st = status_map()
    new, ent, c = apply_decisions(batch, kind, dec, rows, st, bundle | reserved, within, reg, str(src.relative_to(WORK)))
    if c.get("void"):
        say(batch=batch, kind=kind.replace("-", ""),
            status=canary_void(f"{kind}:{batch}", src, canary_judge(reg, dec, listed_only=True)))
        return 1
    if batch != "hf8":
        lsave(WORK / "draft" / f"{batch}.jsonl", new)
    ledger_add(ent)
    n_in = sum(is_live(q["id"], st) for q in rows)
    steps = lload(WORK / "steps.jsonl")
    dropped = sum(e["status"] == TERMINAL_DROP for e in ent)
    flagged = sum(e["status"] in ("rewritten", "unsettled") for e in ent)
    steps.append({"batch": batch, "step": kind, "in": n_in, "dropped": dropped, "flagged": flagged,
                  "kept": n_in - dropped - flagged, "at": now()})
    lsave(WORK / "steps.jsonl", steps)
    os.replace(src, src.with_name(src.stem + f".applied{len(list(src.parent.glob(src.stem + '.applied*')))+1}.json"))
    say(batch=batch, kind=kind.replace("-", ""), rows=n_in, kept=n_in - dropped - flagged, dropped=dropped, flagged=flagged)
    return 0


def _set_batches(set_slots: set, slots: dict, slot_batches: dict) -> set:
    """The step batches whose recheck drops count toward a set's tripwire: its writer batches, and `held` when the imported
    part A rows are in the set (they are in the denominator, so their drops are in the numerator)."""
    out = {b for b, ids in slot_batches.items() if set(ids) & set_slots}
    if any(slots[i].get("held") for i in set_slots):
        out.add("held")
    return out


def tripwire(steps: list[dict], set_rows: int, set_batches: set) -> bool:
    """Item 10: if the light recheck drops more than 20 % of a set's rows, the run stops (marking failed)."""
    d = sum(s["dropped"] for s in steps if s["step"] == "recheck" and s["batch"] in set_batches)
    return set_rows > 0 and d / set_rows > SPEC["tripwire"]


def tripwire_check(steps: list[dict], set_rows: int, set_batches: set, set_name: str) -> None:
    """The stop of item 10 carries its counts: `refused: tripwire, set: G, dropped: N, rows: M`."""
    if tripwire(steps, set_rows, set_batches):
        d = sum(s["dropped"] for s in steps if s["step"] == "recheck" and s["batch"] in set_batches)
        raise Refused(f"refused: tripwire, set: {set_name}, dropped: {d}, rows: {set_rows}")


# ------------------------------------------------------------------ item 10.9: Jaccard, item 13: held part A import
def cmd_jaccard() -> None:
    import bv2
    lock_check()
    st = status_map()
    rows = [q for b in jload(WORK / "slot_batches.json", {}) for q in _drafts(b) if is_live(q["id"], st)]
    rows += [q for q in lload(WORK / "draft" / "held.jsonl") if is_live(q["id"], st)]
    pool = jload(BENCH_POOL_LOCAL(), {}).get("eligible") or \
        [r["id"] for r in lload(WORK / "refs" / "reserved.jsonl") if r["set"] == "hf8" and is_live(r["id"], st)]  # before `pool`
    refs = lload(WORK / "refs" / "bundle.jsonl") + [r for r in lload(WORK / "refs" / "reserved.jsonl")
                                                    if r["set"] == "held" or r["id"] in pool]
    pairs = bv2.jaccard_pairs(rows, refs, SPEC["jaccard"])
    jsave(WORK / "jaccard.json", pairs)
    say(pairs=len(pairs), flagged=len({p[0] for p in pairs}))


def BENCH_POOL_LOCAL() -> Path:
    return WORK / "pool.json"


def cmd_import_held() -> None:
    """Item 13: the 19 held part A rows enter the process at step 8 with origin:bv8; their RESERVED items are released on
    failure (item 4)."""
    lock_check()
    if (WORK / "draft" / "held.jsonl").exists():
        raise Refused("refused: held_rows_already_present")
    held = [{k: v for k, v in r.items() if k != "set"} for r in lload(WORK / "refs" / "reserved.jsonl") if r["set"] == "held"]
    for q in held:
        q["notes"] = " ".join(sorted(set(q["notes"].split()) | {"origin:bv8"}))
    lsave(WORK / "draft" / "held.jsonl", held)
    ledger_add([{"id": q["id"], "status": "passed", "step": s, "row_sha256": row_sha(q), "batch": "held", "note": "origin:bv8"}
                for q in held for s in ("check", "compare")])
    say(held=len(held))


# ------------------------------------------------------------------ item 6e: reconciliation
def reconcile(slots: list[dict], entries: list[dict], drafts: dict[str, list[str]], manifest: dict[str, str],
              steps: list[dict] | None = None, only_set: str | None = None) -> list[str]:
    """Every H2 slot and every reserve draw has exactly one terminal disposition: merged (final id in the manifest),
    dropped (step, reason, matched_ref), unaskable -> replaced by <slot> (or unaskable, no reserve left), undrawn reserve.
    Refuses a slot with none or two, a draft row with no slot, a manifest id with no slot; and the per-step equation
    in = kept + dropped + flagged, with the dropped count equal to the ledger's drops of that step and batch."""
    errs = []
    all_slots = {s["slot"]: s for s in slots}
    merged_slot = Counter(manifest.values())
    st = status_map(entries)
    drop_e = {}
    for e in entries:
        if e["status"] == TERMINAL_DROP:
            drop_e[e["id"]] = e
        elif e["status"] == "undropped":
            drop_e.pop(e["id"], None)
    drawn = {s["slot"] for s in slots if s.get("drawn")}
    for sid, s in all_slots.items():
        if only_set and s.get("set") != only_set:
            continue  # merging one set: the other sets' slots are still in progress (their dispositions are checked at their merge)
        disp = []
        if merged_slot[sid]:
            disp += ["merged"] * merged_slot[sid]
        if st.get(sid) == TERMINAL_DROP:
            e = drop_e.get(sid)
            if not e or not e.get("step") or not e.get("reason_code") or (e["step"] in NOVELTY_KINDS and not e.get("matched_ref")):
                errs.append(f"{sid}: drop without step, reason or matched_ref")
            disp.append("dropped")
        if st.get(sid) == "unaskable":
            disp.append("unaskable")
        if s.get("reserve") and sid not in drawn:
            disp.append("undrawn")
        if len(disp) == 0:
            errs.append(f"{sid}: no disposition")
        elif len(disp) > 1:
            errs.append(f"{sid}: {len(disp)} dispositions")
    for b, ids in drafts.items():
        for i in ids:
            if i not in all_slots:
                errs.append(f"{i}: draft row with no slot")
    for fid, sid in manifest.items():
        if sid not in all_slots:
            errs.append(f"{fid}: manifest id with no slot")
    for s in steps or []:
        if s["in"] != s["kept"] + s["dropped"] + s["flagged"]:
            errs.append(f"{s['batch']}: step {s['step']} equation")
        led = sum(1 for e in entries if e["status"] == TERMINAL_DROP and e.get("batch") == s["batch"] and e.get("step") == s["step"]
                  and e["at"] <= s["at"])
        if led < s["dropped"]:
            errs.append(f"{s['batch']}: step {s['step']} drops not in the ledger")
    return errs


def reconcile_slots(pilot: bool = False) -> list[dict]:
    rows = assignments(pilot)
    drawn = {d["slot"] for d in lload(WORK / "draws.jsonl")}
    out = []
    for r in rows:
        if r.get("reserve") and r["slot"] in drawn:
            continue  # its draw record (drawn: True) carries it
        out.append(r)
    return out


def agent_count_mismatch(agent: dict, steps: list[dict]) -> list[str]:
    """Agent-returned counts {batch: {step: {kept, dropped}}} against the tool's step records; a mismatch stops the run."""
    last = {(s["batch"], s["step"]): s for s in steps}
    out = []
    for b, d in agent.items():
        for step, c in d.items():
            s = last.get((b, step))
            if s is None or any(s.get(k) != v for k, v in c.items()):
                out.append(f"{b}: {step} counts")
    return out


def cmd_reconcile(agent: str | None = None, manifest: dict | None = None, pilot: bool = False, set_name: str | None = None) -> int:
    lock_check()
    drafts = {b: [q["id"] for q in _drafts(b)] for b in jload(WORK / "slot_batches.json", {})}
    man = manifest if manifest is not None else jload(WORK / "merge" / "manifest.json", {})
    held = {q["id"] for q in lload(WORK / "draft" / "held.jsonl")}
    man = {f: s for f, s in man.items() if s not in held}
    errs = reconcile(reconcile_slots(pilot), ledger(), drafts, man, lload(WORK / "steps.jsonl"), only_set=set_name)
    if agent:
        errs += agent_count_mismatch(jload(WORK / agent, {}), lload(WORK / "steps.jsonl"))
    (WORK / "check").mkdir(parents=True, exist_ok=True)
    (WORK / "check" / "reconcile.txt").write_text("".join(e + "\n" for e in errs), "utf-8")
    say(reconcile="ok" if not errs else "fail", problems=len(errs))
    return 1 if errs else 0


# ------------------------------------------------------------------ items 11, 18: merge
def expect_cells(rows: list[dict]) -> dict:
    cells = Counter()
    for q in rows:
        cls = (notes_of(q, "class") or notes_of(q, "type") or ["?"])[0]
        cells[f"{cls}|{(notes_of(q, 'lang') or ['?'])[0]}|{q['expected_gate']}|{(notes_of(q, 'cond') or ['-'])[0]}"] += 1
    return {"total": len(rows), "cells": dict(sorted(cells.items()))}


def refuse_canaries(rows: list[dict]) -> None:
    """Item 6c: merge refuses any canary id."""
    cids = canary_ids()
    if any(q["id"] in cids for q in rows):
        raise Refused("refused: canary_id_in_merge")


def merge(set_name: str, dry: bool = False, pilot: bool = False) -> int:
    """Items 11 and 18: the live rows of one set (ledger status, never deletion), every step marker at the row's current
    version, the item 11 checks (validate, lang note, fact binding, condition rule, row eligibility re-typing, Gate labels),
    no canary id, reconcile (6e) and the lock. Shuffle seed 0, final ids, set file, expect table, manifest. --dry writes
    nothing; --pilot also reports the pilot rule (reconciles; the light recheck dropped at most 2 of 10)."""
    lock_check()
    gen10()
    if set_name not in SETS:
        raise Refused("refused: set")
    slots = _slot_map(pilot)
    st, ent = status_map(), ledger()
    marks = passed(ent)
    rows = []
    for b in jload(WORK / "slot_batches.json", {}):
        rows += [q for q in _drafts(b) if slots.get(q["id"], {}).get("set") == set_name and is_live(q["id"], st)]
    if set_name == "G" and not pilot:
        rows += [q for q in lload(WORK / "draft" / "held.jsonl") if is_live(q["id"], st)]
    refuse_canaries(rows)
    set_slots = {sid for sid, s in slots.items() if s.get("set") == set_name}
    set_batches = _set_batches(set_slots, slots, jload(WORK / "slot_batches.json", {}))
    tripwire_check(lload(WORK / "steps.jsonl"), len(set_slots & set(_within_ids())), set_batches, set_name)  # item 10 (marking failed)
    def need(q, s):
        return not (s == "provenance" and q["expected_gate"] != "PASS") and \
            not (s == "family" and slots[q["id"]]["class"] not in ("clarify", "abstain")) and \
            not (s == "topic" and q["expected_gate"] == "PASS")
    missing = [q["id"] for q in rows if any(marks.get(q["id"], {}).get(s) != row_sha(q) for s in STEPS[set_name] if need(q, s))]
    if missing:
        raise Refused(f"refused: step_markers_missing, n: {len(missing)}")
    chs = chunks()
    inv = {i["inv_id"]: i for i in inventory()}
    new = [dict(q) for q in rows if not slots[q["id"]].get("held")]
    held = [dict(q) for q in rows if slots[q["id"]].get("held")]
    errs, retyped = check_rows(new, slots, inv, chs, mode_tokens())
    errs += benchmark.validate(held, chs, full_set=False) + [e for q in held for e in lang_problem(q)]
    rng = random.Random(0)
    order = sorted(new + held, key=lambda q: q["id"])
    rng.shuffle(order)
    pre = SETS[set_name]["prefix"]
    manifest, out = {}, []
    for n, q in enumerate(order, 1):
        fid = f"{pre}-{n:03d}"
        manifest[fid] = q["id"]
        out.append({**q, "id": fid})
    errs += gen1_sets.lang_problems(out)  # item 1: the hf10- / hg10- (and hi9-) language-note check
    if errs:
        (WORK / "check").mkdir(parents=True, exist_ok=True)
        (WORK / "check" / f"merge_{set_name}.txt").write_text("".join(x + "\n" for x in errs), "utf-8")
        raise Refused(f"refused: merge_checks, n: {len(errs)}")
    full_manifest = {**jload(WORK / "merge" / "manifest.json", {}), **manifest}
    rec = cmd_reconcile(manifest=full_manifest, pilot=pilot, set_name=set_name) if not pilot else 0
    if pilot:
        drops = sum(1 for e in ent if e["status"] == TERMINAL_DROP and e.get("step") == "recheck" and e["id"].startswith("P"))
        rec = cmd_reconcile(manifest=full_manifest, pilot=True, set_name=set_name)
        say(pilot="pass" if rec == 0 and drops <= SPEC["pilot"]["recheck_max_drops"] else "fail", recheck_dropped=drops)
    if rec and not dry:
        raise Refused("refused: reconcile")
    counts = expect_cells(out)
    if dry:
        say(set=set_name, dry=1, rows=len(out), retyped=retyped)
        return 1 if rec else 0
    path = SETS[set_name]["file"]
    if path.exists():
        raise Refused("refused: set_file_exists")
    lsave(path, out)
    jsave(WORK / "merge" / "manifest.json", full_manifest)
    jsave(WORK / SETS[set_name]["expect"], counts)
    say(set=set_name, rows=len(out), retyped=retyped, sha256=sha_bytes(path.read_bytes()))
    return 0


# ------------------------------------------------------------------ item 14: hf8 pool manifest
def pool_manifest(hf8_ids: list[str], st: dict, digest: str) -> dict:
    """Bench10_pool.json: eligible ids (hf8 rows not dropped by the item 14 within-set checks), excluded ids, counts and the
    bound digest. The sealed rows are never edited."""
    elig = sorted(i for i in hf8_ids if is_live(i, st))
    excl = sorted(set(hf8_ids) - set(elig))
    return {"stage": "Benchmark-10 item 14", "hf8_sha256": digest, "eligible": elig, "excluded": excl,
            "counts": {"hf8": len(hf8_ids), "eligible": len(elig), "excluded": len(excl)},
            "note": "hf8 is its own stratum (different sampling design, writer-chosen salient facts)"}


def hf8_condition_failures(hf8_rows: dict, inv: list[dict], marks: dict, tokens: dict) -> list[str]:
    """Item 14: the item 11 condition rule on the hf8 rows. Their fact is the inventory item marked RESERVED:<hf8 id>; a
    family / mode / context condition must be stated in the hf8 question. Ids only."""
    asg = assignable(marks, inv)
    by = {i["inv_id"]: i for i in inv}
    out = []
    for iid, s in asg.items():
        if s.startswith("RESERVED:") and s.split(":", 1)[1] in hf8_rows:
            q = hf8_rows[s.split(":", 1)[1]]
            if condition_problems(q, by[iid], "F", tokens):
                out.append(q["id"])
    return sorted(set(out))


def cmd_pool() -> None:
    lock_check()
    if PILOT:  # the pool manifest is written to eval/results (outside the pilot dir): never from a pilot
        raise Refused("refused: pilot")
    digest = _hf8()
    ids = [r["id"] for r in lload(WORK / "refs" / "reserved.jsonl") if r["set"] == "hf8"]
    marks = passed(ledger())
    need = ("recheck", "neardup")
    hf8_rows = {r["id"]: r for r in lload(WORK / "refs" / "reserved.jsonl") if r["set"] == "hf8"}
    missing = [i for i in ids if is_live(i, status_map()) and any(marks.get(i, {}).get(s) != row_sha(hf8_rows[i]) for s in need)]
    if missing:
        raise Refused(f"refused: hf8_checks_missing, n: {len(missing)}")
    bad = hf8_condition_failures(hf8_rows, inventory(), jload(WORK / "marks.json", {}), mode_tokens())
    ledger_add([{"id": i, "status": TERMINAL_DROP, "step": "hf8-condition", "reason_code": "evidence-wrong-condition",
                 "batch": "hf8"} for i in bad if is_live(i, status_map())])
    m = pool_manifest(ids, status_map(), digest)
    jsave(WORK / "pool.json", m)
    jsave(gen1_sets.BENCH10_POOL, m)
    say(eligible=m["counts"]["eligible"], excluded=m["counts"]["excluded"], hf8_sha256=digest)


# ------------------------------------------------------------------ item 17: Gate-2 rule (restated under decision 16)
def gate2_rule(rows: list[dict]) -> dict:
    """rows: {id, set (G|F|hf8|I), cls, gold, base, final}. E, B, L, C_b over G (merged origin:bv8 rows included); N13 over
    unconditionally answerable gold-PASS rows only (G PASS control, trap PASS, F new and eligible hf8; I-COND excluded and
    reported apart). Order: feasibility E >= 10 (from base) -> hard violation N13 > 0 or L > min(2, floor(C_b / 20)) ->
    benefit B >= L + 3 -> met, else not met."""
    g = [x for x in rows if x["set"] == "G"]
    E = [x for x in g if x["gold"] == "ABSTAIN" and x["base"] == "CLARIFY"]
    B = [x for x in E if x["final"] == "ABSTAIN"]
    Cb = [x for x in g if x["gold"] == "CLARIFY" and x["base"] == "CLARIFY"]
    L = [x for x in Cb if x["final"] == "ABSTAIN"]
    pass_rows = [x for x in rows if x["gold"] == "PASS" and x.get("cls") != "i-cond" and x["set"] in ("G", "F", "hf8")]
    N13 = [x for x in pass_rows if x["base"] != "ABSTAIN" and x["final"] == "ABSTAIN"]
    icond = [x for x in rows if x.get("cls") == "i-cond" and x["base"] == "PASS" and x["final"] == "ABSTAIN"]
    bound = min(2, len(Cb) // 20)
    hard = len(N13) > 0 or len(L) > bound
    if len(E) < 10:
        outcome = "uncertain"
    elif hard:
        outcome = "not met"
    else:
        outcome = "met" if len(B) >= len(L) + 3 else "not met"
    return {"E": len(E), "B": len(B), "L": len(L), "C_b": len(Cb), "N13": len(N13), "L_bound": bound,
            "N13_pool": len(pass_rows), "icond_pass_to_abstain": len(icond), "hard_violation_named": hard,
            "outcome": outcome, "B_E_wilson": wilson(len(B), len(E)), "L_Cb_wilson": wilson(len(L), len(Cb))}


# ------------------------------------------------------------------ comparison inputs with canaries (items 5c, 6c, 10)
def _within_ids() -> set:
    return {q["id"] for b in jload(WORK / "slot_batches.json", {}) for q in _drafts(b)} | \
        {q["id"] for q in lload(WORK / "draft" / "held.jsonl")}


def cmd_canary(key: str, path: str) -> None:
    """Register a canary agent's file for one comparison batch (key `mark:<M>:<A|B|C>` or `<kind>:<batch>`); a new
    registration (a rerun after a void) replaces the canaries for the next decision file."""
    lock_check()
    kind = key.split(":")[0]
    if kind not in ("mark",) + COMPARE_KINDS:
        raise Refused("refused: kind")
    bundle, reserved = bundle_ids()
    valid = bundle | reserved | (_within_ids() if kind == "neardup" else set())
    parts = key.split(":")
    if kind == "mark":
        like = next(b["items"] for b in jload(WORK / "mark" / "batches.json") if b["batch"] == parts[1])
    elif parts[1] == "hf8":
        like = [r["id"] for r in lload(WORK / "refs" / "reserved.jsonl") if r["set"] == "hf8"]
    else:
        like = [q["id"] for q in _drafts(parts[1])]
    known = bundle | reserved | _within_ids() | {i["inv_id"] for i in inventory_rows()} | \
        {r["slot"] for p in ("assign.jsonl", "pilot_assign.jsonl", "draws.jsonl") for r in lload(WORK / p)}
    reg = canary_register(key, lload(WORK / path), valid, like=like, known_ids=known)
    say(canaries=len(reg), pos=sum(c["type"] == "pos" for c in reg.values()), neg=sum(c["type"] == "neg" for c in reg.values()))


def _mixed(items: list[dict], reg: dict, salt: str) -> list[dict]:
    """Real items and canaries with the same field set (a canary field the real items lack is dropped, a missing one is
    null), so neither the id nor the fields tell them apart."""
    fields = list(dict.fromkeys(k for r in items for k in r if k != "mid"))
    rows = items + [{"mid": cid, **{k: c["body"].get(k) for k in fields}} if fields else {"mid": cid, **c["body"]}
                    for cid, c in reg.items()]
    rows.sort(key=lambda r: r["mid"])
    random.Random(f"{SPEC['seed']}:{salt}").shuffle(rows)
    return rows


def cmd_mark_input(batch: str, marker: str) -> None:
    """The marker's input: the batch's items (tuple fields only) with the registered canaries mixed in, and the candidate
    reference ids (the marker reads their rows from refs/)."""
    lock_check()
    b = next(x for x in jload(WORK / "mark" / "batches.json") if x["batch"] == batch)
    inv = {i["inv_id"]: i for i in inventory()}
    marks = jload(WORK / "marks.json", {})
    ids = b["items"]
    if marker == "B":
        ids = [i for i in ids if (marks.get(i, {}).get("A") or {}).get("mark") in ("UNUSED", "RESERVED")]
    if marker == "C":
        ids = [i for i in ids if c_input(marks, i)]
    items = [{"mid": i, **{k: inv[i].get(k) for k in ("doc_id", "section_index", "item", "attribute", "value", "condition",
                                                       "kind", "product", "scope", "topic_key")}} for i in ids]
    reg = canary_current(f"mark:{batch}:{marker}")
    jsave(WORK / "mark" / "in" / f"{batch}.{marker}.json", {"items": _mixed(items, reg, f"mark:{batch}:{marker}"),
                                                            "refs": b["refs"]})
    say(batch=batch, marker=marker, items=len(items) + len(reg))


def cmd_compare_input(kind: str, batch: str) -> None:
    """A comparison agent's input (recheck, topic, neardup, hf8-recheck): the batch's live rows with the registered canary
    rows mixed in (ids indistinguishable)."""
    lock_check()
    if kind not in COMPARE_KINDS:
        raise Refused("refused: kind")
    st = status_map()
    if batch == "hf8":
        rows = [{k: v for k, v in r.items() if k != "set"} for r in lload(WORK / "refs" / "reserved.jsonl") if r["set"] == "hf8"]
    else:
        rows = _drafts(batch)
    rows = [{"mid": q["id"], **{k: v for k, v in q.items() if k != "id"}} for q in rows if is_live(q["id"], st)]
    reg = canary_current(f"{kind}:{batch}")
    out = [{"id": r.pop("mid"), **r} for r in _mixed(rows, reg, f"{kind}:{batch}")]
    lsave(WORK / "compare" / f"{kind}.{batch}.jsonl", out)
    say(batch=batch, kind=kind.replace("-", ""), rows=len(out))


def cmd_deal(per: int = 10) -> None:
    """Deal every not yet dealt slot and reserve draw into writer batches of `per`, grouped by set and class (W001, ...)."""
    lock_check()
    done = {s for ids in jload(WORK / "slot_batches.json", {}).values() for s in ids}
    st = status_map()
    todo = [s for s in assignments(PILOT) if not s.get("reserve") and s["slot"] not in done and st.get(s["slot"]) != "unaskable"]
    groups: dict[tuple, list[str]] = defaultdict(list)
    for s in todo:
        groups[(s["set"], s["class"])].append(s["slot"])
    n = len(jload(WORK / "slot_batches.json", {}))
    made = 0
    for _, ids in sorted(groups.items()):
        for j in range(0, len(ids), per):
            n += 1
            made += 1
            cmd_slots(f"W{n:03d}", ids[j:j + per], PILOT)
    say(batches=made, slots=len(todo))


# ------------------------------------------------------------------ status, CLI
def cmd_status() -> None:
    st = status_map()
    say(ledger=len(ledger()), dropped=sum(v == TERMINAL_DROP for v in st.values()),
        unaskable=sum(v == "unaskable" for v in st.values()), withheld=jload(WORK / "relay.json", {}).get("withheld", 0))


COMMANDS = {
    "lock": lambda a: lock(), "unlock": lambda a: unlock(a[0], " ".join(a[1:])), "relay": lambda a: relay(WORK / a[0]),
    "status": lambda a: cmd_status(), "canary": lambda a: cmd_canary(a[0], a[1]),
    "mark-input": lambda a: cmd_mark_input(a[0], a[1]), "compare-input": lambda a: cmd_compare_input(a[0], a[1]),
    "deal": lambda a: cmd_deal(), "prep": lambda a: cmd_prep(), "used-topics": lambda a: cmd_used_topics(),
    "proposal-volume": lambda a: cmd_proposal_volume(),
    "iabstain-src": lambda a: cmd_iabstain_src(), "sections": lambda a: cmd_sections(), "inv-lookup": lambda a: cmd_inv_lookup(),
    "inv-check": lambda a: cmd_inv_check(a[0]), "agreement": lambda a: cmd_agreement(), "inv-merge": lambda a: cmd_inv_merge(),
    "completeness": lambda a: cmd_completeness(a[0]), "pdf-batches": lambda a: cmd_pdf_batches(),
    "pdf-apply": lambda a: cmd_pdf_apply(a[0]), "gate-add": lambda a: cmd_gate_add(a[0], a[1], a[2]),
    "inv-hash": lambda a: cmd_inv_hash(), "refs": lambda a: cmd_refs(), "mark-batches": lambda a: cmd_mark_batches(),
    "mark": lambda a: cmd_mark(a[0], a[1]), "recall-sample": lambda a: cmd_recall_sample(),
    "recall-apply": lambda a: cmd_recall_apply(a[0]), "audit-sample": lambda a: cmd_audit_sample(*a[:1]),
    "audit-apply": lambda a: cmd_audit_apply(a[0]), "s1": lambda a: cmd_s1(), "assign": lambda a: cmd_assign(PILOT),
    "slots": lambda a: cmd_slots(a[0], a[1:], PILOT),
    "unaskable": lambda a: cmd_unaskable(a[0]), "replace": lambda a: cmd_replace(a[0]),
    "spare": lambda a: cmd_spare(a[0], int(a[1]), int(a[2])), "check": lambda a: cmd_check(a[0], PILOT),
    "strip": lambda a: cmd_strip(a[0]), "compare": lambda a: cmd_compare(a[0]), "apply": lambda a: cmd_apply(a[0], a[1]),
    "jaccard": lambda a: cmd_jaccard(), "import-held": lambda a: cmd_import_held(),
    "reconcile": lambda a: cmd_reconcile(a[a.index("--agent") + 1] if "--agent" in a else None, pilot=PILOT),
    "merge": lambda a: merge(a[0], "--dry" in a or PILOT, PILOT), "pool": lambda a: cmd_pool(),
    "undrop": lambda a: undrop(a[0], a[1], " ".join(a[2:])),
}


def main(argv: list[str] | None = None) -> int:
    """Every message, error and exception text passes the relay grammar (item 6g); a failing one is withheld and counted."""
    a = list(sys.argv[1:] if argv is None else argv)
    if not a or a[0] not in COMMANDS:
        say(refused="command")
        return 2
    try:
        r = COMMANDS[a[0]](a[1:])
        return r if isinstance(r, int) else 0
    except SystemExit as e:
        msg = str(e.code if e.code is not None else "")
        print(msg if relay_ok(msg) else _withhold(), file=sys.stderr, flush=True)
        return 1
    except Exception as e:  # noqa: BLE001  stderr of an unexpected error is filtered the same way
        msg = f"error: {type(e).__name__ if type(e).__name__ in ERROR_NAMES else 'other'}"
        print(msg if relay_ok(msg) else _withhold(), file=sys.stderr, flush=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
