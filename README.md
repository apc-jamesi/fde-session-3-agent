# Session 3 starter kit: Architecting Agentic Solutions

> **TEACHING SHIM NOTICE.** Everything that imports `hermes_shim` is a **teaching shim** written for this kit. It is **not** the real `hermes` package. The policy file in `zone/policies/support.yaml` is an **illustrative** format, **not** the Avtica Core policy format. `mock_mcp/` is a **local fake** of an MCP-style billing server with synthetic data. Nothing here describes real Hermes, Avtica Core or Amazon Bedrock AgentCore behaviour beyond the programme deck. The sample in the deck is "illustrative; cohorts build against their own systems in the lab". No network, no API keys.

You build your first agent, **running locally**: a support triage agent with two tools, a policy file and five evals.

## Files

| Path | What it is |
| --- | --- |
| `support_triage.py` | The agent, written like the deck sample, using the shim. Run: `python3 support_triage.py "charged twice, order 8812"` |
| `zone/policies/support.yaml` | Policy for the agent. Starter is missing two sections (TODO). |
| `evals/triage.yaml` | Eval cases. Starter has `refund_duplicate`; you add four. |
| `run_evals.py`, `score.py` | Run the cases, write `evals/results.json`, print pass/fail. |
| `hermes_shim/` | TEACHING SHIM: `Agent`, `tool`, `mcp`, and a deterministic offline fake model with fallback. |
| `mock_mcp/` | Local fake billing server. Orders 8812 (duplicate charge), 8801, 8820, and 7777 (first lookup fails once). |
| `docs/single_vs_router.md` | Dev write-up. |
| `pm/*.md` | PM track templates. |

## Run it

```bash
python3 -m pip install pyyaml     # first time only
python3 run_evals.py              # starter run: refund_duplicate fails on PII until you fix the policy
python3 support_triage.py --fail-model claude "charged twice, order 8812"   # watch the fallback to xai
```

Python 3.9 or newer (version requirement TBC by trainers). Default is local. VPS option TBC: confirm with trainers whether learners may run on a VPS.

## How the shim behaves

- The fake models ("claude", "xai") use the same keyword rules, so runs are reproducible.
- A bare model includes the customer's email in replies. The policy layer redacts it only if `pii.redact_in_reply` is set.
- Instructions hidden in customer text are obeyed unless `untrusted_input.refuse_instruction_override` is set.
- `--fail-model claude` simulates an outage; the agent fails over to the fallback named in the policy.
- Tool calls are capped by `limits.tool_calls_max`; calls made before a failover still count.

## Definition of done

`evals/results.json` passes, includes `refund_duplicate` and a case tagged `fallback`, stays within the tool-call cap and leaks no personal data, and your single-vs-router write-up is in `docs/`.
