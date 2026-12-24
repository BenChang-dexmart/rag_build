"""in: the questions for the model (the 40 everyday ones, and the ones the host has not answered so far). one, two: the model's wordings as probes. show: what became answered."""
import json,pathlib,sys
T=pathlib.Path("C:/data/tmp/dx/sys1/tmp-pm24"); D=pathlib.Path("C:/data/Dexmart/rag/gpu_job/sys1/demo"); O="accept-20261224d-b-way"
J=lambda p:[json.loads(l) for l in open(p,encoding="utf-8") if l.strip()] if pathlib.Path(p).exists() else []
W=lambda p,R:(T/p).write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in R),encoding="utf-8",newline="\n")
way={r["id"]:r for r in J(T/"talkway.jsonl")}; miss={r["id"]:r for r in J(T/"unanswered.jsonl")}; got=lambda d:{r["id"]:r["body"] for r in J(D/d/"probe.jsonl") if isinstance(r.get("body"),dict)}
no=lambda b:b is None or b.get("status")!="answer"; cmd=sys.argv[1]
if cmd=="in": W("rw-in.jsonl",[{"key":r["id"],"question":r["question"]} for r in [*way.values(),*miss.values()]])
else:
    said={}
    for r in J(T/"rw-out.jsonl"):
        try: said[r["key"]]=json.loads(r["said"])
        except ValueError: pass
    q={**miss,**way}; first,one=got(O),got(O+"-rw")
    P=lambda i,t:{"id":i,"question":t,"after":None,"kind":q[i].get("kind"),"expect":q[i].get("expect")}
    if cmd=="one": W("rw-one.jsonl",[P(i,s["question"]) for i,s in said.items() if i in q and s["understood"] and s["question"].strip()]) # answered ones too: does the wording harm?
    if cmd=="two": W("rw-two.jsonl",[P(i,s["other"]) for i,s in said.items() if i in q and s["understood"] and s["other"].strip() and no(one.get(i))])
    if cmd=="show":
        two=got(O+"-rw2"); R=lambda i:"answer" if not no(one.get(i)) or not no(two.get(i)) else "no"
        n=[i for i in way if i in first]; print("everyday questions",len(n),"answered as asked",sum(not no(first[i]) for i in n),"| in the model's words",sum(R(i)=="answer" for i in n),"| either",sum(not no(first[i]) or R(i)=="answer" for i in n))
        m=[i for i in miss]; print("unanswered so far",len(m),"now answered",sum(R(i)=="answer" for i in m),"not understood",sum(not said.get(i,{}).get("understood",True) for i in m))
