
import os
import json
from typing import List, Dict, Any
from fastapi import FastAPI, Request, Response
from fastmcp import FastMCP

# ---- MCP server metadata ----
mcp = FastMCP(name="custodyops-mcp", version="1.0.0")

# Example tool: ping
@mcp.tool()
def ping() -> str:
    """Simple health check."""
    return "pong"

# Demo tool: stub positions (replace with real adapter later)
@mcp.tool()
def get_positions(account_id: str) -> str:
    """Return demo positions for a given account_id (JSON string).
    Replace this stub with a real read-only adapter to your data store.
    """
    demo: List[Dict[str, Any]] = [
        {"account_id": account_id, "isin": "US0378331005", "qty": 1200, "mv": 230000.10, "ccy": "USD"},
        {"account_id": account_id, "isin": "IE00B4L5Y983", "qty": 800, "mv": 102345.55, "ccy": "USD"},
    ]
    return json.dumps(demo)

@mcp.tool()
def list_upcoming_corporate_actions(portfolio_id: str, start_date: str = "2026-01-01", end_date: str = "2026-12-31") -> str:
    """Return demo corporate actions within a date range (JSON string).
    Fields are simplified and only illustrative.
    """
    events = [
        {
            "portfolio_id": portfolio_id,
            "event_id": "CA-12345",
            "type": "CASH_DIVIDEND",
            "record_date": "2026-02-15",
            "ex_date": "2026-02-14",
            "payment_date": "2026-03-01",
            "gross_rate": 0.82,
            "ccy": "USD"
        },
        {
            "portfolio_id": portfolio_id,
            "event_id": "CA-67890",
            "type": "STOCK_SPLIT",
            "split_ratio": "2:1",
            "effective_date": "2026-04-10"
        }
    ]
    return json.dumps({"start_date": start_date, "end_date": end_date, "events": events})

# ---- HTTP glue (Streamable HTTP over /mcp) ----
app = FastAPI()

AUTH_TOKEN = os.getenv("AUTH_TOKEN", "")  # set this in env (Render/locally)

@app.get("/mcp")
async def list_mcp_tools():
    """List available MCP tools (GET endpoint for browser testing)."""
    tools = await mcp.list_tools()
    return {
        "status": "ok",
        "tools": [
            {
                "name": tool.name,
                "description": tool.description,
                "inputSchema": tool.inputSchema
            }
            for tool in tools
        ],
        "note": "Use POST /mcp with Authorization header to call tools"
    }


@app.post("/mcp")
async def handle_mcp(request: Request):
    # Minimal Bearer check (protects your public endpoint)
    auth = request.headers.get("authorization", "")
    token = auth.replace("Bearer ", "").strip() if auth else ""
    if not AUTH_TOKEN or token != AUTH_TOKEN:
        return Response(
            content=json.dumps({
                "jsonrpc": "2.0",
                "error": {"code": 401, "message": "Unauthorized"},
                "id": None
            }),
            media_type="application/json",
            status_code=401
        )

    # Streamable HTTP handling via fastmcp
    body = await request.body()
    result_bytes = await mcp.handle_http(body)  # Streamable HTTP transport
    return Response(content=result_bytes, media_type="application/json")

@app.get("/health")
async def health():
    return {"status": "ok", "server": "custodyops-mcp"}


# Optional root route for convenience
@app.get("/")
async def root():
    return {"status": "ok", "server": "custodyops-mcp", "endpoints": ["/health", "/mcp"]}


# Serve a harmless empty favicon to stop 404 logs
@app.get("/favicon.ico")
async def favicon():
    return Response(content=b"", media_type="image/x-icon", status_code=204)
