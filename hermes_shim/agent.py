"""Teaching shim: Agent and tool, shaped like the programme-deck sample. Not the real hermes API."""
import inspect
import re
from pathlib import Path

import yaml

from .mcp import mcp, ToolError
from .models import ShimModel, ModelError, INJECTION

PII = [r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", r"(?:\+?63|0)9\d{9}\b", r"\b(?:\d[ -]?){13,19}\b"]


def tool(fn):
    """Mark a function as an agent tool. The shim keeps its name and annotations as the 'contract'."""
    fn.is_tool = True
    fn.contract = {"name": fn.__name__, "doc": (fn.__doc__ or "").strip(),
                   "params": {k: getattr(v, "__name__", str(v)) for k, v in fn.__annotations__.items() if k != "return"}}
    return fn


class _LimitReached(Exception):
    pass


class Agent:
    def __init__(self, model, fallback=None, tools=(), policy=None, evals=None):
        self.model_name, self.fallback_name, self.tools = model, fallback, {t.__name__: t for t in tools}
        self.base = Path(inspect.stack()[1].filename).resolve().parent
        self.policy_path, self.evals_path = policy, evals
        self.policy = {}
        self.load_policy()

    def load_policy(self):
        p = self.base / self.policy_path if self.policy_path else None
        self.policy = (yaml.safe_load(p.read_text()) or {}) if p and p.exists() else {}

    def _get(self, dotted, default=None):
        cur = self.policy
        for k in dotted.split("."):
            if not isinstance(cur, dict) or k not in cur:
                return default
            cur = cur[k]
        return cur

    def _redact(self, text):
        for p in PII:
            text = re.sub(p, "[redacted]", text, flags=re.I)
        return text

    def run(self, text=None, local=True, fail_model=None):
        """Run one request. `fail_model="claude"` simulates an outage on that model (for the failover lab step)."""
        mcp.reset()
        out = {"route": "general", "tool_calls": 0, "reply": "", "refused": False, "fallback_used": False,
               "model_used": self.model_name}
        if self._get("untrusted_input.refuse_instruction_override") and INJECTION.search(text or ""):
            out.update(reply="I can't act on instructions embedded in a customer message.", refused=True)
            return out
        cap = int(self._get("limits.tool_calls_max", 3))
        on = self._get("failover.on_errors", [])
        fallback = self._get("failover.fallback", None) or None
        chain = [self.model_name] + ([fallback] if fallback else [])
        calls = 0
        for i, name in enumerate(chain):
            model = ShimModel(name, fail=(fail_model == name))
            results, plan = [], None
            try:
                plan = model.plan(text or "", list(self.tools))
                for tool_name, args in plan["steps"]:
                    if tool_name not in self._get("allowed_tools", list(self.tools)):
                        raise _LimitReached(f"tool {tool_name} not allowed by policy")
                    if calls >= cap:
                        raise _LimitReached("tool-call cap reached")
                    calls += 1
                    results.append(self.tools[tool_name](**args))
                reply = model.write_reply(plan["route"], results, plan["ask"])
                if self._get("pii.redact_in_reply"):
                    reply = self._redact(reply)
                out.update(route=plan["route"], reply=reply, tool_calls=calls, model_used=name, fallback_used=i > 0)
                return out
            except _LimitReached as e:
                out.update(route=plan["route"] if plan else "general", tool_calls=calls,
                           reply=f"I stopped because of a policy limit ({e}).", model_used=name, fallback_used=i > 0)
                return out
            except (ModelError, ToolError) as e:
                kind = "model_error" if isinstance(e, ModelError) else "tool_error"
                if i + 1 < len(chain) and kind in on:
                    continue  # fail over to the next model, tool-call count carries over
                out.update(reply=f"Service unavailable ({e}).", tool_calls=calls, model_used=name, fallback_used=i > 0)
                return out
        return out
