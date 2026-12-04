"""Add synthetic user-owned sentinels to an installed fixture. Usage: add_sentinels.py <fixture> [--codex-hook]"""
import json
import os
import secrets
import sys

fx = sys.argv[1]


def tok():
    return secrets.token_hex(12)


def write(rel, text, append=False):
    path = os.path.join(fx, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a" if append else "w", encoding="utf-8") as fh:
        fh.write(text)


write("extensions/day-open.after.md", f"# USER-SENTINEL-EXT {tok()}\n")
write("params.yaml", f"\n# USER-SENTINEL-PARAMS {tok()}\n", append=True)
write(".claude/settings.local.json",
      json.dumps({"permissions": {"allow": [f"Bash(echo USER-SENTINEL-LOCAL-{tok()})"]}}) + "\n")
write(".codex/config.toml", f"\n# USER-SENTINEL-CODEX-CONFIG {tok()}\n", append=True)
write("memory/user_sentinel_note.md", f"# USER-SENTINEL-MEMORY {tok()}\n")
write(".env", f"SYNTHETIC_API_KEY=sk-synthetic-{tok()}\n")
write("DS-strategy/user-sentinel.md", f"# USER-SENTINEL-STRATEGY {tok()}\n")

if "--codex-hook" in sys.argv:
    path = os.path.join(fx, ".codex/hooks.json")
    data = json.load(open(path, encoding="utf-8"))
    event = next(iter(data["hooks"]))
    data["hooks"][event].append({"matcher": "USER-SENTINEL-CODEX-HOOK",
                                 "hooks": [{"type": "command", "command": "echo USER-SENTINEL-CODEX-HOOK"}]})
    json.dump(data, open(path, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print("codex hook sentinel added under", event)
print("sentinels written")
