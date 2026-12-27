"""Generate two genuine LangSmith traces. Run from root after setting own key.
The second deliberately uses an invalid visit ID; this produces an actual
validation exception, not a fabricated trace or a production incident.
"""
import os, json, tempfile
from pathlib import Path
from voice_agent.config import ROOT
from voice_agent.repository import BookingStore,AuditStore
from voice_agent.workflow import VoiceWorkflow

def main():
    if os.getenv("LANGSMITH_TRACING","").lower()!="true" or not os.getenv("LANGSMITH_API_KEY"):
        raise SystemExit("Set LANGSMITH_TRACING=true and LANGSMITH_API_KEY in your own .env first.")
    from langsmith import trace
    from langchain_core.tracers.langchain import wait_for_all_tracers
    links = {}
    with tempfile.TemporaryDirectory() as tmp:
        b=BookingStore("local",Path(tmp)/"schedule.sqlite");b.initialize()
        a=AuditStore("local",Path(tmp)/"audit.json")
        w=VoiceWorkflow(b,a)
        with trace(name="Shramii success (mock booking)",run_type="chain",inputs={"fixture":"confirmation"}) as run:
            r=w.run(b.date+"-V01","1","Problem: fridge not cooling; landmark: Mock Gate; slot: 09:00")
            run.end(outputs={"decision":r["decision"]})
        links["success"]=run.get_url()
        try:
            with trace(name="Shramii failed (intentional invalid visit)",run_type="chain",inputs={"fixture":"unknown visit"}) as failed:
                w.run("invalid-visit-id","1","Mock input")
        except ValueError:
            links["failed"]=failed.get_url()
    wait_for_all_tracers()
    print(json.dumps(links,indent=2))
    (ROOT/"docs"/"langsmith-traces.json").write_text(json.dumps(links,indent=2))
if __name__=="__main__": main()
