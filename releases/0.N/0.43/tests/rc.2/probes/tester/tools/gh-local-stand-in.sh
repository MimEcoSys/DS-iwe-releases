#!/bin/bash
# Local stand-in for an authenticated GitHub CLI: no network, no account. "GitHub" is a folder of bare
# repositories under $HOME/fake-github. `repo create --source=. --push` does what the real CLI does after
# creating the repository: adds the remote "origin" and runs `git push --set-upstream origin HEAD`.
echo "ghlocal $*" >> "${STUB_LOG:-/dev/null}"
G="$HOME/fake-github"
case "$1 $2" in
  "auth status") exit 0 ;;
  "repo view") [ -d "$G/$3.git" ] && { echo '{"name":"x"}'; exit 0; }; echo "GraphQL: Could not resolve to a Repository" >&2; exit 1 ;;
  "repo create")
    mkdir -p "$G/$(dirname "$3")"; git init -q --bare "$G/$3.git" || exit 1
    git remote add origin "$G/$3.git" || exit 1
    git push --set-upstream origin HEAD; rc=$?
    echo "ghlocal push rc=$rc" >> "${STUB_LOG:-/dev/null}"
    exit $rc ;;
  *) exit 1 ;;
esac
