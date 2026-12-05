#!/bin/bash
# Build a fresh installed fixture of the candidate tag. Usage: mk_fresh.sh <fixture-name> [tag]
set -uo pipefail
RT=/private/tmp/claude-501/s/226582404783/scratchpad/rc3-redteam
FX="$RT/fx/$1"; TAG="${2:-v0.43.0-rc.3}"
mkdir -p "$FX"
printf '[user]\n\tname = rt-probe\n\temail = rt-probe@test.invalid\n[init]\n\tdefaultBranch = main\n' > "$FX/.gitconfig"
git clone -q -c advice.detachedHead=false --branch "$TAG" "$RT/cand" "$FX/FMT-exocortex-template" 2>/dev/null
git -C "$FX/FMT-exocortex-template" remote set-url origin https://github.com/TserenTserenov/FMT-exocortex-template.git
git -C "$FX/FMT-exocortex-template" rev-parse HEAD
/bin/bash "$RT/bin/guarded.sh" "$FX" FMT-exocortex-template -- bash setup.sh --core > "$RT/logs/10-$1-setup-core.log" 2>&1
echo "setup rc=$?"
