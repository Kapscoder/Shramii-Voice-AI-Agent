# RepairCall — Voice AI Agent
Shramii AI/ML internship take-home · Python · LangGraph · LangChain · PostgreSQL · MongoDB

A text-only simulator for a fictional appliance repair service. It confirms, cancels or reschedules tomorrow's visits, collects Hindi/English details, retrieves FAQ answers, allocates freed capacity, and records reasons and handoffs. No real phones or customers.

## 1. Quick start (Windows)

1. Install Python 3.11 or 3.12, extract this folder.
2. Double-click **START.bat**. First run installs dependencies (internet required).
3. Open **http://127.0.0.1:8765**. Localhost only.
4. Choose a scenario and **Run isolated test**, or select a visit and enter your own mock reply in the live simulation.
5. Quit via Ctrl+C in the terminal. Run **RUN_TESTS.bat** to verify.

Linux/macOS: run ./start.sh. Manual setup: create a Python virtual environment, activate it, install requirements.txt, copy .env.example to .env, run:

    python -m uvicorn voice_agent.web:app --host 127.0.0.1 --port 8765

Default mode uses real LangGraph with deterministic mock extraction and **SQLite/JSON stand-ins**. The mock is not an LLM. No API key required. Run the scenario suite:

    python -m voice_agent.cli --suite
    python -m pytest -q

## 2. Real database mode (required for final reviewer demo)

Install Docker Desktop. From the project root:

    docker compose up -d
    docker compose ps

Copy .env.example to .env if needed; set **STORE_MODE=db**. Keep local PostgreSQL and MongoDB connection settings; both bind to localhost. Restart the app. First use seeds 10 visits for tomorrow, 3 technicians, and 4 waiting customers. All fixtures fictional. The SQL schema is shared between local and PostgreSQL adapters. Never expose demo DB ports publicly.

Run a real database example:

    python -m voice_agent.cli --scenario 9
    python -m voice_agent.cli --scenario 10
    python -m voice_agent.cli --schedule
    python -m voice_agent.cli --scenario 7
    python -m voice_agent.cli --handoffs

PostgreSQL query (data/schedule_query.sql includes a tomorrow filter):

    docker compose exec postgres psql -U voice -d voice -c "SELECT t.name AS technician, s.slot, c.name AS customer, v.status FROM final_schedule s JOIN technicians t USING(technician_id) JOIN visits v USING(visit_id) JOIN customers c USING(customer_id) ORDER BY s.visit_date,t.name,s.slot;"

MongoDB document and human handoff query:

    docker compose exec mongo mongosh voice_agent --eval 'db.calls.findOne()'
    docker compose exec mongo mongosh voice_agent --eval 'db.calls.find({"decision.handoff":true}).toArray()'

Why two stores? **PostgreSQL** is authoritative structured state, with foreign keys, transactions and UNIQUE(technician_id,visit_date,slot). It prevents two appointments at the same fixed slot. **MongoDB** fits nested transcripts, optional extraction data and decision logs, and supports querying human handoffs. SQL commits first; document upsert by event ID lets a later retry repair the audit without changing the booking twice. Production needs a durable outbox/retry worker.

## 3. Real LangChain + LLM mode

Create a Groq API key in your own account. In .env set MODEL_MODE=groq, GROQ_API_KEY, and GROQ_MODEL to a model currently supporting structured output (default is an example). Never share or commit the key. The detail node uses ChatPromptTemplate | ChatGroq.with_structured_output(PydanticSchema). It supports Hindi/English and leaves missing fields null. Code independently validates safety, opt-out, explicit cancellation and time; an LLM cannot directly change bookings. Model errors trigger human handoff without freeing the booking.

RAG retrieves a matching FAQ record from data/faq.json using transparent keyword retrieval. Answer is exactly the retrieved source: extractive generation for fixed policy/price information. No match means abstain/handoff. Generic repair price is unknown; fictional visit fee is ₹199, a distinct item. No hallucinated quotes.

## 4. Real LangSmith traces

