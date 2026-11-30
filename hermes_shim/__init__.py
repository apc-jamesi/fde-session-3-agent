"""TEACHING SHIM. This is NOT the real `hermes` package.

It imitates the shape of the programme-deck sample (Agent, tool, mcp) with a deterministic, offline
fake model so you can practise the workflow with no network and no API keys. Do not infer the real
Hermes API, the Avtica Core policy format or AgentCore behaviour from this code.
"""
from .agent import Agent, tool  # noqa: F401
from .mcp import mcp, ToolError  # noqa: F401
