# Three-minute walkthrough
| Time | Show | Narration |
|---|---|---|
| 0:00–0:20 | Dashboard | "RepairCall is a mock voice-agent workflow for a repair service with ten visits, three technicians and four waiting customers." |
| 0:20–0:40 | Flow diagram | "The real LangGraph has calling, detail, decision, conditional human handoff. LangChain structured output is available in Groq mode." |
| 0:40–1:00 | Case 9 (Hindi confirmation) | "The customer's appliance problem, landmark and exact time become structured JSON. Existing slot confirmed." |
| 1:00–1:20 | Case 10 (cancel) | "A confirmed cancellation frees the existing slot. Oldest eligible waiting customer gets that slot pending confirmation." |
| 1:20–1:40 | Case 5 (full slot) | "No free technician at 09:00. The booking remains, alternatives are offered. Constraint stops double booking." |
| 1:40–2:00 | Cases 6/7 | "Burning smell escalates urgently. Unknown repair price is not guessed: retrieval abstains." |
| 2:00–2:20 | Case 8 and tests | "Opt-out is persisted and subsequent automated calls suppressed. All eight specified scenarios pass." |
| 2:20–2:40 | SQL + Mongo | "Postgres transaction guarantees unique fixed slots; Mongo holds transcript and decision docs." |
| 2:40–3:00 | Integration + traces | "Idempotent webhooks and retries avoid duplicate bookings. Two actual LangSmith trace links need my own account before submission." |

Included video is a captioned walkthrough of the local mock simulation. In your final recording, narrate in your own words, show actual database mode and your verified traces.
