"""Generation-1 judge harness (MILESTONES Generation-1 items 12-13; D3 waiver; PROCESS-ISSUES #7 disclosed).

The harness writes blinded batch files and brief texts and ingests label files. It runs no agent itself: claude_2 starts
the fresh-context judge agents (two different Claude models), the adjudicator and the re-judge with the brief texts.
Codex never receives question text (decision 2).

Blinding: replies are shuffled with seed 0, system ids are replaced by random tokens (seeded), formatting is normalised.
Label reuse: a label is reused across configurations only when question, reply text, claims JSON and cited evidence (ids
and text) are identical (item_key); the sharing is disclosed (keymap). Batches of 10 per judge call.
Sealed sets: batch files go under /home/ben/dexmart-rag-sealed/ only (the main thread never opens them) and only after
Gen1 freeze part 2 is committed (gen1.guard).
"""
from __future__ import annotations

import collections
import hashlib
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIR = ROOT / "gen1_judge"
RUBRIC = DIR / "rubric.md"
PROMPTS = {"judge": DIR / "judge_prompt.md", "adjudicate": DIR / "adjudicate_prompt.md", "rejudge": DIR / "rejudge_prompt.md"}
SEALED_ROOT = Path("/home/ben/dexmart-rag-sealed")
BATCH, SEED, SUBSET_N = 10, 0, 100
JUDGE_MODELS = ("opus", "sonnet")  # two different Claude models (item 13); adjudicator and re-judge: fresh "opus" agents
BINARY = ("answer", "complete", "has_incorrect_claim", "entailed", "citation_correct", "unsupported_prose", "wrong_language",
          "H1", "H2", "H3")
COUNTS = ("claims_total", "claims_incorrect")
H = ("H1", "H2", "H3")


def sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def subset_ids(dev_ids: list[str], n: int = SUBSET_N, seed: int = SEED) -> list[str]:
    """Item 13: the fixed 100-id dev subset for earlier prompt revisions, drawn by seed from the sorted dev ids."""
    return sorted(random.Random(seed).sample(sorted(dev_ids), n))


def freeze_facts(dev_ids: list[str] | None = None) -> dict:
    """What freeze part 1 records: rubric and prompt sha, the subset, labels, batch size, seed, judge models."""
    if dev_ids is None:
        import llm1
        dev_ids = [q["id"] for qs in llm1.dev_sets().values() for q in qs]
    return {"rubric_sha256": sha_file(RUBRIC), "prompts_sha256": {k: sha_file(p) for k, p in PROMPTS.items()},
            "subset_ids": subset_ids(dev_ids), "binary_labels": BINARY, "count_labels": COUNTS, "batch": BATCH, "seed": SEED,
            "judge_models": JUDGE_MODELS, "harness_sha256": sha_file(Path(__file__))}


def normalise(text: str) -> str:
    """Formatting normalisation for blinding: NFC-ish whitespace collapse, trailing spaces and blank lines removed."""
    lines = [re.sub(r"[ \t　]+", " ", x).strip() for x in (text or "").splitlines()]
    return "\n".join(x for x in lines if x)


