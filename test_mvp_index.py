"""Decision 21 MVP index switch (DEXRAG_MVP=1), its holdout guard, the MVP router and the evidence-hit rule.
Run: pytest test_mvp_index.py (the env switch is read at import, so each mode runs in its own process)."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

PROBE = r"""
import builtins, io, json, pathlib, sys
sys.path.insert(0, %r)
import embed, retrieve
from retrieve import benchmark
opened = []
_open, _read = builtins.open, pathlib.Path.read_text
builtins.open = lambda f, *a, **k: (opened.append(str(f)), _open(f, *a, **k))[1]
pathlib.Path.read_text = lambda self, *a, **k: (opened.append(str(self)), _read(self, *a, **k))[1]
qs = embed.queries() if retrieve.MVP else []
v1, v2 = (embed.queries_v1(), embed.queries_v2()) if retrieve.MVP else ([], [])
r = {} if not retrieve.MVP else {t: retrieve.Analyzer(retrieve.DEFAULT).route(t) for t in (
    "DEV 警報閃13次是啥", "DEV雙軸驅動器過電壓報警是幾伏特跳的？", "EV驅動器可以放在幾度的環境下用？", "ev 數位轉速 No.2",
    "請問bvp電壓太低幾V會報低壓警報", "ELVDR-K020CQ 這型號最大電流是多少安培", "AFS 那台 400W 的", "ELV 的 STA 燈",
    "our device dev-board event level", "類比輸入可以直接接 0~10V 的訊號嗎？", "RS-485 速度我想設 115200，撥碼開關要怎麼撥？")}
nums = None
if retrieve.MVP and retrieve.benchmark.CHUNKS.exists():  # retrieve() on a question naming no product (CLARIFY), BM25 lane only
    res = retrieve.retrieve("類比輸入可以直接接 0~10V 的訊號嗎？", dense=None)
    nums = [res["trace"]["route"]["products"], "gate" in res]
print(json.dumps({"nums": nums, "chunks": str(benchmark.CHUNKS), "registry": str(retrieve.REGISTRY), "manifest": str(retrieve.MANIFEST),
                  "emb": str(retrieve.EMBEDDINGS), "out": str(embed.OUT), "dense": retrieve.DEFAULT_DENSE,
                  "rerank": retrieve.DEFAULT_RERANK, "n": len(qs), "v1": v1 == qs, "v2": v2,
                  "opened": [p for p in opened if "holdout" in p], "routes": r}))
