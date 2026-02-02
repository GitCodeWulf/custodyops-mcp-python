#!/usr/bin/env bash
set -euo pipefail
if [ -z "${APP_URL:-}" ] || [ -z "${AUTH_TOKEN:-}" ]; then
  echo "Usage: APP_URL=https://<your-app>.onrender.com AUTH_TOKEN=... ./scripts/test_remote.sh"
  exit 1
fi

# health
curl -s "$APP_URL/health" | jq . || true

echo "--- tools/list ---"
curl -s -X POST "$APP_URL/mcp"   -H "Content-Type: application/json"   -H "Authorization: Bearer $AUTH_TOKEN"   -d '{"jsonrpc":"2.0","id":"1","method":"tools/list","params":{}}' | jq . || true

echo "--- tools/call ping ---"
curl -s -X POST "$APP_URL/mcp"   -H "Content-Type: application/json"   -H "Authorization: Bearer $AUTH_TOKEN"   -d '{"jsonrpc":"2.0","id":"2","method":"tools/call","params":{"name":"ping","arguments":{}}}' | jq . || true
