"""F1 replay on recorded pre1 dev outputs (CPU, no model). Uses eval/diag_pre1/crosstab.json (judges, controller
choice) and gpu_job/pre1/out/**/matrix.jsonl (fact.trace gate/status). A row flips under F1 when
(a) server: trace gate == protocol and trace status == abstain  -> fact stays abstain, or
(b) flow: fact status abstain and controller chose ask_product -> stays abstain.
Controller choices are the recorded ones; after (a) the controller would see abstain, not clarify (needs GPU)."""
import glob, json
rows = json.load(open("eval/diag_pre1/crosstab.json"))
trace = {}
for f in glob.glob("gpu_job/pre1/out/**/matrix.jsonl", recursive=True):
    for line in open(f):
        d = json.loads(line)
        t = (d.get("fact") or {}).get("trace") or {}
        if t:
            trace[d["id"]] = t
flips = []
for r in rows:
    t = trace.get(r["id"], {})
    a = t.get("gate") == "protocol" and t.get("status") == "abstain" and r["fact_status"] == "clarify"
    fact_abstain = a or r["fact_status"] == "abstain"
    b = fact_abstain and r["flow"] == "ask_product" and r["status"] == "clarify"
    if a or b:
        flips.append((r["id"], r["set"], "server" if a else "flow", r["status"], "abstain", r["judges"]))
for f in flips:
    print(*f)
print("flips", len(flips), "clarify_ok flipped", sum(1 for f in flips if "clarify_ok" in f[5]))
print("rows", len(rows), "with trace", sum(1 for r in rows if r["id"] in trace))
