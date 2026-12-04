#!/bin/bash
# Build an installed 0.42.2 fixture with synthetic user-owned sentinels. Usage: mk_old.sh <fixture-name>
set -uo pipefail
RT=/private/tmp/claude-501/s/226582404783/scratchpad/rc3-redteam
FX="$RT/fx/$1"
mkdir -p "$FX"; printf "[user]\n\tname = rt-probe\n\temail = rt-probe@test.invalid\n[init]\n\tdefaultBranch = main\n" > "$FX/.gitconfig"
git clone -q -c advice.detachedHead=false --branch v0.42.2 "$RT/cand" "$FX/FMT-exocortex-template" 2>/dev/null
git -C "$FX/FMT-exocortex-template" rev-parse HEAD
/bin/bash "$RT/bin/guarded.sh" "$FX" FMT-exocortex-template -- bash setup.sh --core > "$RT/logs/20-$1-setup-0.42.2.log" 2>&1
echo "setup 0.42.2 rc=$?"
# Synthetic user-owned sentinels (random bytes, no real content).
tok() { head -c 12 /dev/urandom | xxd -p; }
mkdir -p "$FX/extensions" "$FX/.codex"
printf '# USER-SENTINEL-EXT %s\n' "$(tok)" > "$FX/extensions/day-open.after.md"
printf '\n# USER-SENTINEL-PARAMS %s\nuser_sentinel_key: "%s"\n' "$(tok)" "$(tok)" >> "$FX/params.yaml"
printf '{"permissions":{"allow":["Bash(echo USER-SENTINEL-LOCAL-%s)"]}}\n' "$(tok)" > "$FX/.claude/settings.local.json"
printf '\n# USER-SENTINEL-CODEX-CONFIG %s\n' "$(tok)" >> "$FX/.codex/config.toml"
printf '# USER-SENTINEL-MEMORY %s\n' "$(tok)" > "$FX/memory/user_sentinel_note.md"
printf 'SYNTHETIC_API_KEY=sk-synthetic-%s\n' "$(tok)" > "$FX/.env"
printf '# USER-SENTINEL-STRATEGY %s\n' "$(tok)" > "$FX/DS-strategy/user-sentinel.md"
( cd "$FX" && find extensions params.yaml .claude/settings.local.json .codex/config.toml memory/user_sentinel_note.md .env DS-strategy/user-sentinel.md -type f -not -path '*/.git/*' -exec shasum -a 256 {} + | sort -k2 ) > "$RT/logs/20-$1-sentinels-before.txt"
grep -c . "$RT/logs/20-$1-sentinels-before.txt"
