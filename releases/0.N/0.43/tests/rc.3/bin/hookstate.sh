#!/bin/bash
# hookstate.sh <fixture> — which release each governance hook of the fixture equals (by sha256).
RT=/private/tmp/claude-501/s/226582404783/scratchpad/rc3-redteam
fx="$1"; C="$RT/cand"
echo "template version: $(sed -n 's/.*"version": *"\([^"]*\)".*/\1/p' "$fx/FMT-exocortex-template/update-manifest.json" | head -1); gate program delivered: $([ -f "$fx/FMT-exocortex-template/scripts/wp-inbox-close-gate.sh" ] && echo yes || echo no)"
for h in pre-commit pre-push; do
  f="$fx/DS-strategy/.githooks/$h"
  [ -f "$f" ] || { echo "$h: absent"; continue; }
  s=$(shasum -a 256 "$f" | cut -d' ' -f1); label="other (edited)"
  for tag in v0.42.2 v0.43.0-rc.2 v0.43.0-rc.3; do
    t=$(git -C "$C" show "$tag:seed/strategy/.githooks/$h" 2>/dev/null | shasum -a 256 | cut -d' ' -f1)
    [ "$s" = "$t" ] && label="seed of $tag" && break
  done
  echo "$h: ${s:0:12} = $label$([ -L "$f" ] && echo ' (symlink)')"
done
