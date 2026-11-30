# noc-alarm-service

[![CI](https://github.com/nikhil2sharma/noc-alarm-service/actions/workflows/ci.yml/badge.svg)](https://github.com/nikhil2sharma/noc-alarm-service/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-REST%20%2B%20JWT-009688)
![MCP](https://img.shields.io/badge/MCP-server-7c3aed)
![Tests](https://img.shields.io/badge/tests-13%20passing-success)
![License](https://img.shields.io/badge/license-MIT-green)

A FastAPI microservice for **mock 4G/5G NOC alarms and KPIs**, with an **MCP server** so AI assistants (Claude Desktop / Claude Code)
can read alarms and KPIs and **propose** actions. The AI can never execute anything itself: a NOC engineer approves each proposal, and approval
follows a **four-eyes rule** (nobody can approve their own proposal).

> All data is mock (lab-style node names, public 3GPP concepts). No real operator or vendor data.

```mermaid
flowchart LR
  C[MCP client<br/>Claude Desktop / Code] -- stdio --> M[mcp_server.py<br/>list_alarms · get_kpis · propose_action]
  M -- REST + JWT<br/>role: agent --> A[FastAPI /api/v1]
  E[NOC engineer<br/>Swagger / UI] -- REST + JWT<br/>role: noc_engineer --> A
  A --> D[(Postgres)]
  A -. proposal pending .-> E
  E -. approve / reject<br/>four-eyes rule .-> A
```

## Features
- Versioned REST API `/api/v1`, OpenAPI/Swagger at `/docs`
- JWT auth (OAuth2 password flow) with **roles**: `agent` (read + propose) and `noc_engineer` (create, ack, soft-delete, approve)
- Alarms: filter (severity, node_type, acknowledged), search `q`, **whitelisted sort**, pagination with a **page-size cap**
- **Soft delete** for audit history; latest KPIs per node
- **Human-in-the-loop** proposals: pending → approved/rejected (409 if already decided, 403 on self-approval)
- Health probes `/health/live`, `/health/ready`; `X-Correlation-ID` and JSON access logs
- 13 pytest tests, ruff, Docker, docker-compose (Postgres), GitHub Actions CI
- Measured locally: `GET /api/v1/alarms` p50 ≈ 10.5 ms, p95 ≈ 12.7 ms (200 requests, SQLite, single worker)

## Design decisions
- **The agent never touches the database.** MCP tools call the same REST API as humans, with a low-privilege `agent` role, so every AI action goes through auth, validation and logs.
- **AI proposes, humans approve.** Proposals start `pending`; only a `noc_engineer` can approve, and never their own proposal (four-eyes rule → `403`). A decided proposal can't be decided again (`409`).
- **Least privilege by role.** `agent` can read and propose; `noc_engineer` can create, acknowledge, soft-delete and approve. Tested in `test_agent_cannot_ack_or_create`.
- **Soft delete for audit.** Deleted alarms keep their history instead of disappearing.
- **Safe list endpoints.** Sort fields are whitelisted and page size is capped, so a client (or an agent) can't run unbounded or arbitrary-column queries.
- **Operable from day one.** Liveness/readiness probes, `X-Correlation-ID` on every request and JSON access logs.

## Run locally (uv)
```bash
uv sync
cp .env.example .env            # set SECRET_KEY
uv run python -m app.seed       # demo users: engineer1, engineer2, noc-agent  (password from .env)
uv run uvicorn app.main:app --reload
# open http://localhost:8000/docs → Authorize → engineer1 / dev-password
uv run pytest -q
```

## Run with Docker (Postgres)
```bash
cp .env.example .env
docker compose up -d --build
docker compose exec api python -m app.seed
```

## Use from Claude (MCP)
Add to Claude Desktop `claude_desktop_config.json` (or `claude mcp add` in Claude Code):
```json
{"mcpServers": {"telecom-noc": {
  "command": "uv", "args": ["--directory", "/path/to/noc-alarm-service", "run", "mcp_server.py"],
  "env": {"NOC_API": "http://127.0.0.1:8000/api/v1", "NOC_AGENT_USER": "noc-agent", "NOC_AGENT_PASSWORD": "dev-password"}}}}
```
Try: *“Show critical alarms, check KPIs of the affected node, and propose next steps.”* Then approve in Swagger as `engineer2`.

## API
| Method | Path | Role |
|---|---|---|
| POST | /api/v1/token | – |
| GET | /api/v1/alarms?severity=&node_type=&acknowledged=&q=&page=&per_page=&sort=&order= | any |
| POST | /api/v1/alarms | noc_engineer |
| GET | /api/v1/alarms/{id} | any |
| PATCH | /api/v1/alarms/{id}/ack | noc_engineer |
| DELETE | /api/v1/alarms/{id} (soft) | noc_engineer |
| GET | /api/v1/kpis/{node} | any |
| POST / GET | /api/v1/proposals | agent, noc_engineer / any |
| POST | /api/v1/proposals/{id}/approve · /reject | noc_engineer (not the proposer) |

## Roadmap
- [ ] Alembic migrations instead of `create_all`
- [ ] Kafka `alarm.raised` events + correlator consumer (alarm → incident)
- [ ] Redis cache + rate limiting for agent tool calls
- [ ] OpenTelemetry tracing, Prometheus `/metrics`
- [ ] Helm chart + kind deployment
- [ ] LangGraph triage agent on top of the MCP tools
