"""Teaching shim of an MCP client. Talks to the local fake in mock_mcp, in-process."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from mock_mcp.server import SERVER  # noqa: E402


class ToolError(Exception):
    """A tool call failed (the server returned an error)."""


class MCPClient:
    def __init__(self, server):
        self._server, self._n = server, 0

    def reset(self):
        self._server.reset()

    def list_tools(self):
        return self._server.handle({"jsonrpc": "2.0", "id": 0, "method": "tools/list"})["result"]["tools"]

    def call(self, tool_name, **arguments):
        self._n += 1
        resp = self._server.handle({"jsonrpc": "2.0", "id": self._n, "method": "tools/call",
                                    "params": {"name": tool_name, "arguments": arguments}})
        if "error" in resp:
            raise ToolError(resp["error"]["message"])
        return resp["result"]["structuredContent"]


mcp = MCPClient(SERVER)
