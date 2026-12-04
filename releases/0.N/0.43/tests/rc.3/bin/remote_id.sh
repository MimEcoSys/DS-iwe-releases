#!/bin/bash
# Remote identity of the candidate, anonymous read-only GitHub API.
api=https://api.github.com/repos/TserenTserenov/FMT-exocortex-template
sha=c0bc2864793a597e242376ca03efa377427ac40b
date -u +%FT%TZ
git ls-remote https://github.com/TserenTserenov/FMT-exocortex-template.git 'refs/tags/v0.43.0-rc.3*' 'refs/tags/v0.43.0-rc.2*' refs/heads/main 'refs/heads/release/v0.43.0' 'refs/tags/v0.42.2*' 'refs/tags/v0.43.0' 'refs/tags/v0.43.0^{}'
echo "--- releases (latest 4)"
curl -sS -m 30 "$api/releases?per_page=4" | jq -r '.[] | [.tag_name, .prerelease, .draft, .target_commitish, .published_at] | @tsv'
echo "--- latest"
curl -sS -m 30 "$api/releases/latest" | jq -r '[.tag_name, .published_at] | @tsv'
echo "--- workflow runs on candidate sha"
curl -sS -m 30 "$api/actions/runs?head_sha=$sha&per_page=50" | jq -r '.workflow_runs[] | [.name, .event, .status, .conclusion, .head_branch, .head_sha[0:8], .id] | @tsv'
echo "--- check runs on candidate sha"
curl -sS -m 30 "$api/commits/$sha/check-runs?per_page=100" | jq -r '.check_runs[] | [.name, .status, .conclusion] | @tsv' | sort
