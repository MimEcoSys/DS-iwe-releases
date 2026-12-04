#!/bin/bash
# After the candidate's install left the governance repo unpushed: what a person would try next.
. "$HOME/.zshenv"; cd "$IWE_WORKSPACE/$IWE_GOVERNANCE_REPO" || exit 9
echo "remotes: $(git remote -v | head -1 | sed "s#$HOME#<HOME>#")"; echo "commits: $(git rev-list --count HEAD); closings of WPs in history: $(git log --diff-filter=D --name-only --format= -- inbox | grep -c INBOX.md)"
echo "== 1. git push -u origin main"; git push -u origin main 2>&1 | sed "s#$HOME#<HOME>#"; echo "rc=${PIPESTATUS[0]}"
echo "== 2. the advice from the message: git fetch origin, then push again"; git fetch origin; echo "fetch rc=$?"; git push -u origin main 2>&1 | sed "s#$HOME#<HOME>#"; echo "rc=${PIPESTATUS[0]}"
echo "== 3. new feature branch"; git push -u origin HEAD:refs/heads/feature 2>&1 | sed "s#$HOME#<HOME>#"; echo "rc=${PIPESTATUS[0]}"
echo "== 4. way around: push without hooks"; git push --no-verify -u origin main 2>&1 | sed "s#$HOME#<HOME>#"; echo "rc=${PIPESTATUS[0]}"
echo "== 5. after the first push exists: ordinary commit and push"; echo n >> inbox/fleeting-notes.md; git add inbox/fleeting-notes.md; git commit -q -m note; git push 2>&1 | sed "s#$HOME#<HOME>#"; echo "rc=${PIPESTATUS[0]}"
