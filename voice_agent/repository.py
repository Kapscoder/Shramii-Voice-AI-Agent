"""Relational scheduling + document audit storage. SQL is the source of truth."""
import os, json, sqlite3, threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from .config import ROOT, SLOTS, TECHS, tomorrow, store_mode

def jsonstr(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)

class BookingStore:
    def __init__(self, mode=None, path=None, date=None):
        self.mode = mode or store_mode()
        self.date = date or tomorrow()
        if self.mode not in ("local","db"):
            raise ValueError("STORE_MODE must be local or db")
        self.path = Path(path or ROOT / ".runtime" / "bookings.sqlite3")
        if self.mode == "local":
            self.path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def transaction(self):
        if self.mode == "db":
            import psycopg
            from psycopg.rows import dict_row
            db = psycopg.connect(os.getenv("DATABASE_URL", "postgresql://voice:voice_local_only@127.0.0.1:54329/voice"), row_factory=dict_row, connect_timeout=5)
        else:
            db = sqlite3.connect(self.path, timeout=15)
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
        try:
            if self.mode == "db":
                # All cooperating writers lock the same date before reading or changing slots.
                self.execute(db,"SELECT pg_advisory_xact_lock(hashtext(?))", (self.date,))
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def execute(self,db,sql,args=()):
        return db.execute(sql.replace("?", "%s") if self.mode == "db" else sql, args)
    def rows(self,db,sql,args=()):
        return [dict(r) for r in self.execute(db,sql,args).fetchall()]
    def one(self,db,sql,args=()):
        row = self.execute(db,sql,args).fetchone()
        return dict(row) if row is not None else None

    def initialize(self):
        with self.transaction() as db:
            for statement in (ROOT/"data/schema.sql").read_text().split(";"):
                if statement.strip():
                    self.execute(db,statement)
            if self.one(db,"SELECT visit_id FROM visits WHERE visit_date=? LIMIT 1",(self.date,)):
                return
            names = ["Aarav","Meera","Kabir","Isha","Rohan","Anaya","Dev","Tara","Vihaan","Sana","Nisha","Arjun","Diya","Om"]
            for i,name in enumerate(names,1):
                self.execute(db,"INSERT INTO customers(customer_id,name,landmark) VALUES(?,?,?) ON CONFLICT(customer_id) DO NOTHING",(f"C{i:02}",name,f"Mock Landmark {i}"))
            for i,name in enumerate(["Technician A","Technician B","Technician C"],1):
                self.execute(db,"INSERT INTO technicians VALUES(?,?) ON CONFLICT(technician_id) DO NOTHING",(f"T{i:02}",name))
            for i in range(10):
                vi = f"{self.date}-V{i+1:02}"
                self.execute(db,"INSERT INTO visits VALUES(?,?,?,?,?,?)",(vi,f"C{i+1:02}",self.date,"Pending appliance details",f"Mock Landmark {i+1}","pending"))
                self.execute(db,"INSERT INTO final_schedule VALUES(?,?,?,?)",(vi,TECHS[i%3],self.date,SLOTS[i//3]))
            for j in range(4):
                self.execute(db,"INSERT INTO waiting_list VALUES(?,?,?,?,?,?,?)",(f"{self.date}-W{j+1:02}",f"C{j+11:02}",self.date,SLOTS[j],j+1,["Fridge not cooling","Washer leaking","Microwave not heating","AC issue"][j],"waiting"))

    def visits(self):
        with self.transaction() as db:
            return self.rows(db,"SELECT v.visit_id,c.name,c.do_not_call,v.status,v.problem,v.landmark,s.slot,s.technician_id FROM visits v JOIN customers c ON v.customer_id=c.customer_id LEFT JOIN final_schedule s ON v.visit_id=s.visit_id WHERE v.visit_date=? ORDER BY v.visit_id",(self.date,))
    def schedule(self):
        with self.transaction() as db:
            return self.rows(db,"SELECT s.technician_id,t.name AS technician,s.slot,v.visit_id,c.name AS customer,v.status,v.problem FROM final_schedule s JOIN visits v ON v.visit_id=s.visit_id JOIN customers c ON c.customer_id=v.customer_id JOIN technicians t ON t.technician_id=s.technician_id WHERE s.visit_date=? ORDER BY s.technician_id,s.slot",(self.date,))
    def waitlist(self):
        with self.transaction() as db:
            return self.rows(db,"SELECT w.wait_id,c.name AS customer,w.preferred_slot,w.priority,w.status FROM waiting_list w JOIN customers c ON w.customer_id=c.customer_id WHERE w.visit_date=? ORDER BY w.priority",(self.date,))

    def _fill_freed(self,db,tech,slot):
        # Oldest eligible person preferring this slot; never auto-call opt-outs.
        w = self.one(db,"SELECT w.wait_id,w.customer_id,w.problem,c.landmark FROM waiting_list w JOIN customers c ON c.customer_id=w.customer_id WHERE w.visit_date=? AND w.status='waiting' AND w.preferred_slot IN (?, 'any') AND c.do_not_call=0 ORDER BY w.priority,w.wait_id LIMIT 1",(self.date,slot))
        if not w:
            return None
        visit_id = w["wait_id"].replace("-W","-A")
        self.execute(db,"INSERT INTO visits VALUES(?,?,?,?,?,?)",(visit_id,w["customer_id"],self.date,w["problem"],w["landmark"],"pending"))
        self.execute(db,"INSERT INTO final_schedule VALUES(?,?,?,?)",(visit_id,tech,self.date,slot))
        self.execute(db,"UPDATE waiting_list SET status='allocated' WHERE wait_id=?",(w["wait_id"],))
        return {"visit_id":visit_id,"technician_id":tech,"slot":slot,"note":"Allocated from waitlist, awaiting confirmation"}

    def decide(self,state):
        """Atomic, idempotent decision. Uncertain input cannot free a slot."""
        with self.transaction() as db:
            old = self.one(db,"SELECT result_json,visit_id,key_pressed,raw_reply FROM call_responses WHERE event_id=?",(state["event_id"],))
            if old:
                if (old["visit_id"],old["key_pressed"],old["raw_reply"]) != (state["visit_id"],state["key"], state["reply"]):
                    raise ValueError("Event ID already used for different input")
                return json.loads(old["result_json"])
            visit = self.one(db,"SELECT v.*,c.do_not_call,s.technician_id,s.slot FROM visits v JOIN customers c ON v.customer_id=c.customer_id LEFT JOIN final_schedule s ON v.visit_id=s.visit_id WHERE v.visit_id=? AND v.visit_date=?",(state["visit_id"],self.date))
            if not visit:
                raise ValueError("Unknown visit for tomorrow")
            d = state.get("details",{})
            rag = state.get("faq_answer")
            key = state["key"]
            result = {"action":"","reason":"","handoff":False,"visit_id":visit["visit_id"],"slot":visit["slot"],"technician_id":visit["technician_id"],"waitlist_allocation":None,"alternatives":[]}
            def set_result(action,reason,handoff=False):
                result.update(action=action,reason=reason,handoff=handoff)
            def hold(action,reason):
                set_result(action,reason,True)
                if visit["status"] != "cancelled":
                    self.execute(db,"UPDATE visits SET status='human' WHERE visit_id=?",(visit["visit_id"],))
            if visit["do_not_call"]:
                set_result("suppressed","Customer opted out; no future calls. Existing booking unchanged.",True)
            elif d.get("intent")=="do_not_call":
                self.execute(db,"UPDATE customers SET do_not_call=1 WHERE customer_id=?",(visit["customer_id"],))
                hold("do_not_call","Opt-out saved. Do not contact again; human reviews existing booking without automated calling.")
            elif d.get("urgent"):
                hold("urgent_handoff","Possible safety hazard. Stop using appliance if safe; urgent qualified assistance needed.")
            elif visit["status"]=="cancelled" or visit["slot"] is None:
                set_result("closed","Appointment already cancelled or removed; no booking change.",True)
            elif key=="":
                hold("no_answer","No response; retain current slot and queue a retry or human review.")
            elif key not in ("1","2","3"):
                hold("invalid_key","Invalid key; explain 1/2/3 and route to human if input remains invalid.")
            elif state.get("extraction_error"):
                hold("model_error","Detail extraction failed; keep booking unchanged and ask a human to review.")
            elif key=="2" or d.get("intent")=="cancel":
                self.execute(db,"DELETE FROM final_schedule WHERE visit_id=?",(visit["visit_id"],))
                self.execute(db,"UPDATE visits SET status='cancelled' WHERE visit_id=?",(visit["visit_id"],))
                set_result("cancelled","Explicit cancellation; released existing slot.")
                result["waitlist_allocation"] = self._fill_freed(db,visit["technician_id"],visit["slot"])
                result["slot"] = result["technician_id"] = None
            elif d.get("intent")=="unavailable":
                hold("conflicting_response","Confirmation contradicted by customer; clarify cancellation or reschedule before freeing slot.")
            elif rag and not rag["found"]:
                hold("faq_handoff","Question not answered by verified FAQ; human must respond. Existing slot retained.")
            elif d.get("ambiguous"):
                hold("ambiguous","Preferred time is unclear; clarify an exact slot before changing booking.")
            elif not d.get("problem") or not d.get("landmark") or not d.get("preferred_slot"):
                hold("missing_details","Appliance problem, landmark or exact preferred slot missing; clarify with human.")
            else:
                target = d["preferred_slot"]
                # Validate against finite allowed slots independently of model output.
                if target not in SLOTS:
                    hold("ambiguous","Requested time does not match an available fixed slot.")
                elif target == visit["slot"]:
                    self.execute(db,"UPDATE visits SET problem=?,landmark=?,status='confirmed' WHERE visit_id=?",(d["problem"],d["landmark"],visit["visit_id"]))
                    set_result("confirmed","Confirmed the existing technician and time slot with details.")
                else:
                    used = {r["technician_id"] for r in self.rows(db,"SELECT technician_id FROM final_schedule WHERE visit_date=? AND slot=?",(self.date,target))}
                    free = [t for t in [visit["technician_id"],*TECHS] if t not in used]
                    if not free:
                        result["alternatives"] = [s for s in SLOTS if self.one(db,"SELECT COUNT(*) AS n FROM final_schedule WHERE visit_date=? AND slot=?",(self.date,s))["n"]<len(TECHS)]
                        hold("slot_full","Requested slot is fully booked; original booking retained. Offer alternatives.")
                    elif key != "3" and d.get("intent") != "reschedule":
                        hold("slot_change_unconfirmed","Requested time differs from confirmed slot; confirm rescheduling before moving the booking.")
                    else:
                        # Unique index protects even if an outside writer ignores advisory lock.
                        self.execute(db,"UPDATE final_schedule SET technician_id=?,slot=? WHERE visit_id=?",(free[0],target,visit["visit_id"]))
                        self.execute(db,"UPDATE visits SET problem=?,landmark=?,status='rescheduled' WHERE visit_id=?",(d["problem"],d["landmark"],visit["visit_id"]))
                        result.update(slot=target,technician_id=free[0])
                        set_result("rescheduled","New slot secured atomically; old slot released.")
                        result["waitlist_allocation"]=self._fill_freed(db,visit["technician_id"],visit["slot"])
            # Logs persist atomically with the scheduling decision.
            self.execute(db,"INSERT INTO call_responses VALUES(?,?,?,?,?,?)",(state["event_id"],visit["visit_id"],key,state["reply"],jsonstr(result),datetime.now(timezone.utc).isoformat()))
            return result

    def response(self,event_id):
        with self.transaction() as db:
            return self.one(db,"SELECT * FROM call_responses WHERE event_id=?",(event_id,))

class AuditStore:
    def __init__(self,mode=None,path=None):
        self.mode=mode or store_mode()
        self.path=Path(path or ROOT/".runtime"/"transcripts.json")
        self.lock=threading.Lock()
        if self.mode=="local": self.path.parent.mkdir(parents=True,exist_ok=True)
    def save(self,doc):
        if self.mode=="db":
            from pymongo import MongoClient
            with MongoClient(os.getenv("MONGO_URL","mongodb://127.0.0.1:27029"),serverSelectionTimeoutMS=5000) as client:
                client[os.getenv("MONGO_DB","voice_agent")]["calls"].replace_one({"_id":doc["_id"]},doc,upsert=True)
        else:
            with self.lock:
                records=json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
                records[doc["_id"]]=doc
                tmp=self.path.with_suffix(".tmp")
                tmp.write_text(json.dumps(records,indent=2,ensure_ascii=False),encoding="utf-8")
                tmp.replace(self.path)
    def handoffs(self):
        if self.mode=="db":
            from pymongo import MongoClient
            with MongoClient(os.getenv("MONGO_URL","mongodb://127.0.0.1:27029"),serverSelectionTimeoutMS=5000) as client:
                return list(client[os.getenv("MONGO_DB","voice_agent")]["calls"].find({"decision.handoff":True}))
        if not self.path.exists(): return []
        return [x for x in json.loads(self.path.read_text(encoding="utf-8")).values() if x["decision"]["handoff"]]
