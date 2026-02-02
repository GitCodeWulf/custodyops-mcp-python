#!/usr/bin/env bash
set -euo pipefail
APP="http://localhost:${PORT:-3000}"
TOKEN="${AUTH_TOKEN:-devtoken123}"

# health
curl -s "$APP/health" | jq . || true

echo "--- tools/list ---"
curl -s -X POST "$APP/mcp"   -H "Content-Type: application/json"   -H "Authorization: Bearer $TOKEN"   -d '{"jsonrpc":"2.0","id":"1","method":"tools/list","params":{}}' | jq . || true

echo "--- tools/call ping ---"
curl -s -X POST "$APP/mcp"   -H "Content-Type: application/json"   -H "Authorization: Bearer $TOKEN"   -d '{"jsonrpc":"2.0","id":"2","method":"tools/call","params":{"name":"ping","arguments":{}}}' | jq . || true
