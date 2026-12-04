#!/bin/bash
# Isolation wrapper for the rc.3 red team run.
# Usage: iso.sh [--net] [--bash5] <home> <cwd> -- <command...>
# - macOS sandbox: real home unreadable and unwritable; writes allowed only under the red team folder;
#   /bin/launchctl and /usr/bin/crontab cannot be executed; network denied unless --net.
# - clean environment, throwaway HOME, stubbed launchctl/crontab/systemctl first in PATH.
set -euo pipefail
RT=/private/tmp/claude-501/s/226582404783/scratchpad/rc3-redteam
net=0; bash5=0; emptyhome=0
while [ $# -gt 0 ]; do
  case "$1" in
    --net) net=1; shift ;;
    --bash5) bash5=1; shift ;;
    --empty-home) emptyhome=1; shift ;;
    *) break ;;
  esac
done
home="${1:?home}"; cwd="${2:?cwd}"; shift 2
[ "${1:-}" = "--" ] && shift
case "$(cd "$home" && pwd -P)" in "$RT"/*) ;; *) echo "iso: home outside red team folder" >&2; exit 97 ;; esac
case "$(cd "$cwd" && pwd -P)" in "$RT"/*) ;; *) echo "iso: cwd outside red team folder" >&2; exit 97 ;; esac
real_home="$(dscl . -read "/Users/$(id -un)" NFSHomeDirectory | awk '{print $2}')"

stubs="$RT/stubs"
mkdir -p "$stubs" "$RT/tmp"
for name in launchctl crontab systemctl; do
  printf '#!/bin/sh\necho "stub %s $*" >> "%s/logs/stub-calls.log"\nexit 1\n' "$name" "$RT" > "$stubs/$name"
  chmod +x "$stubs/$name"
done
cp "$RT/bin/mktemp-shim" "$stubs/mktemp"
# /usr/bin/git is the Xcode shim; it tries to write a cache into the per-user temp folder (denied here)
# and prints an error on every call. Call the real binary directly.
printf '#!/bin/sh\nexec /Applications/Xcode.app/Contents/Developer/usr/bin/git "$@"\n' > "$stubs/git"; chmod +x "$stubs/git"
# Calibration needs a HOME that is a real non-temp directory; /var/empty is read-only and holds nothing.
[ "$emptyhome" -eq 0 ] || home=/var/empty
if [ "$bash5" -eq 0 ]; then ln -sf /bin/bash "$stubs/bash"; else rm -f "$stubs/bash"; fi

netrule=""
[ "$net" -eq 1 ] || netrule='(deny network*)(allow network* (local unix))'
profile="(version 1)(allow default)
(deny file-read* file-write* (subpath \"$real_home\"))
(deny file-read* file-write* (subpath \"$RT/canary-denied\"))
(deny file-write* (subpath \"/\"))
(allow file-write* (subpath \"$RT\") (subpath \"/dev\"))
(deny file-write* (subpath \"$RT/canary-denied\"))
(deny process-exec (literal \"/bin/launchctl\") (literal \"/usr/bin/crontab\"))
$netrule"

cd "$cwd"
exec /usr/bin/sandbox-exec -p "$profile" /usr/bin/env -i \
  HOME="$home" TMPDIR="$RT/tmp" LANG=en_US.UTF-8 USER=rt-probe LOGNAME=rt-probe \
  GIT_CONFIG_NOSYSTEM=1 GIT_TERMINAL_PROMPT=0 GIT_CONFIG_GLOBAL="$home/.gitconfig" \
  PYTHONDONTWRITEBYTECODE=1 \
  PATH="$stubs:$RT/venv/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin" \
  "$@"
