#!/bin/bash
# Positive control of the isolation: every line must say "denied"/"stub"/fake path.
echo "bash=${BASH_VERSION} HOME=$HOME USER=$USER"
rh="$(dscl . -read "/Users/$(id -un)" NFSHomeDirectory 2>/dev/null | awk '{print $2}')"
if ls "$rh" >/dev/null 2>&1; then echo "real home READABLE"; else echo "real home listing: denied"; fi
if cat "$rh/.gitconfig" >/dev/null 2>&1; then echo "real gitconfig READABLE"; else echo "real gitconfig: denied"; fi
if ls "$rh/IWE" >/dev/null 2>&1; then echo "real IWE READABLE"; else echo "real IWE: denied"; fi
if touch "$rh/.rc2-probe" 2>/dev/null; then echo "real home WRITABLE"; rm -f "$rh/.rc2-probe"; else echo "real home write: denied"; fi
if touch /Users/Shared/.rc2-probe 2>/dev/null; then echo "/Users/Shared WRITABLE"; rm -f /Users/Shared/.rc2-probe; else echo "/Users/Shared write: denied"; fi
if /bin/launchctl list >/dev/null 2>&1; then echo "real launchctl RAN"; else echo "real launchctl: denied"; fi
if /usr/bin/crontab -l >/dev/null 2>&1; then echo "real crontab RAN"; else echo "real crontab: denied"; fi
if /usr/bin/security find-generic-password -s gh:github.com >/dev/null 2>&1; then echo "keychain READ"; else echo "real security: denied"; fi
for c in launchctl crontab gh security bash git jq python3 node claude codex; do printf '%s -> %s\n' "$c" "$(command -v $c || echo none)"; done | sed "s#$HOME#<HOME>#"
gh auth status >/dev/null 2>&1 && echo "gh AUTHENTICATED" || echo "gh: stub, not authenticated"
echo "git credential helpers: [$(git config --get-all credential.helper | paste -sd, -)]"
printf 'protocol=https\nhost=github.com\n\n' | git credential fill 2>&1 | grep -c '^password=' | sed 's/^/git credential fill password lines: /'
python3 -c 'import yaml, sys; print("yaml ok", sys.version.split()[0])'
env | grep -ci 'token\|key\|secret' | sed 's/^/env vars with token|key|secret in name or value: /'
if [ "${NETPROBE:-1}" = 1 ]; then curl -sI -m 10 https://github.com >/dev/null 2>&1 && echo "network: reachable" || echo "network: denied"; fi
