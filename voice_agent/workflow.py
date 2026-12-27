"""Three nodes with conditional routing + human handoff using LangGraph."""
import os
from typing import TypedDict, NotRequired
from uuid import uuid4
from .extraction import extract, extract_mock
from .rag import retrieve

class AgentState(TypedDict):
    event_id: str
    visit_id: str
    key: str
    reply: str
    transcript: list
    route: NotRequired[str]
    details: NotRequired[dict]
    extraction_source: NotRequired[str]
    extraction_error: NotRequired[str]
    faq_answer: NotRequired[dict | None]
    decision: NotRequired[dict]

class VoiceWorkflow:
    def __init__(self, booking, audit, model_mode=None):
        self.booking=booking
        self.audit=audit
        self.model_mode=model_mode or os.getenv("MODEL_MODE","mock")
        from langgraph.graph import StateGraph, START, END
        graph=StateGraph(AgentState)
        graph.add_node("calling_agent",self.calling)
        graph.add_node("detail_agent",self.detail)
        graph.add_node("decision_agent",self.decision)
        graph.add_node("human_handoff",self.handoff)
        graph.add_edge(START,"calling_agent")
        graph.add_conditional_edges("calling_agent",lambda state:state["route"],{"detail":"detail_agent","decision":"decision_agent"})
        graph.add_edge("detail_agent","decision_agent")
        graph.add_conditional_edges("decision_agent",lambda s:"human" if s["decision"]["handoff"] else "end",{"human":"human_handoff","end":END})
        graph.add_edge("human_handoff",END)
        self.graph=graph.compile()

    def calling(self,s):
        visit = next((v for v in self.booking.visits() if v["visit_id"]==s["visit_id"]),None)
        if not visit:
            raise ValueError("Unknown visit for tomorrow")
        choices = {"1":"Thank you for confirming. Please share details.","2":"You selected cancellation.","3":"Let's find a new time. Please share details.","":"No answer recorded; your appointment is held for now."}
        response=choices.get(s["key"],"Invalid key. Press 1, 2 or 3.")
        prompt="Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule."
        if visit["do_not_call"]:
            response="Call suppressed because customer opted out."
            prompt="[No outbound call initiated]"
        transcript=[*s["transcript"],{"speaker":"agent","message":prompt},{"speaker":"customer","message":s["key"] or "[no answer]"},{"speaker":"agent","message":response}]
        # Even an invalid key/cancel may include opt-out or urgent text. Apply deterministic guards.
        d=extract_mock(s["reply"])
        if s["reply"] and (s["key"] not in ("1","3") or visit["do_not_call"]):
            transcript.append({"speaker":"customer","message":s["reply"]})
        return {"route":"detail" if s["key"] in ("1","3") and not visit["do_not_call"] else "decision","details":d.json(),"transcript":transcript}

    def detail(self,s):
        transcript=[*s["transcript"],{"speaker":"agent","message":"Please tell me the appliance problem, address landmark and preferred exact time (09:00, 11:00, 14:00, 16:00). Hindi or English is fine."},{"speaker":"customer","message":s["reply"] or "[no details]"}]
        try:
            d,source=extract(s["reply"],self.model_mode)
            rag=retrieve(d.question)
            if rag:
                transcript.append({"speaker":"agent","message":rag["answer"]})
            return {"details":d.json(),"extraction_source":source,"faq_answer":rag,"transcript":transcript}
        except Exception as e:
            # No silent fallback masquerading as model success; route to human safely.
            transcript.append({"speaker":"agent","message":"I couldn't extract your details reliably. A human will review."})
            return {"details":extract_mock(s["reply"]).json(),"extraction_error":type(e).__name__,"extraction_source":"model failed; safety guards only","transcript":transcript}

    def decision(self,s):
        result=self.booking.decide(s)
        return {"decision":result,"transcript":[*s["transcript"],{"speaker":"agent","message":result["reason"]}]}
    def handoff(self,s):
        return {"transcript":[*s["transcript"],{"speaker":"system","message":"Queued for human review: "+s["decision"]["action"]}]}

    def run(self,visit_id,key,reply,event_id=None):
        state={"event_id":event_id or str(uuid4()),"visit_id":visit_id,"key":str(key).strip(),"reply":str(reply).strip(),"transcript":[]}
        result=self.graph.invoke(state,config={"run_name":"repair_visit_confirmation","metadata":{"synthetic_data":True,"event_id":state["event_id"]}})
        doc={"_id":result["event_id"],"visit_id":visit_id,"key":result["key"],"transcript":result["transcript"],"extracted_json":result.get("details"),"extraction_source":result.get("extraction_source","calling guard"),"faq_answer":result.get("faq_answer"),"decision":result["decision"],"decision_log":[result["decision"]["action"],result["decision"]["reason"]]}
        try:
            self.audit.save(doc)
            result["audit_saved"]=True
        except Exception as e:
            # PostgreSQL transaction is already committed. Retry the same event id
            # to repair MongoDB without changing schedule a second time.
            result["audit_saved"]=False
            result["audit_error"]=type(e).__name__
        return result
