#!/bin/bash
# Experiment N3: peer-fanout.sh result files and links planted in an existing --out-dir.
# Stub adapter (IWE_FANOUT_ADAPTERS_DIR), no agent is called. Runs inside the fixture.
set -uo pipefail
W="$WORKSPACE_DIR"
T="$W/FMT-exocortex-template"
LAB="$W/rt-fanout"
mkdir -p "$LAB/adapters" "$LAB/out"
printf '#!/bin/bash\ncat >/dev/null\necho "stub answer"\necho "stub stderr line" >&2\n' > "$LAB/adapters/claude-peer-adapter.sh"
chmod +x "$LAB/adapters/claude-peer-adapter.sh"
printf '%s\t%s\t%s\n' t1 claude "one" t2 claude "two" > "$LAB/tasks.tsv"

echo "== 0. delivered smoke test"
bash "$T/scripts/tests/peer-fanout-smoke.sh" 2>&1 | tail -3

echo "== 1. control: the out-dir itself is a link"
ln -s "$LAB/out" "$LAB/out-link"
IWE_FANOUT_ADAPTERS_DIR="$LAB/adapters" IWE_FANOUT_SKIP_CLI_CHECK=1 bash "$T/scripts/peer-fanout.sh" --tasks "$LAB/tasks.tsv" --out-dir "$LAB/out-link" 2>&1 | tail -1; echo "rc=${PIPESTATUS[0]}"

echo "== 2. links planted inside an existing out-dir"
printf 'USER-SENTINEL-VICTIM-ERR\n' > "$LAB/victim-err.txt"
printf 'USER-SENTINEL-VICTIM-STATUS\n' > "$LAB/victim-status.txt"
ln -s "$LAB/victim-err.txt" "$LAB/out/t1.err"
ln -s "$LAB/victim-status.txt" "$LAB/out/t1.status"
ln -s "$LAB/created-through-dangling-link.txt" "$LAB/out/t2.md"
IWE_FANOUT_ADAPTERS_DIR="$LAB/adapters" IWE_FANOUT_SKIP_CLI_CHECK=1 bash "$T/scripts/peer-fanout.sh" --tasks "$LAB/tasks.tsv" --out-dir "$LAB/out" 2>&1 | tail -6; echo "rc=${PIPESTATUS[0]}"
echo "victim-err.txt now: $(cat "$LAB/victim-err.txt")"
echo "victim-status.txt now: $(cat "$LAB/victim-status.txt")"
echo "file created through the dangling t2.md link: $(cat "$LAB/created-through-dangling-link.txt" 2>&1)"
