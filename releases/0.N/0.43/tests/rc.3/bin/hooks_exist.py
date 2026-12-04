"""List hook commands of an installed .claude/settings.json whose script file is missing. Usage: hooks_exist.py <workspace>"""
import json, os, re, sys
ws = sys.argv[1]
d = json.load(open(os.path.join(ws, ".claude/settings.json"), encoding="utf-8"))
total = missing = 0
for event, groups in d.get("hooks", {}).items():
    for g in groups:
        for h in g.get("hooks", []):
            cmd = h.get("command", "")
            for m in re.findall(r'(?:\$CLAUDE_PROJECT_DIR|"\$CLAUDE_PROJECT_DIR")?/?(\.claude/[\w./-]+\.(?:sh|py|pl))', cmd):
                total += 1
                if not os.path.isfile(os.path.join(ws, m)):
                    missing += 1
                    print("MISSING", event, m)
print("hook script references", total, "missing", missing)
print("permissions.allow", len(d.get("permissions", {}).get("allow", [])), "deny", len(d.get("permissions", {}).get("deny", [])), "ask", len(d.get("permissions", {}).get("ask", [])))
