# 20-minute technical review guide

**30-second intro:** I built a three-agent text simulation for an appliance repair business. It handles confirmations, changes and cancellations in Hindi or English. Rather than letting an LLM alter bookings directly, LangGraph routes decisions through a deterministic scheduling transaction. PostgreSQL prevents double booking and MongoDB keeps conversation and decision documents. The system retrieves FAQ answers and routes uncertainty to humans.

## Key terms (English + Hindi)
- **DTMF:** phone key presses 1, 2 and 3. हिंदी: फोन की बटन से ग्राहक अपना विकल्प बताता है।
- **LangGraph state:** shared typed data passed among nodes. हिंदी: हर एजेंट के पास एक ही बातचीत और निर्णय की जानकारी रहती है।
- **LangChain structured output:** model output validated against JSON schema. हिंदी: मॉडल की खुली भाषा को निश्चित fields वाले JSON में बदलना।
- **RAG:** retrieve trusted facts before answering. हिंदी: पहले FAQ से सही जानकारी खोजो, फिर जवाब दो; जानकारी नहीं है तो मानव को भेजो।
- **Transaction:** all grouped database changes succeed or roll back. हिंदी: बुकिंग बदलने के सभी कदम एक साथ सफल हों, वरना पुरानी स्थिति बनी रहे।
- **Idempotency:** repeat event yields same result without repeating side effects. हिंदी: वही webhook दोबारा आने पर दो बार बुकिंग नहीं बदलती।
- **Human handoff:** escalation for unsafe or uncertain cases. हिंदी: एजेंट निर्णय नहीं कर सकता तो इंसान से समीक्षा करवाना।
- **Trace:** records graph steps, outputs, latency and errors. हिंदी: किस चरण पर क्या हुआ, उसका रिकॉर्ड।

## Likely questions
1. Why LangGraph? Explicit state and conditional routes make uncertain inputs auditable. Calling routes 1/3 to detail, others to decision. Handoff conditional.
2. Why two DBs? SQL transactional normalized state with unique slot; Mongo flexible nested messages.
3. Full slot? Keep old appointment, offer alternatives, human review.
4. Why not let LLM schedule? Scheduling requires deterministic constraints; model only extracts details.
5. Hallucinations? Answer from matched FAQ, unknown price escalates. Structured schema and guards validate input.
6. PostgreSQL fails? Roll back; no confirmation. Mongo fails after commit? Retry same event ID to repair audit.
7. Duplicate webhook? Event ID primary key; identical request returns stored result; conflicts rejected.
8. No answer? Lack of response is not consent to cancel; retain slot.
9. Opt-out? Persist suppression; do not send subsequent automated calls.
10. Why isolated tests? Same initial state and stable expectations; concurrency checks capacity.
11. Deployment? Signed webhook, local and hosted API containers, managed private databases, TLS/auth, queue worker, secrets and trace monitoring.
12. Improvements? Actual phone integration, durable outbox, richer language coverage, variable appointments, travel and skill matching.

Be honest: the baseline uses deterministic mock extraction, not a live LLM. Demonstrate actual Groq mode and real LangSmith trace links only after entering your own keys. Never claim production usage.
