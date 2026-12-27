# Verification status
- Real LangGraph 1.3.6 executed locally with deterministic mock extractor: 11/11 fixture scenarios passed (8 mandatory + 3 bonus).
- Pytest: 18 passed, including concurrency, uniqueness against SQLite, idempotency, error paths, API routes and RAG, verified by actual test output.
- Local FastAPI/uvicorn started and returned HTTP 200 for /api/state. A headless browser capture was blocked by the cloud environment's unavailable Chromium binary. Browser UI source and backend API tests included.
- PostgreSQL adapter and uniqueness constraint are implemented; embedded PostgreSQL launch was blocked by the execution environment's Unix socket restriction. Real PostgreSQL/MongoDB integration needs your local Docker Compose smoke test. MongoDB client code supplied; the local JSON document is an actual generated fixture artifact, not a real MongoDB query result.
- LangChain/Groq structured output adapter is implemented; actual external LLM calls require a user-supplied key. LangSmith trace runner requires the user's own account/key. No traces or usage claims are fabricated.
- 10 JSONL pairs validated; integration plan confirmed one PDF page.
`n- Windows Python 3.13.9: all 18 pytest checks passed. Actual local browser loaded and Hindi confirmation UI showed PASS. Local API cancellation case passed; 09:00 waitlist allocation verified. Docker Desktop and CLI not installed on this PC.

- Hosted run: Neon PostgreSQL + MongoDB Atlas, 11 of 11 fixture scenarios passed; eight persisted human handoffs, actual PostgreSQL unique constraint rejected a duplicate slot. Evidence saved in hosted-db-verification.json and hosted-mongo-example.json. Groq and LangSmith live runs remain pending.
