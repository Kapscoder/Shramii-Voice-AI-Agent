"""Local-only demo API; real database mode is optional via .env."""
from contextlib import asynccontextmanager
from pathlib import Path
import tempfile
from fastapi import FastAPI,HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from .config import ROOT, store_mode
from .repository import BookingStore, AuditStore
from .workflow import VoiceWorkflow
from .demo import SCENARIOS, EXTRA

@asynccontextmanager
async def lifespan(app):
    b=BookingStore();b.initialize()
    app.state.booking=b
    app.state.audit=AuditStore()
    app.state.workflow=VoiceWorkflow(b,app.state.audit)
    yield
app=FastAPI(title="RepairCall | Voice AI Agent",lifespan=lifespan)

class CallInput(BaseModel):
    visit_id: str = Field(min_length=1,max_length=80)
    key: str = Field(default="",max_length=12)
    reply: str = Field(default="",max_length=2000)
    event_id: str | None = Field(default=None,min_length=1,max_length=80)

@app.get("/")
def index():
    return FileResponse(ROOT/"static/index.html")
@app.get("/api/state")
def state():
    b=app.state.booking
    return {"date":b.date,"storage":b.mode,"model":app.state.workflow.model_mode,"visits":b.visits(),"schedule":b.schedule(),"waitlist":b.waitlist(),"handoffs":app.state.audit.handoffs()}
@app.get("/api/cases")
def cases():
    return SCENARIOS+EXTRA
@app.post("/api/call")
def call(inp:CallInput):
    try:
        result=app.state.workflow.run(inp.visit_id,inp.key,inp.reply,inp.event_id)
        return {"result":result,"state":state()}
    except ValueError as e:
        raise HTTPException(400,str(e)) from e

@app.post("/api/cases/{case_id}")
def case(case_id:int):
    c=next((x for x in SCENARIOS+EXTRA if x["id"]==case_id),None)
    if not c: raise HTTPException(404,"Unknown case")
    # Every fixture runs independently, never modifies your real database.
    with tempfile.TemporaryDirectory() as folder:
        b=BookingStore("local",Path(folder)/"db.sqlite");b.initialize()
        a=AuditStore("local",Path(folder)/"audit.json")
        workflow=VoiceWorkflow(b,a,"mock")
        result=workflow.run(b.date+"-"+c["visit"],c["key"],c["reply"])
        return {"result":result,"expected":c["expected"],"passed":result["decision"]["action"]==c["expected"],"state":{"date":b.date,"storage":"isolated local test","model":"mock","visits":b.visits(),"schedule":b.schedule(),"waitlist":b.waitlist(),"handoffs":a.handoffs()}}
