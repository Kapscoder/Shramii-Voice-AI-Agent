# Implementation plan & rubric map

The assignment permits AI coding tools and a text simulation. All customer records, prices and bookings are fictional.

| Area | Approach | Evidence |
|---|---|---|
| Logic / 30 | Validate key, opt-out, safety and contradictions before scheduling. Hold slots in ambiguous cases. | tests/test_workflow.py, docs/test-results.json |
| Agent flow / 25 | Actual LangGraph state and conditional nodes: calling, detail, decision, human handoff. | voice_agent/workflow.py |
| LangGraph/RAG/databases / 20 | LangChain prompt + Groq structured output; FAQ retrieval and abstention; PostgreSQL constraints; MongoDB audit docs. | data/schema.sql, data/faq.json, repository.py |
| Integration / 15 | Booking API, simulated callback, idempotency, DB ownership, retries, human queue. | docs/integration-design.pdf, docs/architecture.svg |
| Clarity / 10 | Setup, modular code, reproducible tests, no secrets. | README, tests, JSONL, review guide |

Phases: seed and schema → agent graph → details/RAG → scheduling + persistence → test cases → local UI and documentation → actual API/database setup and trace creation → review and submit. 
