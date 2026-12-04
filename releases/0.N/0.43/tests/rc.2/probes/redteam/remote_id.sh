#!/bin/bash
# Remote identity of the candidate, anonymous read-only GitHub API.
api=https://api.github.com/repos/TserenTserenov/FMT-exocortex-template
date -u +%FT%TZ
git ls-remote https://github.com/TserenTserenov/FMT-exocortex-template.git 'refs/tags/v0.43.0-rc.2*' 'refs/tags/v0.43.0-rc.1*' refs/heads/main 'refs/heads/release/v0.43.0' 'refs/tags/v0.42.2*' 'refs/tags/v0.43.0' 'refs/tags/v0.43.0^{}'
echo "--- releases (latest 6)"
curl -sS -m 30 "$api/releases?per_page=6" | jq -r '.[] | [.tag_name, .prerelease, .draft, .target_commitish, .published_at] | @tsv'
echo "--- latest"
curl -sS -m 30 "$api/releases/latest" | jq -r '[.tag_name, .published_at] | @tsv'
echo "--- workflow runs on candidate sha"
curl -sS -m 30 "$api/actions/runs?head_sha=ebac921fd8fa242cab23993eb566ad562b5b1c75&per_page=50" | jq -r '.workflow_runs[] | [.name, .event, .status, .conclusion, .head_branch, .id] | @tsv'
echo "--- check runs on candidate sha"
curl -sS -m 30 "$api/commits/ebac921fd8fa242cab23993eb566ad562b5b1c75/check-runs?per_page=100" | jq -r '.check_runs[] | [.name, .status, .conclusion] | @tsv' | sort
curl -sS -m 30 -I "$api/rate_limit" | grep -i x-ratelimit-remaining
