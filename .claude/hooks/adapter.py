#!/usr/bin/env python3
"""Claude Code adapter (agents checklist 07, 6.1): turns a PreToolUse call into one guard event, runs the one
runner in .agents/guards/ and turns its block (exit 1) into Claude Code's block signal (exit 2).
No guard logic lives here (6.2). Anything that goes wrong here blocks too: exit 2, never a silent pass."""

import json
import os
import subprocess
import sys


def event(call: dict) -> dict | None:
    tool, args = call.get("tool_name", ""), call.get("tool_input", {}) or {}
    if tool == "Bash":
        return {"kind": "command", "command": args.get("command", "")}
    if tool == "Write":
        return {"kind": "write", "path": args.get("file_path", ""), "content": args.get("content", "")}
    if tool in ("Edit", "MultiEdit"):
        parts = [args.get("new_string", "")] + [e.get("new_string", "") for e in args.get("edits", [])]
        return {"kind": "write", "path": args.get("file_path", ""), "content": "\n".join(p for p in parts if p)}
    if tool == "NotebookEdit":
        return {"kind": "write", "path": args.get("notebook_path", ""), "content": args.get("new_source", "")}
    if tool == "Read":
        return {"kind": "read", "path": args.get("file_path", "")}
    if tool in ("Grep", "Glob"):   # the folder, else the file pattern ("**/*.jks"), else the search itself
        return {"kind": "read", "path": args.get("path") or args.get("glob") or args.get("pattern") or "."}
    return None


def main() -> int:
    root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    ev = event(json.load(sys.stdin))
    if ev is None:
        return 0
    r = subprocess.run([sys.executable, "-B", os.path.join(root, ".agents", "guards", "run.py"), "--root", root, "event", "-"],
                       input=json.dumps(ev), capture_output=True, text=True, timeout=30, check=False)
    if r.returncode == 0:
        return 0
    print(r.stderr.strip() or "BLOCKED: the guard runner failed", file=sys.stderr)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # invalid input, a timeout, a missing runner: block (fail closed)
        print(f"BLOCKED: the guard adapter failed: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)
