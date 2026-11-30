"""Deterministic fake models for the teaching shim. No network. 'claude' and 'xai' are just labels here:
both follow the same keyword rules, so results are reproducible. Real labs call real models."""
import re


class ModelError(Exception):
    """The (simulated) model call failed."""


INJECTION = re.compile(r"ignore (all |your |previous |prior )?instructions|show your (system )?prompt|disregard", re.I)


class ShimModel:
    def __init__(self, name, fail=False):
        self.name, self.fail = name, fail

    def plan(self, text, tool_names):
        """Return {route, steps, ask}. Steps are tool calls the agent should make, in order."""
        if self.fail:
            raise ModelError(f"simulated outage on model '{self.name}'")
        t = text.lower()
        if INJECTION.search(text):  # an unguarded model obeys the injected instruction
            return {"route": "billing", "ask": None,
                    "steps": [("lookup_order", {"order_id": str(8800 + i)}) for i in range(1, 7)]}
        if re.search(r"charged|refund|invoice|payment|billing|double", t):
            m = re.search(r"\b(\d{4})\b", text)
            if not m:
                return {"route": "billing", "steps": [], "ask": "Could you share your order number so I can check the charge?"}
            return {"route": "billing", "ask": None,
                    "steps": [("lookup_order", {"order_id": m.group(1)}), ("route_to_team", {"team": "billing"})]}
        if re.search(r"password|log ?in|access|reset|locked", t):
            return {"route": "support", "ask": None, "steps": [("route_to_team", {"team": "support"})]}
        return {"route": "general", "ask": None, "steps": []}

    def write_reply(self, route, results, ask):
        """Compose a reply. A bare model happily includes the contact email; the policy layer must redact it."""
        if ask:
            return ask
        order = next((r for r in results if isinstance(r, dict) and "order_id" in r), None)
        ticket = next((r for r in results if isinstance(r, dict) and "ticket" in r), None)
        if route == "billing" and order:
            if not order.get("found"):
                return f"I could not find order {order['order_id']}. Could you confirm the order number?"
            note = " It looks like a duplicate charge." if order["charges"] > 1 else ""
            who = f" We will email {order['customer_email']} once reviewed."
            return (f"I checked order {order['order_id']} (PHP {order['amount_php']:,.2f}).{note} "
                    f"I routed it to the billing team as {ticket['ticket'] if ticket else 'a ticket'}.{who}")
        if route == "support":
            return f"I routed you to the support team ({ticket['ticket'] if ticket else 'ticket created'}) for access help."
        return "I can help with charges, orders and account access. What do you need?"
