"""Generate and independently verify genuine successful and failed LangSmith traces.
All booking fixtures are synthetic and isolated from the hosted booking database.
"""
import os, json, tempfile, time
from pathlib import Path
from voice_agent.config import ROOT
from voice_agent.repository import BookingStore, AuditStore
from voice_agent.workflow import VoiceWorkflow


def main():
    if os.getenv("LANGSMITH_TRACING", "").lower() != "true" or not os.getenv("LANGSMITH_API_KEY"):
        raise SystemExit("Set LANGSMITH_TRACING=true and LANGSMITH_API_KEY in your own .env first.")
    from langsmith import Client, trace
    from langchain_core.tracers.langchain import wait_for_all_tracers
    client = Client()
    project = os.getenv("LANGSMITH_PROJECT", "shramii-voice-agent")
    with tempfile.TemporaryDirectory() as tmp:
        b = BookingStore("local", Path(tmp) / "schedule.sqlite"); b.initialize()
        a = AuditStore("local", Path(tmp) / "audit.json")
        w = VoiceWorkflow(b, a)
        with trace(name="Shramii success (synthetic booking)", run_type="chain", inputs={"fixture":"confirmation"}, project_name=project, client=client) as run:
            r = w.run(b.date+"-V01", "1", "Problem: fridge not cooling; landmark: Mock Gate; slot: 09:00")
            assert r["decision"]["action"] == "confirmed" and r["audit_saved"], "Confirmation did not succeed"
            if w.model_mode == "groq":
                assert r.get("extraction_source") == "LangChain / Groq", "Live model extraction failed"
            run.end(outputs={"decision":r["decision"], "extraction_source":r.get("extraction_source")})
        success_id = run.id
        try:
            with trace(name="Shramii failure (intentional invalid visit)", run_type="chain", inputs={"fixture":"unknown visit"}, project_name=project, client=client) as failed:
                w.run("invalid-visit-id", "1", "Mock input")
        except ValueError:
            failed_id = failed.id
        else:
            raise AssertionError("Invalid visit should raise ValueError")
    wait_for_all_tracers()
    client.flush()
    evidence = {}
    for label, rid in [("success", success_id), ("failed", failed_id)]:
        record = None
        for attempt in range(8):
            try:
                record = client.read_run(rid)
                if record.end_time is not None:
                    break
            except Exception:
                if attempt == 7: raise
            time.sleep(2)
        assert record is not None and record.end_time is not None, "Trace not yet available"
        assert bool(record.error) == (label == "failed"), "Trace status mismatch"
        evidence[label] = {"run_id": str(rid), "url": client.get_run_url(run=record, project_name=project), "verified_status": "error" if record.error else "success"}
    evidence["model_mode"] = w.model_mode
    (ROOT / "docs" / "langsmith-traces.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    print(json.dumps(evidence, indent=2))

if __name__ == "__main__": main()
