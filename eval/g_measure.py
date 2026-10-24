"""Independent G (stage 12) dev-only check. Writes nothing to the repo. Never touches holdout/sealed."""
import sys, collections
import pathlib; _R = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(_R)); sys.path.insert(0, str(_R / "eval"))
import retrieve as R
from eval import benchmark as bm

FW = """什麼 甚麼 怎麼 怎樣 如何 為何 為什 哪個 哪些 哪一 哪裡 多少 幾個 是否 是不
這個 那個 這些 那些 這樣 那樣 這邊 那邊
如果 假如 要是 但是 可是 而且 或是 還是 然後 因為 所以
可以 能不 是不 請問 想問 我想 我要 我們 你們 一下 一個
的 了 嗎 呢 吧 啊""".split()
FW = set(FW)  # de-duplicated (是不 twice)

class G(R.BM25):
    def __init__(self, *a, df_stop=False, fw=False, **k):
        super().__init__(*a, **k)
        self.df_stop, self.fw = df_stop, fw
        df = collections.Counter(t for tf in self.tf for t in tf)
        self.N = len(self.chunks)
        self.over = {t for t, d in df.items() if d > self.N / 2}  # strict
        self.dropped = {}  # query -> [(term, reason)]

    def terms(self, query):
        base = super().terms(query)  # R1 + concepts + B2 appended
        r1 = set(self.analyzer.query(query))
        keep, drop = [], []
        for t in base:
            if self.df_stop and t in self.over: drop.append((t, "df_stop"))
            elif self.fw and t in FW: drop.append((t, "function_words"))
            else: keep.append(t)
        if not any(t in self.idf for t in keep):
            keep, drop = base, []
        self.dropped[query] = drop
        return keep

chunks = R.load_chunks()
qs = bm.load_jsonl(bm.BENCH_V2)  # DEV ONLY
store = R.load_vectors("granite")
sw = R.DEFAULT
dense = R.Dense(chunks, store, prefix=True, switches=sw)

def build(**kw):
    ix = G(chunks, analyzer=R.Analyzer(sw), **kw)
    return ix, R.Fused(ix, dense)

cfgs = {"base": {}, "df_stop": {"df_stop": True}, "function_words": {"fw": True}, "both": {"df_stop": True, "fw": True}}
res = {}
for n, kw in cfgs.items():
    ix, fused = build(**kw)
    res[n] = {"ix": ix, "fused": bm.run(fused.search, qs), "bm25": bm.run(ix.search, qs)}

print(f"dev questions {len(qs)}; chunks N={res['base']['ix'].N}; N/2={res['base']['ix'].N/2}")
print("df_stop tokens with df > N/2:")
df = collections.Counter(t for tf in res["base"]["ix"].tf for t in tf)
for t in sorted(res["base"]["ix"].over, key=lambda t: -df[t]): print(f"  {t!r} df={df[t]}")
print(f"function_words list ({len(FW)} unique):", " ".join(sorted(FW)))

rk = lambda r: r.get("evidence_rank") or 99
def cmp(b, c):
    bb = {r["id"]: r for r in b["rows"]}
    better = worse = 0; w = []; guard = []; aff = 0
    for r in c["rows"]:
        if "evidence_rr" not in r: continue
        x, y = rk(bb[r["id"]]), rk(r)
        if y < x: better += 1
        if y > x:
            worse += 1; w.append((r["id"], x, y))
            if x <= 6: guard.append(r["id"])
    return better, worse, w, guard

def aff_set(name):
    b = res["base"]["ix"]; c = res[name]["ix"]
    return {q["id"] for q in qs if b.terms(q["question"]) != c.terms(q["question"])}

for lane in ("fused", "bm25"):
    print(f"\n=== {lane} lane ===")
    b = res["base"][lane]
    print(f"{'config':16} {'EvMRR':>7} {'MRR':>7} {'affected':>8} {'better':>6} {'worse':>5}")
    print(f"{'base':16} {b['overall']['EvidenceMRR']:7.4f} {b['overall']['MRR']:7.4f} {'-':>8} {'-':>6} {'-':>5}")
    for n in ("df_stop", "function_words", "both"):
        c = res[n][lane]; bt, ws, w, g = cmp(b, c)
        print(f"{n:16} {c['overall']['EvidenceMRR']:7.4f} {c['overall']['MRR']:7.4f} {len(aff_set(n)):8d} {bt:6d} {ws:5d}")
        print(f"   worse ids (base->new evidence rank): {w}")
        print(f"   dev guard (base rank<=6 gets worse): {'VIOLATED ' + str(g) if g else 'holds (0 questions)'}")

print("\n=== per dropped term: dev questions it was dropped from ===")
for n in ("df_stop", "function_words", "both"):
    cnt = collections.Counter()
    ix = res[n]["ix"]
    for q in qs: ix.terms(q["question"])
    for qq, d in ix.dropped.items():
        for t in {t for t, _ in d}: cnt[t] += 1
    print(n, dict(cnt.most_common()))
