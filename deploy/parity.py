"""Deploy-1 30(a): deploy/search.py (L3 tier store) against retrieve.retrieve() on the 547 dev questions (llm1.dev_sets()).

  deploy/.venv/bin/python -m deploy.parity --state DIR [--no-igpu] [--out FILE]

Compares the whole result (hits: ids, order, scores, pages, every other field; trace; gate). Prints ids and counts only.
--no-igpu: embed.reranker is replaced by a function that raises, so no iGPU model is ever loaded; a question whose
rerank pairs are not all stored is reported as `needs_igpu` (pending), never silently scored.
The output also records code_sha256 (parity.py, search.py, tiers.py, hashed before the run) and the run time; the merge
(deploy.acceptance) refuses `met` when they differ from the current files.
The output records `reranker_device` ({device_name, device_architecture} of the model this run loaded, null when none was).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
from pathlib import Path

from deploy.config import REPO, TZ, sha256_file

CODE_FILES = ("parity.py", "search.py", "tiers.py")  # the code a parity result is only valid for (30(a))

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")


class IGPUForbidden(RuntimeError):
    pass


def record_reranker_device(embed_mod, sink: list) -> None:
    """Wrap embed_mod.reranker so each model the run really loads appends its device (OvModel.device_name /
    device_architecture, read from the OpenVINO device by embed.py; nothing is set here) to `sink`."""
    orig = embed_mod.reranker

    def recording(*a, **k):
        tok, model = orig(*a, **k)
        sink.append({"device_name": getattr(model, "device_name", None),
                     "device_architecture": getattr(model, "device_architecture", None)})
        return tok, model
    embed_mod.reranker = recording


def run(state: Path, no_igpu: bool, ids: set[str] | None = None) -> dict:
    code = {f: sha256_file(REPO / "deploy" / f) for f in CODE_FILES}  # hashed before anything runs
    started = dt.datetime.now(TZ).isoformat(timespec="seconds")
    import embed
    import llm1
    import retrieve as r

    from deploy import search, tiers
    if no_igpu:
        def _forbid(*a, **k):
            raise IGPUForbidden("live reranker load refused (--no-igpu)")
        embed.reranker = _forbid
    devices: list[dict] = []
    if not no_igpu:
        record_reranker_device(embed, devices)
    _, amap_sha = tiers.load_access_map()
    ts = search.TierSearch(search.TierStore(state / "tiers" / "L3", amap_sha))
    out = {"n": 0, "compared": 0, "differences": [], "needs_igpu": [], "by_set": {}, "dense_live_encoded": 0}
    t0 = time.time()
    vec = r.load_vectors(r.DEFAULT_DENSE)
    for s, qs in llm1.dev_sets().items():
        b = out["by_set"].setdefault(s, {"n": 0, "compared": 0, "differences": 0, "needs_igpu": 0})
        for q in qs:
            if ids is not None and q["id"] not in ids:
                continue
            out["n"] += 1
            b["n"] += 1
            try:
                ref = r.retrieve(q["question"])
                got = search.parity_view(ts.search(q["question"]))
            except IGPUForbidden:
                out["needs_igpu"].append(q["id"])
                b["needs_igpu"] += 1
                continue
            except r.NotScored:
                out["needs_igpu"].append(q["id"])
                b["needs_igpu"] += 1
                continue
            out["compared"] += 1
            b["compared"] += 1
            out["dense_live_encoded"] += r.emb_key("query", q["question"]) not in ts.store.vectors
            if got != ref:
                hk = [h["chunk_id"] for h in ref["hits"]] == [h["chunk_id"] for h in got["hits"]]
                out["differences"].append({"id": q["id"], "same_ids_order": hk,
                                           "same_scores": [h["score"] for h in ref["hits"]] == [h["score"] for h in got["hits"]]})
                b["differences"] += 1
    out["seconds"] = round(time.time() - t0, 1)
    out["code_sha256"] = code
    out["run_started"], out["run_finished"] = started, dt.datetime.now(TZ).isoformat(timespec="seconds")
    # the device the reranker really ran on in this run (30(a) "with the iGPU"); None when no reranker was loaded
    out["reranker_device"] = devices[0] if devices else None
    out["n_differences"] = len(out["differences"])
    out["stored_query_vectors_in_master"] = sum(1 for qs in llm1.dev_sets().values() for q in qs
                                               if r.emb_key("query", q["question"]) in vec)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", type=Path, required=True)
    ap.add_argument("--no-igpu", action="store_true")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    res = run(a.state, a.no_igpu)
    s = json.dumps(res, indent=1)
    if a.out:
        a.out.write_text(s + "\n")
    print(json.dumps({k: v for k, v in res.items() if k not in ("needs_igpu",)} | {"n_needs_igpu": len(res["needs_igpu"])}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
