#!/usr/bin/env python3
"""Claude Code adapter (agents checklist 07, 6.1): turns a PreToolUse call into one guard event, runs the one
runner in .agents/guards/ and turns its block (exit 1) into Claude Code's block signal (exit 2).
No guard logic lives here (6.2)."""

import json
import os
import subprocess
import sys

root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
call = json.load(sys.stdin)
tool, args = call.get("tool_name", ""), call.get("tool_input", {}) or {}
if tool == "Bash":
    event = {"kind": "command", "command": args.get("command", "")}
elif tool == "Write":
    event = {"kind": "write", "path": args.get("file_path", ""), "content": args.get("content", "")}
elif tool in ("Edit", "MultiEdit"):
    new = args.get("new_string", "") + "".join(e.get("new_string", "") for e in args.get("edits", []))
    event = {"kind": "write", "path": args.get("file_path", ""), "content": new}
elif tool == "NotebookEdit":
    event = {"kind": "write", "path": args.get("notebook_path", ""), "content": args.get("new_source", "")}
elif tool in ("Read", "Grep", "Glob"):
    event = {"kind": "read", "path": args.get("file_path") or args.get("path") or ""}
else:
    sys.exit(0)
if event.get("path") == "":
    sys.exit(0)
r = subprocess.run([sys.executable, "-B", os.path.join(root, ".agents", "guards", "run.py"), "--root", root, "event", "-"],
                   input=json.dumps(event), capture_output=True, text=True, timeout=30, check=False)
if r.returncode == 0:
    sys.exit(0)
print(r.stderr.strip() or "BLOCKED: the guard runner failed", file=sys.stderr)
sys.exit(2)
