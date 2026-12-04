#!/bin/bash
# usage: run.sh <case-name> <cwd> <cmd...>
# Clean environment, throwaway HOME, stubbed launchctl/crontab/gh/security/open/osascript first in PATH,
# and a sandbox that denies the real home (read and write), any write under /Users, and exec of the real
# launchctl/crontab/security. NET=0 additionally denies all network.
# Adapted from maccheck/run-upgrade.sh (same isolation idea, generic command).
set -euo pipefail
case_name="${1:?case}"; cwd="${2:?cwd}"; shift 2
base="$(cd "$(dirname "$0")/.." && pwd -P)"
real_home="${REAL_HOME_FOR_DENY:-$HOME}"
venv="<SCRATCH>/maccheck/venv/bin"
C="$base/cases/$case_name"
mkdir -p "$C/home" "$C/tmp"
profile="(version 1)(allow default)
(deny file-read* file-write* (subpath \"$real_home\"))
(deny file-write* (subpath \"/Users\"))
(deny process-exec (literal \"/bin/launchctl\") (literal \"/usr/bin/crontab\") (literal \"/usr/bin/security\") (literal \"/usr/bin/osascript\") (literal \"/usr/bin/open\"))"
[ "${NET:-1}" = 0 ] && profile="$profile
(deny network*)"
cd "$cwd"
exec /usr/bin/sandbox-exec -p "$profile" /usr/bin/env -i \
    HOME="$C/home" TMPDIR="$C/tmp" LANG=en_US.UTF-8 USER=tester LOGNAME=tester TERM=dumb \
    STUB_LOG="$C/stub-calls.log" \
    GIT_CONFIG_NOSYSTEM=1 GIT_TERMINAL_PROMPT=0 \
    GIT_AUTHOR_NAME=tester GIT_AUTHOR_EMAIL=tester@test.local GIT_COMMITTER_NAME=tester GIT_COMMITTER_EMAIL=tester@test.local \
    PATH="${EXTRA_PATH:+$EXTRA_PATH:}$base/tools/bin:$venv:$base/tools/brewbin:/usr/bin:/bin:/usr/sbin:/sbin" \
    ${EXTRA_ENV:-} \
    "$@"
