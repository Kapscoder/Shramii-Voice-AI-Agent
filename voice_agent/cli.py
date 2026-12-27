import argparse,json, tempfile
from pathlib import Path
from .repository import BookingStore,AuditStore
from .workflow import VoiceWorkflow
from .demo import SCENARIOS,EXTRA

def main():
    p=argparse.ArgumentParser(description="Voice AI repair scheduling simulator")
    p.add_argument("--suite",action="store_true",help="Run eight independent scenario tests using fresh local stores")
    p.add_argument("--scenario",type=int,choices=range(1,12),help="Run one mock scenario against configured store")
    p.add_argument("--schedule",action="store_true")
    p.add_argument("--handoffs",action="store_true")
    args=p.parse_args()
    if args.suite:
        results=[]
        for s in SCENARIOS+EXTRA:
            with tempfile.TemporaryDirectory() as tmp:
                b=BookingStore("local",Path(tmp)/"db.sqlite");b.initialize()
                a=AuditStore("local",Path(tmp)/"audit.json")
                r=VoiceWorkflow(b,a,"mock").run(b.date+"-"+s["visit"],s["key"],s["reply"])
                results.append({"case":s["id"],"name":s["name"],"expected":s["expected"],"actual":r["decision"]["action"],"pass":r["decision"]["action"]==s["expected"],"reason":r["decision"]["reason"]})
        print(json.dumps(results,indent=2,ensure_ascii=False))
        if not all(r["pass"] for r in results): raise SystemExit(1)
        return
    b=BookingStore();b.initialize();a=AuditStore()
    if args.schedule: print(json.dumps(b.schedule(),indent=2,ensure_ascii=False));return
    if args.handoffs: print(json.dumps(a.handoffs(),indent=2,ensure_ascii=False));return
    s=next(x for x in SCENARIOS+EXTRA if x["id"]==(args.scenario or 9))
    r=VoiceWorkflow(b,a).run(b.date+"-"+s["visit"],s["key"],s["reply"])
    print(json.dumps(r,indent=2,ensure_ascii=False))
if __name__=="__main__":main()
