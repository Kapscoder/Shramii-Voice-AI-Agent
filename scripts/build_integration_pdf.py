"""Rebuild the one-page integration diagram using ReportLab."""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import landscape,A4
from reportlab.lib.utils import simpleSplit
root=Path(__file__).resolve().parents[1]
W,H=landscape(A4)
c=canvas.Canvas(str(root/"docs/integration-design.pdf"),pagesize=(W,H))
c.setTitle("RepairCall | Integration Design")
c.setFillColor(HexColor("#0B1424"));c.rect(0,0,W,H,fill=1,stroke=0)
def txt(x,y,t,size=12,color="#E8F1FB",font="Helvetica"):
 c.setFillColor(HexColor(color));c.setFont(font,size);c.drawString(x,y,t)
def box(x,y,w,h,title,lines,accent="#33516C"):
 c.setStrokeColor(HexColor(accent));c.setFillColor(HexColor("#15243A"));c.roundRect(x,y,w,h,9,fill=1,stroke=1)
 txt(x+12,y+h-20,title,12,"#6DE0C9","Helvetica-Bold")
 yy=y+h-36
 for line in lines:
  for part in simpleSplit(line,"Helvetica",9,w-24):
   txt(x+12,yy,part,9);yy-=12
def arrow(x1,y1,x2,y2):
 c.setStrokeColor(HexColor("#6DE0C9"));c.setLineWidth(1.7);c.line(x1,y1,x2,y2)
 if x1<x2: c.line(x2,y2,x2-6,y2+3);c.line(x2,y2,x2-6,y2-3)
 elif y1>y2: c.line(x2,y2,x2-3,y2+6);c.line(x2,y2,x2+3,y2+6)
txt(30,H-42,"RepairCall | Booking platform integration",24,"#E8F1FB","Helvetica-Bold")
txt(30,H-64,"Proposed production integration (not implemented telephony)  •  Synthetic local demo only",11,"#9EAFCA")
box(30,H-183,235,90,"1. Existing booking platform",["GET /visits?date=tomorrow","POST /call-jobs (visit_id, event_id)","Queue mock call or approved phone provider"])
box(303,H-183,235,90,"2. Webhook / API",["POST /call-events: signed callback","Check event_id, visit_id and key/text","Verify signature, consent, retry safely"])
box(576,H-183,235,90,"3. Agent workflow",["Calling → Detail (LLM + FAQ)","Decision → conditional human review","Validate exact slot, safety and opt-out"])
arrow(265,H-138,303,H-138);arrow(538,H-138,576,H-138)
box(30,H-327,235,110,"PostgreSQL: booking truth",["customers, technicians, visits, waiting_list","final_schedule, call_responses","UNIQUE(technician, date, slot)","Atomic transaction + event ID"],"#417E7C")
box(303,H-327,235,110,"MongoDB: conversation audit",["calls: event_id, transcript, extracted JSON","decision log + human handoff flag","Upsert by event ID; index handoff flag"],"#417E7C")
box(576,H-327,235,110,"Human review + notification",["Uncertain / urgent / unknown FAQ / invalid key","Operator reviews existing appointment.","Opt-out prevents later automated calls."],"#D3A74E")
arrow(695,H-183,695,H-217);arrow(576,H-271,538,H-271);arrow(303,H-271,265,H-271)
txt(30,H-364,"Failure handling and safeguards",15,"#6DE0C9","Helvetica-Bold")
box(30,H-462,252,82,"Webhook / model failure",["Duplicate event: return original result.","Timeout / malformed JSON: hold slot, handoff."])
box(295,H-462,252,82,"DB failure",["Postgres failure: rollback, retry event.","Mongo after commit: replay same ID; outbox in production."])
box(560,H-462,251,82,"Privacy / availability",["No real calls in simulation. Signed webhooks + TLS + access control in production.","No guessed prices or slots."])
txt(30,30,"Boundaries: fixed windows; no STT/TTS or real telephony. This diagram proposes API/webhook integration; local demo simulates input.",9,"#9EAFCA")
c.save()
