#!/usr/bin/env python3
"""Makes each tool's own settings from the tool-neutral source .agents/settings/permissions.json.
  gen_tool_settings.py          write .claude/settings.json
  gen_tool_settings.py --check  fail when .claude/settings.json differs from what this makes"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
src = json.loads((ROOT / ".agents/settings/permissions.json").read_text(encoding="utf-8"))


def claude() -> str:
    deny = [f"Read({p})" for p in src["read_deny"]] + [f"Bash({c}:*)" for c in src["command_deny"]]
    ask = [f"Bash({c}:*)" for c in src["command_ask"]]
    settings = {
        "$comment": "Made by .agents/settings/gen_tool_settings.py from .agents/settings/permissions.json; do not edit by hand.",
        "permissions": {"deny": deny, "ask": ask},
        "hooks": {"PreToolUse": [{"matcher": "Bash|Write|Edit|MultiEdit|NotebookEdit|Read|Grep|Glob",
                                  "hooks": [{"type": "command", "command": "python3 -B \"$CLAUDE_PROJECT_DIR/.claude/hooks/adapter.py\"", "timeout": 30}]}]},
    }
    return json.dumps(settings, indent=2, ensure_ascii=False) + "\n"


target = ROOT / ".claude/settings.json"
if "--check" in sys.argv:
    ok = target.exists() and target.read_text(encoding="utf-8") == claude()
    print(f"tool settings: {'current' if ok else 'STALE — run .agents/settings/gen_tool_settings.py'}")
    sys.exit(0 if ok else 1)
target.write_text(claude(), encoding="utf-8")
print(f"wrote {target.relative_to(ROOT)}")
