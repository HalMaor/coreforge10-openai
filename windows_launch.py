#!/usr/bin/env python3
"""Windows entry point for the local, seal-checking MCP onboarding bridge."""
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "server"))
from cf10_mcp_bridge import serve

if __name__ == "__main__":
    os.environ.update(CF10_AGENT_CLIENT="gpt-codex", CF10_REQUIRE_SEAL="1")
    serve()
