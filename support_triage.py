"""Support triage agent. Shaped like the programme-deck sample (illustrative; cohorts build against
their own systems in the lab).

TEACHING SHIM NOTICE: `hermes_shim` is a local teaching stand-in written for this kit. It is NOT the
real `hermes` package, and `zone/policies/support.yaml` is an illustrative file, not the Avtica Core
policy format. Swap the import and policy for the real ones when your cohort's runtime is confirmed.
"""
import argparse

from hermes_shim import Agent, tool, mcp  # real deck sample: `from hermes import Agent, tool`


@tool
def lookup_order(order_id: str) -> dict:
    """Billing system of record, read-only via MCP."""
    return mcp.call("billing.orders.get", id=order_id)


@tool
def route_to_team(team: str) -> dict:
    """Create a ticket and hand the request to a team: billing, support or general."""
    return mcp.call("support.tickets.route", team=team)


triage = Agent(
    model="claude", fallback="xai",
    tools=[lookup_order, route_to_team],
    policy="zone/policies/support.yaml",   # illustrative policy file (Avtica Core in the deck)
    evals="evals/triage.yaml")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Run the triage agent locally on one request.")
    ap.add_argument("text", nargs="?", default="charged twice, order 8812")
    ap.add_argument("--fail-model", help="simulate an outage on this model, e.g. claude")
    a = ap.parse_args()
    print(triage.run(a.text, local=True, fail_model=a.fail_model))   # your first agent, running locally
