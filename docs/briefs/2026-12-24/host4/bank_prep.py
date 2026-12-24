"""in: the bank questions the service did not answer, for the model. two: its wordings as probes. show: counts (answered or not; right or wrong is for the graders)."""
import json,pathlib,sys,collections
T=pathlib.Path("C:/data/tmp/dx/sys1/tmp-pm24"); D=pathlib.Path("C:/data/Dexmart/rag/gpu_job/sys1/demo")
J=lambda p:[json.loads(l) for l in open(p,encoding="utf-8") if l.strip()] if pathlib.Path(p).exists() else []
q={r["id"]:r for r in J(T/"bank-1.jsonl")}; got=lambda d:{r["id"]:r["body"] for r in J(D/d/"four.jsonl") if isinstance(r.get("body"),dict)}
W=lambda p,R:(T/p).write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in R),encoding="utf-8",newline="\n"); one=got("accept-20261224d-b-bank"); no=[i for i,b in one.items() if b.get("status")!="answer"]; c=sys.argv[1]
if c=="in": W("bk-in.jsonl",[{"key":i,"question":q[i]["question"]} for i in no])
if c=="two":
    R=[]
    for r in J(T/"bk-out.jsonl"):
        try: s=json.loads(r["said"])
        except ValueError: continue
        if s["understood"] and s["question"].strip(): R.append({**{k:q[r["key"]][k] for k in("id","after","kind","expect")},"question":s["question"]})
    W("bank-2.jsonl",R)
if c=="show":
    two=got("accept-20261224d-b-bank-rw"); print("asked",len(one),"answered",len(one)-len(no),"| not answered",len(no),collections.Counter(one[i].get("desk") for i in no),"| reworded and asked",len(two),"now answered",sum(b.get("status")=="answer" for b in two.values()))
