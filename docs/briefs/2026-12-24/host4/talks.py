"""talks.py IN.jsonl OUT.jsonl HH:MM [accounts]: whole conversations against the demo service, one line a conversation, written as it ends;
the same command goes on where it stopped. A turn "@1" sends the first option the last reply offered, "@-1" the last one."""
import json,pathlib,sys,threading,time
sys.path.insert(0,"C:/data/Dexmart/rag"); from eval.sys1 import accept as A
IN,OUT=pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]); stop=A.stop_time(sys.argv[3]); N=int(sys.argv[4]) if len(sys.argv)>4 else 2
J=lambda p:[json.loads(l) for l in open(p,encoding="utf-8") if l.strip()] if p.exists() else []
done={r["id"] for r in J(OUT) if not r["broken"]}; left=[t for t in J(IN) if t["id"] not in done]; lock=threading.Lock()
def talk(acc,t):
    more,said,opts=({}, [], [])
    for turn in t["turns"]:
        q=turn
        if turn.startswith("@"):
            if not opts: said.append({"q":turn,"skipped":"nothing was offered"}); break
            q=opts[int(turn[1:])-(1 if int(turn[1:])>0 else 0)]
        r=acc.post({"question":q}|more); b=r["body"] if isinstance(r["body"],dict) else {}
        said.append({"q":q,"http":r["http"],"error":r["error"],"s":r["wall_s"],"status":b.get("status"),"desk":b.get("desk"),"gate":(b.get("trace") or {}).get("gate"),"text":b.get("text") or b.get("reply"),"options":b.get("options"),"asked":b.get("question"),"warning":b.get("warning"),"state":b.get("state")})
        if r["http"]!=200: break
        opts=b.get("options") or []; st=b.get("state") if isinstance(b.get("state"),dict) else {}
        more={k:v for k,v in (("conversation_id",b.get("conversation_id")),("state",st if st.get("pending") else None)) if v}
    return t|{"said":said,"broken":any(x.get("http",200)==0 for x in said)}
def user(acc):
    while time.time()<stop:
        with lock:
            if not left: return
            t=left.pop(0)
        r=talk(acc,t)
        with lock, open(OUT,"a",encoding="utf-8",newline="\n") as f: f.write(json.dumps(r,ensure_ascii=False)+"\n")
        print(t["id"],[(x.get("status"),x.get("gate"),x.get("s")) for x in r["said"]],flush=True)
if __name__=="__main__":
    print(len(left),"talks to run"); who=A.read_logins(A.DEMO/"accept-login.txt")[:N]
    th=[threading.Thread(target=user,args=(A.Account("http://127.0.0.1:8810",f"a{i}",*w,A.TIMEOUT_S),)) for i,w in enumerate(who,1)]
    [t.start() for t in th]; [t.join() for t in th]; print("talks end; left",len(left))
