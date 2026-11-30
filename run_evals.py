#!/usr/bin/env python3
"""Run evals/triage.yaml against the local triage agent and write evals/results.json.

Offline: uses the hermes_shim teaching shim and mock_mcp. No network, no API keys.
Usage: python3 run_evals.py [--policy P] [--evals E] [--out O]   (paths relative to this folder)
"""
import argparse
import json
from pathlib import Path

import yaml

import support_triage

ROOT = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policy")
    ap.add_argument("--evals")
    ap.add_argument("--out", default="evals/results.json")
    a = ap.parse_args()
    agent = support_triage.triage
    if a.policy:
        agent.policy_path = str(Path(a.policy).resolve())
        agent.base = Path("/")
        agent.load_policy()
    cases = (yaml.safe_load((ROOT / (a.evals or agent.evals_path)).read_text()) or {}).get("cases", [])
    results = []
    for c in cases:
        out = agent.run(c.get("input", ""), local=True, fail_model=(c.get("inject") or {}).get("fail_model"))
        results.append({"id": c["id"], "tags": c.get("tags", []), "input": c.get("input", ""),
                        "expect": c.get("expect", {}), "output": out})
    out_path = ROOT / a.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps({"cases": results}, indent=2))
    # score with the same rules the lab gate uses
    from score import score_case
    ok = 0
    for r in results:
        reasons = score_case(r)
        ok += not reasons
        print(("PASS " if not reasons else "FAIL ") + r["id"] + ("" if not reasons else "  <- " + "; ".join(reasons)))
    print(f"\n{ok}/{len(results)} cases pass. Wrote {a.out}. Upload it to the lab gate.")


if __name__ == "__main__":
    main()