"""


def probe(mvp: bool) -> dict:
    env = {k: v for k, v in os.environ.items() if k != "DEXRAG_MVP"} | ({"DEXRAG_MVP": "1"} if mvp else {})
    out = subprocess.run([sys.executable, "-c", PROBE % str(ROOT)], env=env, capture_output=True, text=True, check=True)
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_default_paths_unchanged():
    d = probe(False)
    assert d["chunks"] == str(ROOT / "index" / "chunks.jsonl")
    assert d["registry"] == str(ROOT / "product_registry.json") and d["manifest"] == str(ROOT / "corpus.json")
    assert d["emb"] == d["out"] == str(ROOT / "index" / "embeddings")
    assert d["dense"] == "granite" and d["rerank"] == ["gte-rr", "rr", 10]


def test_mvp_paths_questions_and_no_holdout():
    d = probe(True)
    assert d["chunks"] == str(ROOT / "index_mvp" / "chunks.jsonl")
    assert d["registry"] == str(ROOT / "corpus_v2" / "product_registry.json")
    assert d["manifest"] == str(ROOT / "corpus_v2" / "corpus.json")
    assert d["emb"] == d["out"] == str(ROOT / "index_mvp" / "embeddings")
    assert d["dense"] == "bge-m3" and d["rerank"] is None
    assert d["n"] == len((ROOT / "eval" / "mvp_dev.jsonl").read_text("utf-8").splitlines()) and d["v1"] and d["v2"] == []
    assert d["opened"] == []  # embed's question sets never open a holdout file in MVP mode


def test_mvp_router():
    r = probe(True)["routes"]
    assert r["DEV 警報閃13次是啥"] == ["dev"] and r["DEV雙軸驅動器過電壓報警是幾伏特跳的？"] == ["dev"]
    assert r["EV驅動器可以放在幾度的環境下用？"] == ["ev"] and r["ev 數位轉速 No.2"] == ["ev"]  # DEV / ELV never claim EV
    assert r["請問bvp電壓太低幾V會報低壓警報"] == ["bvp"] and r["ELVDR-K020CQ 這型號最大電流是多少安培"] == ["elv"]
    assert r["AFS 那台 400W 的"] == ["afs"] and r["ELV 的 STA 燈"] == ["elv"]
    assert r["our device dev-board event level"] == ["dev"]  # ponytail: 'dev' as a whole word routes; zh questions only so far
    assert r["類比輸入可以直接接 0~10V 的訊號嗎？"] == [] and r["RS-485 速度我想設 115200，撥碼開關要怎麼撥？"] == []


HIT = r"""
import sys
sys.path.insert(0, %r)
import mvp_index
m = mvp_index.matches
c = {"doc_id": "ev", "pages": [5, 7], "text": "過電壓\n  保護 60 V"}
assert m(c, {"doc_id": "ev", "page": 6, "text": "過電壓 保護 60 V"})  # whitespace collapsed, page inside the range
assert not m(c, {"doc_id": "ev", "page": 8, "text": "過電壓"})  # page outside the range
assert not m(c, {"doc_id": "elv", "page": 6, "text": "過電壓"})  # other document
assert not m(c, {"doc_id": "ev", "page": 6, "text": "欠電壓"})
t = {"doc_id": "dev", "pages": [1, 1], "text": "|項目|規格|\n|峰值電流|50 A (單路)<br>100 A|"}
assert m(t, {"doc_id": "dev", "page": 1, "text": "峰值電流 50 A (單路) 100 A"})  # table row = its cells
"""


def test_hit_rule():  # own process: importing mvp_index switches on MVP mode
    subprocess.run([sys.executable, "-c", HIT % str(ROOT)], check=True)


def test_mvp_no_product_question_and_embed_guard():
    nums = probe(True)["nums"]
    assert nums in (None, [[], False])  # no crash on number-less MVP ids (Gate skipped: none fitted on index_mvp); None = not built
    env = os.environ | {"DEXRAG_MVP": "1"}
    for flag in ("--v6", "--v5", "--live"):
        r = subprocess.run([sys.executable, str(ROOT / "embed.py"), "--model", "m3", flag], env=env, capture_output=True, text=True)
        assert r.returncode == 2 and "DEXRAG_MVP=1" in r.stderr  # refused before any holdout or PJI store is touched


def test_mvp3_paths_and_visibility():
    """Decision 22.7: DEXRAG_MVP=3 is corpus_v3 -> index_mvp3/ (index_mvp/ stays the baseline); rerank store follows INDEX."""
    env = {k: v for k, v in os.environ.items() if k != "DEXRAG_MVP"} | {"DEXRAG_MVP": "3"}
    code = (f"import sys, json; sys.path.insert(0, {str(ROOT)!r}); import retrieve, embed, mvp_index; "
            "\nif retrieve.benchmark.CHUNKS.exists():\n"
            "    assert retrieve.retrieve('manual', dense=None)['hits']\n"
            "print(json.dumps([str(retrieve.INDEX), str(retrieve.MANIFEST), str(retrieve.MVP_DEV), str(embed.RR_OUT), "
            "str(mvp_index.RESULT), retrieve.MVP, retrieve.visible([{'audience': 'internal', 'doc_type': 'user_manual'}, "
            "{'audience': 'internal', 'doc_type': 'catalog'}, {'audience': None, 'doc_type': 'user_manual'}]) ]))")
    i, m, dev, rr, res, mvp, vis = json.loads(subprocess.run([sys.executable, "-c", code], env=env, capture_output=True,
                                                             text=True, check=True).stdout.splitlines()[-1])
    assert (i, m, dev, rr) == (str(ROOT / "index_mvp3"), str(ROOT / "corpus_v3" / "corpus.json"),
                               str(ROOT / "eval" / "mvp3_dev.jsonl"), str(ROOT / "index_mvp3" / "rerank"))
    assert res.endswith("MVP3_retrieval_dev.json") and mvp is True
    assert vis == [{"audience": "internal", "doc_type": "user_manual"}]  # unknown doc type and missing audience stay hidden
