import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import pytest
from voice_agent.repository import BookingStore,AuditStore
from voice_agent.workflow import VoiceWorkflow
from voice_agent.demo import SCENARIOS,EXTRA

@pytest.fixture
def env(tmp_path):
    booking=BookingStore("local",tmp_path/"db.sqlite");booking.initialize()
    audit=AuditStore("local",tmp_path/"audit.json")
    return booking,audit,VoiceWorkflow(booking,audit,"mock")

@pytest.mark.parametrize("case",SCENARIOS+EXTRA,ids=[s["name"] for s in SCENARIOS+EXTRA])
def test_scenarios(env,case):
    b,a,w=env
    before=b.schedule()
    r=w.run(b.date+"-"+case["visit"],case["key"],case["reply"],"test-event")
    d=r["decision"]
    assert d["action"]==case["expected"]
    assert b.response("test-event") is not None
    assert r["audit_saved"]
    assert len(b.schedule())==len({(x["technician_id"],x["slot"]) for x in b.schedule()})
    if case["id"]<=8:
        assert d["handoff"]
        assert len(a.handoffs())==1
        assert {(x["visit_id"],x["technician_id"],x["slot"]) for x in before}=={(x["visit_id"],x["technician_id"],x["slot"]) for x in b.schedule()}
    if case["id"]==5: assert "16:00" in d["alternatives"]
    if case["id"]==7: assert r["faq_answer"]["found"] is False
    if case["id"]==8:
        again=w.run(b.date+"-"+case["visit"],"1","Hello","second")
        assert again["decision"]["action"]=="suppressed"
    if case["id"]==10:
        assert d["waitlist_allocation"] and d["waitlist_allocation"]["slot"]=="09:00"
        assert len([x for x in b.waitlist() if x["status"]=="allocated"])==1
    if case["id"]==11: assert d["slot"]=="16:00"

def test_seed_and_unique_constraint(env):
    b,_,_=env
    assert len(b.schedule())==10 and len(b.waitlist())==4
    with pytest.raises(Exception):
        with b.transaction() as db:
            b.execute(db,"UPDATE final_schedule SET technician_id=?,slot=? WHERE visit_id=?",("T01","09:00",b.date+"-V02"))
    assert len(b.schedule())==10

def test_idempotent_cancel(env):
    b,a,w=env
    first=w.run(b.date+"-V01","2","","cancel-id")
    second=w.run(b.date+"-V01","2","","cancel-id")
    assert first["decision"]==second["decision"]
    assert len([x for x in b.waitlist() if x["status"]=="allocated"])==1
    with pytest.raises(ValueError):
        w.run(b.date+"-V02","2","","cancel-id")

def test_concurrent_reschedule_no_double_booking(env):
    b,a,w=env
    # Two slots remain at 16:00; three concurrent requests compete for them.
    def run(i):
        return w.run(b.date+f"-V{i:02}","3","Problem: fridge; landmark: gate; slot: 16:00",f"concurrent-{i}")["decision"]["action"]
    with ThreadPoolExecutor(max_workers=3) as pool:
        results=list(pool.map(run,[1,2,3]))
    assert results.count("rescheduled")==2 and results.count("slot_full")==1
    keys=[(x["technician_id"],x["slot"]) for x in b.schedule()]
    assert len(keys)==len(set(keys))

def test_known_rag_price_and_bilingual(env):
    b,a,w=env
    r=w.run(b.date+"-V01","1","Problem: fridge; landmark: gate; slot: 09:00; What is the visit fee?")
    assert r["faq_answer"]["source"]=="F01"
    assert "₹199" in r["faq_answer"]["answer"]
    assert r["decision"]["action"]=="confirmed"

def test_model_failure_keeps_booking(env,monkeypatch):
    b,a,w=env
    def fail(*args): raise TimeoutError("mock timeout")
    monkeypatch.setattr("voice_agent.workflow.extract",fail)
    r=w.run(b.date+"-V01","1","Problem: fridge; landmark: gate; slot: 09:00")
    assert r["decision"]["action"]=="model_error"
    assert len(b.schedule())==10

def test_mongo_failure_replay(env,monkeypatch):
    b,a,w=env
    original=a.save
    monkeypatch.setattr(a,"save",lambda doc: (_ for _ in ()).throw(RuntimeError("mock DB unavailable")))
    r=w.run(b.date+"-V01","2","","audit-retry")
    assert r["audit_saved"] is False and r["decision"]["action"]=="cancelled"
    monkeypatch.setattr(a,"save",original)
    again=w.run(b.date+"-V01","2","","audit-retry")
    assert again["audit_saved"] and again["decision"]==r["decision"]
    assert len([x for x in b.waitlist() if x["status"]=="allocated"])==1

def test_api(tmp_path,monkeypatch):
    import voice_agent.web as web
    from fastapi.testclient import TestClient
    b=BookingStore("local",tmp_path/"web.sqlite");a=AuditStore("local",tmp_path/"audit.json")
    monkeypatch.setattr(web,"BookingStore",lambda *args,**kwargs: BookingStore(*args,**kwargs) if args else b)
    monkeypatch.setattr(web,"AuditStore",lambda *args,**kwargs: AuditStore(*args,**kwargs) if args else a)
    with TestClient(web.app) as client:
        assert client.get("/").status_code==200
        assert len(client.get("/api/state").json()["schedule"])==10
        r=client.post("/api/cases/7").json()
        assert r["passed"] and r["result"]["decision"]["handoff"]
        assert client.post("/api/call",json={"visit_id":"not-real","key":"1","reply":""}).status_code==400
        response=client.post("/api/call",json={"visit_id":b.date+"-V01","key":"2","reply":""})
        assert response.status_code==200 and response.json()["result"]["decision"]["action"]=="cancelled"
