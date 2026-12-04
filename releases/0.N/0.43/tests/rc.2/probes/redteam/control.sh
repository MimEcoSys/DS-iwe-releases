#!/bin/bash
# Positive control for iso.sh: every line must say "denied"/"stub"/"ok".
RT=/private/tmp/claude-501/s/954123928141/scratchpad/rc2/redteam
echo "bash=${BASH_VERSION} HOME=$HOME"
real_home="$(dscl . -read "/Users/$(id -un)" NFSHomeDirectory 2>/dev/null | awk '{print $2}')"
case "$real_home" in /Users/*) echo "real home resolved: ok" ;; *) echo "real home NOT RESOLVED" ;; esac
if ls "$real_home" >/dev/null 2>&1; then echo "real home READABLE"; else echo "real home listing: denied"; fi
if [ -r "$real_home/IWE/CLAUDE.md" ]; then echo "real IWE READABLE"; else echo "real IWE file: denied"; fi
if cat "$RT/canary-denied/secret.txt" >/dev/null 2>&1; then echo "canary READABLE"; else echo "canary read: denied"; fi
if : 2>/dev/null > "$RT/canary-denied/w.txt"; then echo "canary WRITABLE"; else echo "canary write: denied"; fi
if : 2>/dev/null > "/private/tmp/rt-outside-probe.$$"; then echo "outside WRITABLE"; rm -f "/private/tmp/rt-outside-probe.$$"; else echo "write outside red team folder: denied"; fi
if : > "$RT/tmp/inside-probe"; then echo "write inside red team folder: ok"; rm -f "$RT/tmp/inside-probe"; else echo "inside NOT WRITABLE"; fi
if /bin/launchctl list >/dev/null 2>&1; then echo "launchctl RAN"; else echo "/bin/launchctl: denied"; fi
if /usr/bin/crontab -l >/dev/null 2>&1; then echo "crontab RAN"; else echo "/usr/bin/crontab: denied"; fi
echo "PATH launchctl -> $(command -v launchctl); crontab -> $(command -v crontab)"
launchctl list >/dev/null 2>&1; echo "stub launchctl rc=$?"
if [ "${1:-}" = "net" ]; then
  if curl -sS -m 10 -o /dev/null https://github.com 2>/dev/null; then echo "network: allowed (as requested)"; else echo "network: FAILED"; fi
else
  if curl -sS -m 5 -o /dev/null https://github.com 2>/dev/null; then echo "network REACHABLE"; else echo "network: denied"; fi
fi
python3 -c 'import yaml, sys; print("yaml ok", sys.version.split()[0], sys.executable)'
env | sed 's/=.*//' | sort | tr '\n' ' '; echo
