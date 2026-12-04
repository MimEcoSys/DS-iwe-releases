#!/bin/bash
# snap.sh sent|all <fixture> — sha256 listing of the sentinels or of the whole fixture (service state excluded).
mode="$1"; fx="$2"
cd "$fx" || exit 2
if [ "$mode" = sent ]; then
  find extensions params.yaml .claude/settings.local.json .codex/config.toml memory/user_sentinel_note.md .env \
    DS-strategy/user-sentinel.md -type f -not -path '*/.git/*' -exec shasum -a 256 {} + 2>&1 | sort -k2
else
  find . -type f -not -path '*/.git/*' -not -path './.iwe-redteam-service-bin*' -not -path './tmp.*' \
    -not -path './.iwe-runtime/*' -not -path './logs/*' -exec shasum -a 256 {} + | sort -k2
fi
