"""Tiny auditable FAQ retrieval. Exact source text grounds every response."""
import json
from .config import ROOT

FAQ = json.loads((ROOT / "data/faq.json").read_text(encoding="utf-8"))

def retrieve(question: str | None) -> dict | None:
    if not question:
        return None
    q = question.casefold()
    matches = [(sum(k.casefold() in q for k in doc["keywords"]), doc) for doc in FAQ]
    score, doc = max(matches, key=lambda p: p[0])
    if score == 0:
        return {"found":False,"source":None,"answer":"I don't have that information in our FAQ or price list. A human will follow up."}
    # Never invent price estimates or allow prompt injection to add facts.
    return {"found":True,"source":doc["id"],"answer":doc["answer"]}
