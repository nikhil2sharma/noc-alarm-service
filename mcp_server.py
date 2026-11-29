"""MCP server exposing the NOC API as tools for any MCP client (Claude Desktop / Claude Code).

It talks ONLY to the REST API (database-per-service) using the read+propose `agent` role,
so the AI can never acknowledge, delete or approve anything. A human does that.

Run:  uv run mcp_server.py      (env: NOC_API, NOC_AGENT_USER, NOC_AGENT_PASSWORD)
"""
import os

import httpx
from mcp.server.mcpserver import MCPServer   # mcp >= 2 (was FastMCP in 1.x)

API = os.getenv("NOC_API", "http://127.0.0.1:8000/api/v1")
mcp = MCPServer("telecom-noc")
_token: str | None = None


def _auth_headers() -> dict:
    global _token
    if _token is None:
        r = httpx.post(f"{API}/token", timeout=5, data={
            "username": os.getenv("NOC_AGENT_USER", "noc-agent"),
            "password": os.getenv("NOC_AGENT_PASSWORD", "dev-password")})
        r.raise_for_status()
        _token = r.json()["access_token"]
    return {"Authorization": f"Bearer {_token}"}


def _call(method: str, path: str, **kwargs) -> dict | list:
    global _token
    r = httpx.request(method, f"{API}{path}", headers=_auth_headers(), timeout=5, **kwargs)
    if r.status_code == 401:            # token expired -> log in again once
        _token = None
        r = httpx.request(method, f"{API}{path}", headers=_auth_headers(), timeout=5, **kwargs)
    r.raise_for_status()
    return r.json()


@mcp.tool()
def list_alarms(severity: str | None = None, node_type: str | None = None,
                acknowledged: bool | None = None, limit: int = 20) -> dict:
    """List active alarms (newest first). severity: critical|major|minor|warning;
    node_type: MME|SGW|PGW|AMF|SMF|UPF."""
    params = {k: v for k, v in {"severity": severity, "node_type": node_type,
                                "acknowledged": acknowledged, "per_page": limit}.items() if v is not None}
    return _call("GET", "/alarms", params=params)


@mcp.tool()
def get_kpis(node: str) -> list:
    """Latest KPIs (attach_success_rate, session_drop_rate, cpu_util) for a node, e.g. MME-LAB-01."""
    return _call("GET", f"/kpis/{node}")


@mcp.tool()
def propose_action(alarm_id: int, action: str, reason: str) -> dict:
    """Propose a troubleshooting/runbook action for an alarm. It is NOT executed:
    a NOC engineer must approve it (status stays 'pending' until then)."""
    return _call("POST", "/proposals", json={"alarm_id": alarm_id, "action": action, "reason": reason})


if __name__ == "__main__":
    mcp.run()
