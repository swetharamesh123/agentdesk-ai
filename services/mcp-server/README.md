# AgentDesk MCP Server

Exposes the Afton Fitness **demo** store tools over the Model Context Protocol
(official Python SDK): `search_catalog`, `check_inventory`, `search_knowledge`,
`get_ticket_status` (read scope) and `create_lead`, `create_ticket`
(write scope — require `approved=true` after human approval).

```bash
pip install -r requirements.txt
python server.py                                  # stdio (Claude Desktop / Cursor)
python server.py --transport streamable-http --port 8001
```

Client config and full docs: see the [root README](../../README.md#mcp-usage).
All catalogue data in `data/` is demo data.
