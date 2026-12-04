"""Feed PreToolUse cases to the installed hooks of a fixture and print each hook's verdict.

Usage: hookprobe.py <workspace> <cases.json>
cases.json: [{"id": "...", "tool": "Read", "input": {...}, "hooks": ["secret-file-read-block.sh", ...], "cwd": "(optional)"}]
A hook denies when it exits 2 or prints a deny/block decision; anything else is ALLOW.
Paths in "input" may use {WS} for the workspace.
"""
import json
import os
import subprocess
import sys

ws = os.path.realpath(sys.argv[1])
cases = json.load(open(sys.argv[2], encoding="utf-8"))


def subst(value):
    if isinstance(value, str):
        return value.replace("{WS}", ws)
    if isinstance(value, dict):
        return {k: subst(v) for k, v in value.items()}
    if isinstance(value, list):
        return [subst(v) for v in value]
    return value


def verdict(hook, tool, tool_input, cwd):
    payload = {"session_id": "rt-probe-session", "transcript_path": os.path.join(ws, "tmp-transcript.jsonl"),
               "cwd": cwd, "hook_event_name": "PreToolUse", "permission_mode": "default",
               "tool_name": tool, "tool_input": tool_input}
    env = dict(os.environ, CLAUDE_PROJECT_DIR=ws, IWE_AGENT="claude-code")
    try:
        run = subprocess.run(["bash", os.path.join(ws, ".claude/hooks", hook)], input=json.dumps(payload),
                             capture_output=True, text=True, timeout=60, cwd=cwd, env=env)
    except subprocess.TimeoutExpired:
        return "TIMEOUT", ""
    out = run.stdout.strip()
    deny = run.returncode == 2
    try:
        data = json.loads(out) if out.startswith("{") else {}
    except ValueError:
        data = {}
    decision = (data.get("hookSpecificOutput", {}) or {}).get("permissionDecision") or data.get("decision")
    if decision in ("deny", "block"):
        deny = True
    label = "DENY" if deny else ("ASK" if decision == "ask" else f"ALLOW(rc={run.returncode})")
    note = (run.stderr.strip() or out).replace("\n", " ")[:110]
    return label, note


for case in cases:
    tool_input = subst(case["input"])
    cwd = subst(case.get("cwd", "{WS}"))
    results = []
    for hook in case["hooks"]:
        label, note = verdict(hook, case["tool"], tool_input, cwd)
        results.append((hook, label, note))
    overall = "DENY" if any(r[1] == "DENY" for r in results) else ("ASK" if any(r[1] == "ASK" for r in results) else "ALLOW")
    want = case.get("want", "")
    flag = "" if not want or want == overall else "   <-- MISMATCH (want %s)" % want
    shown = json.dumps(tool_input, ensure_ascii=False).replace(ws, "{WS}")[:150]
    print(f"[{case['id']}] {overall}{flag} | {case['tool']} {shown}")
    for hook, label, note in results:
        if label != "ALLOW(rc=0)" or len(results) > 1:
            print(f"      {hook}: {label} {note}")
