"""realmail.py CONF [--send]: one test case through the product: page -> preview -> outbox -> sender (deploy/mail.py). The question and the reply are those of the
real host today (accept-20261224d-a, pd-22). Without --send nothing leaves the laptop."""
import json,sys,os,datetime
from pathlib import Path
from unittest import mock
sys.path.insert(0,"C:/data/Dexmart/rag"); os.chdir("C:/data/Dexmart/rag")
from deploy.tests import test_human_mail as T
from deploy import mail
ME="ben.chang@dexmart.com.tw"
rec=next(json.loads(l) for l in open("gpu_job/sys1/demo/accept-20261224d-a/probe.jsonl",encoding="utf-8") if '"pd-22"' in l)
class Engine(T.Engine):
    def ask(self,q,mode=None): return {k:rec["body"][k] for k in ("status","reply","claims","flow","timings","model")}|{"trace":{"route":["dev"]}}
T.Engine=Engine
real=os.open
if os.name=="nt": os.open=lambda p,f,*a,**k: real(p,f|os.O_BINARY,*a,**k); os.chmod=lambda *a,**k: None
conf=mail.load_conf(Path(sys.argv[1])); assert set(conf["allow"])=={ME} and set(conf["to"].values())=={ME}
s=T.Site(accounts=(("ben","staff","L3"),))
now=datetime.datetime.now(datetime.timezone.utc)
s.cfg.mail_config.write_text(json.dumps({"mail":{k:v for k,v in conf.items()}}),"utf-8")
try:
    with mock.patch.object(T.A.worker,"ask",lambda sock,req,timeout=0: {"status":"ok"}|s.pipe.run_request(req)):
        b=s.ask(rec["question"]); print("page:",b["status"],b["ticket_offer"])
        d={"request_id":b["request_id"],"category":b["ticket_offer"] or "engineering","contact_name":"RAG 測試","contact_email":ME,"case_details":{"model":"DEV","alarm":"","symptom":"這是客服系統的測試案件，收到請直接回覆這封信","wiring":""}}
        p=s.c.post("/api/tickets/preview",json=d); print("preview",p.status_code)
        r=s.c.post("/api/tickets",json=d|{"preview":p.json()["preview"]}); print("case",r.status_code)
        waiting=[x for x in s.cfg.outbox.glob("*.json")]; assert len(waiting)==1
        case=json.loads(waiting[0].read_text("utf-8")); m=mail.message(case,conf)
        print("To:",m["To"],"| From:",m["From"],"| Reply-To:",m["Reply-To"],"| Cc/Bcc:",m["Cc"],m["Bcc"],"| Date:",m["Date"]); print("Subject:",m["Subject"]); print(mail.render(case)["text"] if isinstance(mail.render(case),dict) else mail.render(case))
        if "--send" in sys.argv:
            print("refused login:",mail.step(conf,mail.secret(conf),s.cfg.outbox)); print("state on the page:",[x["mail"] for x in s.c.get("/api/tickets").json()["items"]]); print("results:",[x.read_text("utf-8") for x in (s.cfg.outbox/"results").glob("*.json")])
finally: s.close()
