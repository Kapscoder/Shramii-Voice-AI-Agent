# Verification status (December 27, 2026)

- Real LangGraph executed locally with deterministic mock extractor: 11/11 fixture scenarios passed (8 mandatory + 3 bonus).
- Windows Python 3.13.9: 18 pytest checks passed, including concurrency, uniqueness, idempotency, error paths, API routes and RAG. Regression rerun after enabling live keys also passed.
- Local FastAPI/uvicorn dashboard works; Hindi mock confirmation UI showed PASS.
- Neon PostgreSQL + MongoDB Atlas: 11/11 hosted fixture scenarios passed; eight persisted human handoffs. PostgreSQL rejected a duplicate technician/date/slot via its actual unique constraint. Evidence: hosted-db-verification.json and hosted-mongo-example.json.
- Groq live model openai/gpt-oss-20b: English and Hindi structured extraction both passed. One genuine HTTP 200 Hindi confirmation then succeeded through the live dashboard, using both hosted stores. Evidence: live-ai-verification.json.
- LangSmith: verified one successful real Groq confirmation trace and one actual failed invalid-visit trace via read-back from the AWS regional LangSmith API. See langsmith-traces.json; the URLs are private to the workspace until explicitly shared. All inputs are synthetic.
- 10 JSONL pairs validated; integration plan confirmed one PDF page. No real calls, customer data, or credentials committed.
