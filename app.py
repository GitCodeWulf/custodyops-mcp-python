
import os
import json
import logging
from typing import List, Dict, Any
from datetime import datetime, timedelta
import jwt
from fastapi import FastAPI, Request, Response, HTTPException
from pydantic import BaseModel
from fastmcp import FastMCP

# ---- JWT Config ----
JWT_SECRET = os.getenv("JWT_SECRET", "your-secret-key-change-in-production")
JWT_ALGORITHM = "HS256"
JWT_EXPIRY_HOURS = 24

class TokenRequest(BaseModel):
    auth_token: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    expires_in: int

def create_jwt_token(auth_token: str) -> str:
    """Create a JWT token valid for JWT_EXPIRY_HOURS."""
    payload = {
        "sub": "custodyops-mcp",
        "iat": datetime.utcnow(),
        "exp": datetime.utcnow() + timedelta(hours=JWT_EXPIRY_HOURS)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def verify_jwt_token(token: str) -> bool:
    """Verify JWT token is valid."""
    try:
        jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return True
    except jwt.ExpiredSignatureError as e:
        logging.warning("JWT expired: %s", str(e))
        return False
    except jwt.InvalidTokenError as e:
        logging.warning("Invalid JWT token: %s", str(e))
        return False
    except Exception as e:
        logging.exception("Unexpected error verifying JWT: %s", str(e))
        return False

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

@app.post("/token")
async def get_token(request: TokenRequest):
    """Issue JWT token if AUTH_TOKEN is valid."""
    if not AUTH_TOKEN or request.auth_token != AUTH_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid auth token")
    
    token = create_jwt_token(request.auth_token)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=JWT_EXPIRY_HOURS * 3600
    )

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
        "note": "Use POST /mcp with JWT token in Authorization header to call tools"
    }


@app.post("/mcp")
async def handle_mcp(request: Request):
    """Call MCP tools with JWT authentication."""
    auth = request.headers.get("authorization", "")
    token = auth.replace("Bearer ", "").strip() if auth else ""
    
    # Verify JWT token
    if not token or not verify_jwt_token(token):
        return Response(
            content=json.dumps({
                "jsonrpc": "2.0",
                "error": {"code": 401, "message": "Invalid or expired JWT token"},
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
