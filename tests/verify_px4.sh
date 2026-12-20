#!/usr/bin/env bash
# Launch sim/px4_sim.py (Isaac Sim + Pegasus + PX4 SITL) and check MAVLink telemetry.
#   verify_px4.sh        check telemetry, then leave the simulator open
#   verify_px4.sh --fly  also arm, take off, hover and land, then quit
# Set SIM_ARGS for px4_sim.py options, e.g. SIM_ARGS="--headless --robot Pegasus"
set -euo pipefail
: "${ISAACSIM_PATH:=$HOME/isaacsim}" "${PEGASUS_PATH:=$HOME/PegasusSimulator}" "${PX4_PATH:=$HOME/PX4-Autopilot}"
export ISAACSIM_PATH PX4_PATH
fly=no; [ "${1:-}" = --fly ] && { fly=yes; shift; }
here=$(cd "$(dirname "$0")" && pwd)
for f in "$ISAACSIM_PATH/python.sh" "$PEGASUS_PATH/extensions/pegasus.simulator" "$PX4_PATH/build/px4_sitl_default/bin/px4"; do
  [ -e "$f" ] || { echo "FAIL: missing $f (see setup.sh)"; exit 1; }
done
log="$here/verify_px4.log"
# Own process group, so cleanup also stops the PX4 process Pegasus starts.
setsid "$ISAACSIM_PATH/python.sh" "$here/../sim/px4_sim.py" ${SIM_ARGS:-} >"$log" 2>&1 &
sim=$!
trap 'kill -- -$sim 2>/dev/null || true' EXIT
"$ISAACSIM_PATH/python.sh" "$here/check_mavlink.py" "$@" &
check=$!
while kill -0 $check 2>/dev/null; do
  if ! kill -0 $sim 2>/dev/null; then
    kill $check 2>/dev/null || true
    echo "FAIL: Isaac Sim exited early. Last log lines:"; tail -n 30 "$log"; exit 1
  fi
  sleep 1
done
wait $check || { echo "See $log"; exit 1; }
if [ $fly = yes ]; then
  "$ISAACSIM_PATH/python.sh" "$here/fly_px4.py"
  exit
fi
echo "Simulator is still running; close its window to finish."
wait $sim || true
