"""Answer-1 (CPU): BM25 top-10 of the dev sets with the current aliases and _phrase vs HEAD's registry and the old _phrase.
Run before the Answer-1 commit; after it, HEAD is the new registry and the diff is empty."""
import json, os, re, sys
os.environ["DEXRAG_MVP"] = "3"
ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT), str(ROOT / "eval" / "answer1")]; os.chdir(ROOT)
from pathlib import Path
import retrieve, router_check
chunks = [json.loads(l) for l in open("index_mvp3/chunks.jsonl")]
qs = router_check.questions()
def run():
    bm = retrieve.BM25(chunks, analyzer=retrieve.Analyzer(retrieve.DEFAULT))
    return {f"{q['set']}/{q['id']}": [c["chunk_id"] for _, c in bm.search(q["question"], 10)] for q in qs}
after = run()
import subprocess, tempfile; head = Path(tempfile.mkdtemp()) / "reg.json"; head.write_bytes(subprocess.check_output(["git", "show", "HEAD:corpus_v3/product_registry.json"])); retrieve.REGISTRY = head
retrieve._phrase = lambda p, _n=retrieve.normalize: (lambda p: (r"(?<![0-9a-z])" if p[0].isascii() and p[0].isalnum() else "") + re.escape(p) + (r"(?![0-9a-z])" if p[-1].isascii() and p[-1].isalnum() else ""))(_n(p))
before = run()
ch = [k for k in after if after[k] != before[k]]
print("questions", len(after), "top10 changed", len(ch))
for k in ch:
    print(k, "set-diff", len(set(after[k]) ^ set(before[k])) // 2, "top1 same" if after[k][:1] == before[k][:1] else "TOP1 CHANGED")
