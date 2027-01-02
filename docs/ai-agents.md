# AI service capabilities

[FastAPI](../ai-service/app/main.py) exposes GET /health and POST /chat.
Health returns OK without checking Django. Chat accepts message and optional
conversation_id. A missing bearer prefix returns HTTP 401. Header presence
alone does not establish authorization. The client passes the supplied token
to Django for business access and closes after the request.

The [orchestrator](../ai-service/app/agents/orchestrator.py) matches the
substring project without regard to case. It calls pmg_list_projects and
returns a count and data. Other messages return a hint and registered tools.
The [PMG tool](../ai-service/app/tools/pmg_tools.py) calls GET /api/v1/pmg/projects/
with an optional status filter. The router does not extract status or use the
conversation ID for memory.

## Limits and handoff

No active LLM loop, retrieval flow or write tool was confirmed in this path.
Never access the database directly. Keep one tool file per module. Mark writes
with writes_data=True and require confirmation before execution. Never log
tokens or personal records. Update evals/cases.yaml after tool or prompt changes.

The file inventory found test_health.py. Chat behavior was not executed.
See [testing](TESTING-CHECKLIST.md) and [roadmap](PROJECT-ROADMAP.md).
