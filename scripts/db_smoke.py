"""Real database smoke test against the fictional demo database.
Requires Docker Compose and STORE_MODE=db. No reset/deletion of existing records.
"""
import os,uuid,json
from voice_agent.repository import BookingStore, AuditStore
from voice_agent.workflow import VoiceWorkflow
from voice_agent.demo import SCENARIOS
if os.getenv("STORE_MODE","local")!="db":
    raise SystemExit("Set STORE_MODE=db in your .env and start docker compose first.")
# Use only the fresh fictional demo database, never a production server.
print("Run on a fresh local mock database for reproducible results.")
b=BookingStore("db"); b.initialize()
a=AuditStore("db")
w=VoiceWorkflow(b,a,"mock")
r=w.run(b.date+"-V07","1","How much will the repair cost?",event_id="smoke-"+str(uuid.uuid4()))
assert r["audit_saved"],r.get("audit_error")
assert r["decision"]["action"]=="faq_handoff"
assert any(d["_id"]==r["event_id"] for d in a.handoffs())
print("PostgreSQL and MongoDB smoke passed:",r["event_id"])
print(json.dumps(b.schedule(),indent=2))
