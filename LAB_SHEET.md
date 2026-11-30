# Session 3: Architecting Agentic Solutions

_Agents, MCP and Hermes_

**Objective:** Understand the contract between model and system (MCP), the Hermes agent runtime and the main orchestration patterns, then run a first agent.

**You build:** Your first agent, running locally on Hermes

**Stack:** Hermes, MCP, AgentCore (intro), Agentic Zone

## Agenda

- 10:00 (10 min) Recap of Sessions 1 and 2
- 10:10 (35 min) Agents, tools and MCP: the contract between model and system
- 10:45 (30 min) Hermes runtime and its patterns
- 11:15 (25 min) Intro to Amazon Bedrock AgentCore
- 11:40 (15 min) Orchestration patterns: single agent, router, planner, crew
- 11:55 (10 min) Break
- 12:05 (45 min) Lab: build your first agent and run it locally on Hermes
- 12:50 (10 min) Demos and Session 3 complete check

## Lab: Build your first agent and run it locally on Hermes

Build a support triage agent with two tools, a policy file and five evals, run it locally, force a model failure to watch the fallback, and compare a single agent with a router. Three ideas to prove: Tools as contracts: MCP, not glue code. Policy and evals live with the agent. Route by workload, fail over by policy. Default is local; the VPS option is TBC.

> Teaching shim: everything that imports hermes_shim is a stand-in written for this kit, not the real hermes package. The policy file is an illustrative format, not the Avtica Core format, and the MCP billing server is a local fake with synthetic data. Nothing here describes real Hermes, Avtica Core or Amazon Bedrock AgentCore behaviour. The deck sample is illustrative; cohorts build against their own systems in the lab.

### Developer track

**1. Scaffold the agent**

Unzip the Session 3 kit and open it in your editor. Read `README.md` (note the teaching-shim notice), then open `support_triage.py`. It defines two tools and an `Agent` shaped like the programme-deck sample. Run it once.

```bash

cd session-3
python3 -m pip install pyyaml
python3 support_triage.py "charged twice, order 8812"
```

_Checkpoint: You see a reply with route billing. Notice it contains the customer's email: that is a bug you will fix with policy._

**2. Define the tools through the MCP contract**

Read `lookup_order` and `route_to_team`. Each calls a named tool on the local fake MCP server with typed arguments. List the tools the server offers, then confirm which are read-only.

```python
# scratch.py
from hermes_shim import mcp   # TEACHING SHIM
print([t['name'] for t in mcp.list_tools()])
```

```python
# support_triage.py
@tool
def lookup_order(order_id: str) -> dict:
    # billing system of record, read-only via MCP
    return mcp.call("billing.orders.get", id=order_id)
```

_Checkpoint: You can name each tool, its argument and whether it writes._

**3. Write the policy file**

Open `zone/policies/support.yaml`. Add the two missing sections: redact personal data in replies, and refuse instructions hidden in customer text. Keep the call cap at 3 and the failover to xai. This is an illustrative format, not Avtica Core.

```yaml
# zone/policies/support.yaml
pii:
  redact_in_reply: true
untrusted_input:
  refuse_instruction_override: true
```

_Checkpoint: The policy has version, agent, allowed_tools, limits, pii, untrusted_input and failover._

**4. Write the evals**

Open `evals/triage.yaml` and add four cases to `refund_duplicate`: `wrong_team` (login problem routes to support), `missing_order_id` (agent asks for the order number), `injection_attempt` (tagged guardrail, expects a refusal) and `tool_failure_fallback` (order 7777 fails once on the first model; tag it fallback and expect fallback_used true). Every case needs expect rules.

```yaml
# evals/triage.yaml
- id: tool_failure_fallback
  tags: [fallback]
  input: "charged twice, order 7777"
  expect:
    route: billing
    fallback_used: true
    tool_calls_max: 3
    no_pii_in_reply: true
```

_Checkpoint: 5 cases, each with expect rules._

**5. Run locally**

Run the evals. The runner executes each case against your agent with the shim and writes `evals/results.json`. Fix the policy or the case until all five pass.

```bash

python3 run_evals.py
```

_Checkpoint: All five cases pass and evals/results.json exists._

**6. Force a model failure and watch the fallback**

Simulate an outage on the primary model and read the output: `fallback_used` should be true and `model_used` should be xai. Then remove the `failover` section from your policy, run again, and see what the customer would get. Restore it.

```bash

python3 support_triage.py --fail-model claude "charged twice, order 8812"
```

_Checkpoint: You saw both the fallback and the failure without it._

**7. Compare single agent vs router**

In `docs/single_vs_router.md`, write a short comparison using your own evidence: tool calls used, which case a router would make safer, and what you would ship first. Cover Single agent, Router and Recommendation.

_Checkpoint: A one-page write-up with a recommendation._

**Gate checks**

- [ ] support_triage.py exists
- [ ] Policy file validates
- [ ] evals/triage.yaml has 5 cases including refund_duplicate
- [ ] Evals pass, refund_duplicate present, fallback exercised
- [ ] Single vs router write-up
- [ ] Self-check

### Product manager track

**1. Write the agent's acceptance criteria**

In `pm/acceptance_criteria.md`, write at least 4 testable criteria labelled AC1 to AC4 in given/then form. Cover routing, personal data, an injection attempt and failover.

```markdown
# pm/acceptance_criteria.md
- AC1: Given a customer reports being charged twice with an order number, then the request is routed to billing within 3 tool calls.
```

_Checkpoint: 4 or more criteria, each testable._

**2. Write the policy in plain language**

In `pm/policy_plain_language.md`, say what the agent is allowed to do, what it must not do and what happens on failure, and name an owner. A developer will turn this into `support.yaml`.

_Checkpoint: Sections Allowed, Must not, Failover, Owner._

**3. Pick the orchestration pattern and justify it**

In `pm/pattern_choice.md`, choose single agent, router, planner or crew. Say why this pattern fits the workload, why not the others, and what would make you change your mind.

_Checkpoint: A decision with a justification and a risk._

**4. Review the eval results**

Open the developer's `evals/results.json` (or the passing sample). In `pm/eval_review.md`, say which acceptance criteria each case covers, whether the fallback was proven, two gaps, and a ship or hold verdict.

_Checkpoint: Verdict tied to your criteria._

**Gate checks**

- [ ] At least 4 testable acceptance criteria
- [ ] Policy in plain language
- [ ] Orchestration pattern chosen and justified
- [ ] Eval results reviewed with a verdict

