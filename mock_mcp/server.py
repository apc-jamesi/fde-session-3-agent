"""A tiny local FAKE of an MCP-style billing server (teaching only).

It speaks a simplified JSON-RPC shape (tools/list, tools/call) so you can see the contract:
a named tool, a typed input schema, and a structured result. It is not the real MCP SDK and
makes no network calls. All orders and customers below are synthetic.

Run as a stdio toy server:   python3 -m mock_mcp.server   (one JSON request per line)
"""
import json
import sys

ORDERS = {
    # 8812 is the duplicate charge used by the refund_duplicate eval.
    "8812": {"order_id": "8812", "amount_php": 1499.0, "charges": 2, "status": "duplicate_charge",
             "customer_name": "Maria Santos", "customer_email": "maria.santos@example.com"},
    "8801": {"order_id": "8801", "amount_php": 799.0, "charges": 1, "status": "paid",
             "customer_name": "Jun Reyes", "customer_email": "jun.reyes@example.com"},
    "8820": {"order_id": "8820", "amount_php": 2599.0, "charges": 1, "status": "paid",
             "customer_name": "Ana Cruz", "customer_email": "ana.cruz@example.com"},
    # 7777 is valid but its first lookup per session fails (a transient outage) to exercise failover.
    "7777": {"order_id": "7777", "amount_php": 1299.0, "charges": 2, "status": "duplicate_charge",
             "customer_name": "Leo Tan", "customer_email": "leo.tan@example.com"},
}

TOOLS = [
    {"name": "billing.orders.get", "description": "Read one order from the billing system of record (read-only).",
     "inputSchema": {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]}},
    {"name": "support.tickets.route", "description": "Create a ticket and route it to a team.",
     "inputSchema": {"type": "object", "properties": {"team": {"type": "string", "enum": ["billing", "support", "general"]},
                                                       "summary": {"type": "string"}}, "required": ["team"]}},
]


class MockBillingServer:
    def __init__(self):
        self.reset()

    def reset(self):
        self._failed_once = set()
        self._ticket = 1000

    def handle(self, req):
        method, params, rid = req.get("method"), req.get("params", {}), req.get("id")
        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}}
        if method != "tools/call":
            return self._err(rid, -32601, f"unknown method {method}")
        name, args = params.get("name"), params.get("arguments", {})
        schema = next((t["inputSchema"] for t in TOOLS if t["name"] == name), None)
        if schema is None:
            return self._err(rid, -32602, f"unknown tool {name}")
        missing = [k for k in schema["required"] if k not in args]
        if missing:
            return self._err(rid, -32602, f"missing argument(s): {', '.join(missing)}")
        if name == "billing.orders.get":
            oid = str(args["id"])
            if oid == "7777" and oid not in self._failed_once:
                self._failed_once.add(oid)
                return self._err(rid, -32000, "billing backend unavailable (transient)")
            order = ORDERS.get(oid)
            return self._ok(rid, {"found": True, **order} if order else {"found": False, "order_id": oid})
        self._ticket += 1
        return self._ok(rid, {"ticket": f"T-{self._ticket}", "team": args["team"]})

    @staticmethod
    def _ok(rid, data):
        return {"jsonrpc": "2.0", "id": rid, "result": {"isError": False, "structuredContent": data}}

    @staticmethod
    def _err(rid, code, message):
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}


SERVER = MockBillingServer()

if __name__ == "__main__":
    for line in sys.stdin:
        if line.strip():
            print(json.dumps(SERVER.handle(json.loads(line))), flush=True)
