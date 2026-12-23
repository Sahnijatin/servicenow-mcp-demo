"""Streamable HTTP front end for servicenow-mcp, limited to an allowlist of tools."""
import contextlib
import hmac
import os
import sys

import requests
import uvicorn
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route

REQUIRED = ["SERVICENOW_INSTANCE_URL", "SERVICENOW_USERNAME", "SERVICENOW_PASSWORD", "MCP_BEARER_TOKEN"]
missing = [k for k in REQUIRED if not os.getenv(k)]
if missing:
    sys.exit("Missing settings in .env: " + ", ".join(missing))
if len(os.environ["MCP_BEARER_TOKEN"]) < 24:
    sys.exit("MCP_BEARER_TOKEN must be at least 24 characters.")

from servicenow_mcp.server_sse import create_servicenow_mcp  # noqa: E402
from servicenow_mcp.tools import incident_tools  # noqa: E402


class NewestIncidentsFirst:
    """Stands in for `requests` in the incident tools, which send no sort order of their own."""

    def __getattr__(self, name):
        return getattr(requests, name)

    @staticmethod
    def get(url, params=None, **kwargs):
        params = dict(params or {})
        query = params.get("sysparm_query", "")
        if url.endswith("/table/incident") and "ORDERBY" not in query:
            params["sysparm_query"] = "^".join(filter(None, [query, "ORDERBYDESCsys_created_on"]))
        return requests.get(url, params=params, **kwargs)


incident_tools.requests = NewestIncidentsFirst()

EXPECTED = ("Bearer " + os.environ["MCP_BEARER_TOKEN"]).encode()

servicenow = create_servicenow_mcp(
    os.environ["SERVICENOW_INSTANCE_URL"].rstrip("/"),
    os.environ["SERVICENOW_USERNAME"],
    os.environ["SERVICENOW_PASSWORD"],
)
if not servicenow.enabled_tool_names:
    sys.exit("No tools loaded. Check TOOL_PACKAGE_CONFIG_PATH and MCP_TOOL_PACKAGE.")

manager = StreamableHTTPSessionManager(app=servicenow.mcp_server, stateless=True, json_response=True)


class McpEndpoint:
    async def __call__(self, scope, receive, send):
        supplied = dict(scope["headers"]).get(b"authorization", b"")
        if not hmac.compare_digest(supplied, EXPECTED):
            await JSONResponse({"error": "unauthorized"}, 401)(scope, receive, send)
            return
        if scope["method"] != "POST":
            # Stateless JSON mode: no event stream, so this also works behind a quick tunnel.
            await JSONResponse({"error": "method not allowed"}, 405, {"Allow": "POST"})(scope, receive, send)
            return
        await manager.handle_request(scope, receive, send)


async def health(_request):
    return JSONResponse({"status": "ok", "tools": len(servicenow.enabled_tool_names)})


@contextlib.asynccontextmanager
async def lifespan(_app):
    async with manager.run():
        yield


endpoint = McpEndpoint()
app = Starlette(
    routes=[Route("/health", health), Route("/mcp", endpoint), Mount("/mcp", app=endpoint)],
    lifespan=lifespan,
)

if __name__ == "__main__":
    uvicorn.run(app, host=os.getenv("HOST", "0.0.0.0"), port=int(os.getenv("PORT", "9005")))