Use your own LangSmith account: https://smith.langchain.com/. Set LANGSMITH_TRACING=true, LANGSMITH_API_KEY and optional LANGSMITH_PROJECT in .env. Set LANGSMITH_ENDPOINT to the API host for your account region (for example https://aws.api.smith.langchain.com for an AWS LangSmith workspace). Only synthetic data is sent. Run:

    python -m scripts.trace_demo

This executes a successful graph and an intentionally failed graph with an invalid visit ID, prints actual trace links and writes docs/langsmith-traces.json. The runner reads both completed traces back from LangSmith and verifies their success/error status. Share authorized public trace links/screenshots with reviewer. Without a key, the script exits rather than fabricating results. A handled business handoff (case 7) is separate from a software exception.

## 5. Agent workflow
See docs/architecture.svg.

- **Calling:** log every key/no answer, skip opted-out customers. 1/3 proceed to detail; 2/invalid/no-answer to decision.
- **Detail:** collect problem, landmark, exact slot using Hindi or English; ask missing information; FAQ lookup.
- **Decision:** transaction + unique slot constraint. Explicit cancellation frees existing slot; oldest eligible waiting customer preferring it gets that slot (pending confirmation). Reschedule secures new slot before releasing old. Unclear/full/no-answer preserves original slot. Urgent risks get human escalation.
- **Human handoff:** separate graph node and stored queue, not a real dispatch service. No continuous calls.
- **Idempotency:** repeat event ID returns original result for identical visit/key/reply; different payload rejected.

## 6. Test cases and samples
docs/test-results.json and docs/pytest-results.txt contain actual local test results. Eight mandatory cases: wrong key, no answer, contradiction, ambiguous time, full slot, burning smell, unknown repair cost, opt-out. Extras: Hindi confirmation, cancellation + waitlist, successful reschedule, concurrent requests, idempotency and database audit retry. data/training_examples.jsonl has ten synthetic Hindi/English input/output pairs. No model training.

## 7. Submission and review
- docs/integration-design.pdf: one-page booking platform integration plan.
- docs/architecture.svg: flow diagram.
- docs/DEMO_SCRIPT.md: 3-minute walkthrough.
- docs/REVIEW_GUIDE.md: 20-minute interview prep.
- scripts/trace_demo.py: real trace generation after configuring account.
- docs/PLAN.md: rubric map.

Hosted database, Groq, and LangSmith verification were completed on December 27, 2026. Before submitting, publish a repo with source only, link the demo video, and explicitly share the two trace URLs or screenshots. Exclude .env, .venv, .runtime and keys. Nothing is submitted automatically.

## Production gaps
Text simulation is not telephony. No speech, operator auth, signed webhooks, continuous retries, location routing or variable-duration overlap. The unique constraint protects fixed slots; variable durations require time-range constraints. Local document mode is single-process only. For production use typed dates and timezone-aware business-day logic; the demo uses ISO dates and Asia/Kolkata tomorrow. No real model credentials are embedded. See the integration plan.

References: [LangGraph](https://docs.langchain.com/oss/python/langgraph/use-graph-api), [LangChain ChatGroq](https://docs.langchain.com/oss/python/integrations/chat/groq), [LangSmith tracing](https://docs.langchain.com/langsmith/conditional-tracing).

## Hosted database verification (Neon + Atlas)
Use your own Neon PostgreSQL connection URI and MongoDB Atlas driver URI in .env. Set STORE_MODE=db, keep MONGO_DB=voice_agent. Use a new project for each provider; restrict Atlas network access to your current IP. The free-tier accounts were configured without changing existing projects. No credentials are committed.

On December 27, 2026, all 11 real hosted fixtures passed, including all eight mandatory cases. PostgreSQL rejected an attempted duplicate booking via the actual unique constraint; MongoDB returned eight handoff documents. See docs/hosted-db-verification.json and docs/hosted-mongo-example.json for genuine, synthetic-data evidence. Local tests still pass independently.

## Live end-to-end evidence

The hosted dashboard returned HTTP 200 for a Hindi confirmation using real LangChain/Groq extraction, PostgreSQL and MongoDB. See `docs/live-ai-verification.json`; `docs/langsmith-traces.json` records both read-back verified traces. Traces contain fictional data only. The demo video covers the independent mock fixture workflow.
