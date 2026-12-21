"""Real MCP protocol test: spawns the MCP server over stdio, connects with
the official MCP client, lists tools and calls them. Not an import test."""
import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SERVER = ROOT / "services" / "mcp-server" / "server.py"


def _parse(result) -> dict:
    text = "".join(getattr(c, "text", "") for c in result.content)
    return json.loads(text)


async def _run_protocol_checks():
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    store = os.path.join(tempfile.mkdtemp(prefix="agentdesk-mcp-"), "store.json")
    params = StdioServerParameters(
        command=sys.executable, args=[str(SERVER)],
        env={**os.environ, "MCP_STORE_PATH": store})
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            names = {t.name for t in tools.tools}
            assert names == {"search_catalog", "check_inventory", "search_knowledge",
                             "get_ticket_status", "create_lead", "create_ticket"}

            catalog = _parse(await session.call_tool(
                "search_catalog", {"query": "treadmill", "max_price_inr": 60000}))
            assert catalog["demo_data"] is True
            assert catalog["products"], "expected treadmill results"
            assert all(p["price_inr"] <= 60000 for p in catalog["products"])

            knowledge = _parse(await session.call_tool(
                "search_knowledge", {"query": "warranty motor treadmill"}))
            assert knowledge["results"]
            assert "Warranty" in knowledge["results"][0]["title"]

            # write tool without approval must be refused by the gate
            refused = _parse(await session.call_tool(
                "create_lead", {"contact": "a@b.com", "interest": "bike"}))
            assert refused["status"] == "approval_required"

            created = _parse(await session.call_tool(
                "create_ticket", {"subject": "Demo issue", "approved": True}))
            assert created["status"] == "created"

            status = _parse(await session.call_tool(
                "get_ticket_status", {"ticket_id": created["ticket_id"]}))
            assert status["found"] is True
            assert status["status"] == "open"


def test_mcp_protocol_end_to_end():
    asyncio.run(_run_protocol_checks())
