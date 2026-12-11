#!/usr/bin/env bash
# Run MAGI-2 takes, each with its own 3D video ref (edit/vref_<G>.mp4), in parallel; then rescue any job hfgen
# stopped waiting for (MAGI can take >20 min). usage: tools/magi_run.sh SLUG B C D  (needs open ledger lines + the owner's OK)
set -u
cd "$(dirname "$0")/.."
S=$1; shift
one() {
  G=$1; LOG=/tmp/magi_run_${S}_$G.log; : > "$LOG"
  python3 -I tools/takegen.py "$S" --yes "$G" --rung R3 --model magi_2 --video-ref "edit/vref_$G.mp4" >> "$LOG" 2>&1 || true
  J=$(grep -o "timed out waiting for job [0-9a-f-]*" "$LOG" | awk '{print $NF}' | head -1)
  if [ -n "$J" ]; then
    higgsfield generate wait "$J" --timeout 60m --interval 20s >> "$LOG" 2>&1
    URL=$(higgsfield generate get "$J" 2>&1 | grep -o "https://[^ ]*$J[^ ]*\.mp4" | head -1)
    N=$(ls projects/$S/takes/${G}-r3-magi-vref-t*.mp4 2>/dev/null | wc -l); N=$((N+1))
    [ -n "$URL" ] && curl -s -o "projects/$S/takes/${G}-r3-magi-vref-t$N.mp4" "$URL" && echo "rescued $J -> ${G}-r3-magi-vref-t$N.mp4" >> "$LOG"
  fi
  echo "--- done" >> "$LOG"
}
for G in "$@"; do one "$G" & sleep 2; done
wait