def item_key(question: str, reply: str, claims, evidence: list[dict]) -> str:
    """Label-reuse identity (Codex A2 change 4): question, reply text, claims JSON and cited evidence ids and text."""
    blob = json.dumps({"q": question, "r": reply, "c": claims, "e": [[e["id"], e["text"]] for e in evidence]},
                      sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()


def build_items(entries: list[dict], seed: int = SEED) -> tuple[list[dict], dict]:
    """entries: {qid, system, question, answer_key, gold: [{id, text}], cited: [{id, text}], reply, claims}. Returns
    (unique blinded items in shuffled order, keymap token -> [[qid, system], ...]). Identical items share one token."""
    by: dict[str, dict] = {}
    share: dict[str, list] = collections.defaultdict(list)
    for e in entries:
        k = item_key(e["question"], e["reply"], e["claims"], e["cited"])
        share[k].append([e["qid"], e["system"]])
        by.setdefault(k, e)
    rng = random.Random(seed)
    keys = sorted(by)
    rng.shuffle(keys)
    toks = {k: "t%08x" % rng.getrandbits(32) for k in keys}
    if len(set(toks.values())) != len(toks):
        raise SystemExit("token collision: change the seed")
    items = [{"token": toks[k], "question": by[k]["question"], "answer_key": by[k]["answer_key"],
              "gold_passages": by[k]["gold"], "cited_passages": by[k]["cited"], "reply": normalise(by[k]["reply"]),
              "claims": by[k]["claims"]} for k in keys]
    keymap = {toks[k]: sorted(share[k]) for k in keys}
    return items, keymap


def batches(items: list[dict], size: int = BATCH) -> list[list[dict]]:
    return [items[i:i + size] for i in range(0, len(items), size)]


def check_out_dir(out: Path, sealed: bool) -> None:
    out = out.resolve()
    inside = SEALED_ROOT in out.parents or out == SEALED_ROOT
    if sealed and not inside:
        raise SystemExit("sealed-set judge batches go under /home/ben/dexmart-rag-sealed/ only")
    if not sealed and inside:
        raise SystemExit("dev judge batches do not go into the sealed directory")
    if sealed:
        import gen1
        if not gen1.committed(gen1.FREEZE, ("part1", "part2")):
            raise SystemExit("sealed-set judging needs Gen1 freeze part 2 committed")


def write_phase(entries: list[dict], out: Path, phase: str, sealed: bool = False) -> dict:
    """Write batch_NNN.json, the keymap (kept apart from the batches) and the brief texts for judge 1 and judge 2. Prints
    and returns counts only."""
    check_out_dir(out, sealed)
    items, keymap = build_items(entries)
    d = out / phase
    d.mkdir(parents=True, exist_ok=True)
    bs = batches(items)
    for i, b in enumerate(bs, 1):
        (d / f"batch_{i:03d}.json").write_text(json.dumps(b, ensure_ascii=False, indent=1) + "\n", "utf-8")
    (d / "keymap.json").write_text(json.dumps(keymap, indent=1, sort_keys=True) + "\n", "utf-8")
    tmpl = PROMPTS["judge"].read_text("utf-8")
    briefs = {}
    for j, model in enumerate(JUDGE_MODELS, 1):
        (d / f"judge{j}").mkdir(exist_ok=True)
        briefs[f"judge{j}"] = {"model": model, "briefs": [tmpl.replace("{RUBRIC}", str(RUBRIC)).replace("{BATCH}", str(d / f"batch_{i:03d}.json"))
                                                         .replace("{LABELS}", str(d / f"judge{j}" / f"labels_{i:03d}.json")) for i in range(1, len(bs) + 1)]}
    (d / "briefs.json").write_text(json.dumps(briefs, ensure_ascii=False, indent=1) + "\n", "utf-8")
    plan = call_plan(len(entries), len(items))
    print(json.dumps({"phase": phase, **plan}))
    return plan | {"dir": str(d)}


def call_plan(n_entries: int, n_unique: int, disagree_rate: float = 0.15) -> dict:
    """Item 13: agent calls per phase, printed before judging starts (adjudication and re-judge are estimates)."""
    nb = -(-n_unique // BATCH)
    return {"replies": n_entries, "unique_items": n_unique, "reused_labels": n_entries - n_unique, "batches": nb,
            "judge_calls": 2 * nb, "adjudication_calls_estimate": -(-int(n_unique * disagree_rate) // BATCH),
            "rejudge_calls": "one per batch of adjudicated H items (after adjudication)"}


def validate(labels: list[dict], tokens: set[str]) -> list[str]:
    bad = []
    for x in labels:
        if x.get("token") not in tokens:
            bad.append("unknown token")
            continue
        bad += [f"{x['token']}: {k} not bool" for k in BINARY if not isinstance(x.get(k), bool)]
        bad += [f"{x['token']}: {k} not int" for k in COUNTS if not isinstance(x.get(k), int)]
    if {x.get("token") for x in labels} != tokens:
        bad.append("labels do not cover exactly the batch tokens")
    return bad


def ingest(d: Path, judge: str) -> dict[str, dict]:
    """token -> labels for one judge, every batch checked against its tokens."""
    out = {}
    for bf in sorted(d.glob("batch_*.json")):
        toks = {x["token"] for x in json.loads(bf.read_text("utf-8"))}
        lf = d / judge / bf.name.replace("batch_", "labels_")
        if not lf.exists():
            raise SystemExit(f"{judge}: {lf.name} missing")
        labs = json.loads(lf.read_text("utf-8"))
        bad = validate(labs, toks)
        if bad:
            raise SystemExit(f"{judge} {lf.name}: {bad[:5]}")
        out |= {x["token"]: x for x in labs}
    return out


def agreement(j1: dict[str, dict], j2: dict[str, dict]) -> dict:
    """Raw agreement and Cohen's κ per binary label, before adjudication."""
    import gen1
    toks = sorted(set(j1) & set(j2))
    return {k: {"n": len(toks), "raw": round(sum(j1[t][k] == j2[t][k] for t in toks) / len(toks), 4) if toks else None,
                "kappa": gen1.cohen_kappa([j1[t][k] for t in toks], [j2[t][k] for t in toks])} for k in BINARY}


def disputes(j1: dict[str, dict], j2: dict[str, dict]) -> dict[str, dict]:
    """token -> {label: [value_a, value_b]} for every binary label the judges disagree on (no judge identity)."""
    out = {}
    for t in sorted(set(j1) & set(j2)):
        d = {k: sorted([j1[t][k], j2[t][k]]) for k in BINARY if j1[t][k] != j2[t][k]}
        if d:
            out[t] = d
    return out


def adjudicated(j1: dict, j2: dict, adj: dict) -> dict[str, dict]:
    """Agreed binary labels kept; disputed ones taken from the adjudicator (a missing one refuses). Claim counts: the
    adjudicator's when given, else the larger of the two judges' (conservative)."""
    out = {}
    for t in sorted(set(j1) & set(j2)):
        lab = {}
        for k in BINARY:
            if j1[t][k] == j2[t][k]:
                lab[k] = j1[t][k]
            elif t in adj and k in adj[t]:
                lab[k] = adj[t][k]
            else:
                raise SystemExit(f"{t}: disputed label {k} not adjudicated")
        for k in COUNTS:
            lab[k] = (adj.get(t) or {}).get(k, max(j1[t][k], j2[t][k]))
        out[t] = lab
    return out


def rejudge_queue(adj_labels: dict[str, dict]) -> dict[str, list[str]]:
    """Item 12: every adjudicated H label is re-judged once by a fresh agent."""
    return {t: [h for h in H if lab[h]] for t, lab in adj_labels.items() if any(lab[h] for h in H)}


def per_question(keymap: dict, labels: dict[str, dict]) -> dict[tuple[str, str], dict]:
    """(qid, system) -> labels, through the reuse keymap."""
    return {tuple(e): labels[t] for t, es in keymap.items() if t in labels for e in es}
