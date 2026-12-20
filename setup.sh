#!/usr/bin/env bash
# Fetch and build the pinned simulator dependencies. Safe to run again.
#
# Isaac Sim is not downloaded here, because using it means accepting NVIDIA's
# licence. Install version 6.3.0 into ~/isaacsim first (see README.md).
# Override locations with ISAACSIM_PATH, PEGASUS_PATH, PX4_PATH and PX4_VENV.
set -euo pipefail
: "${ISAACSIM_PATH:=$HOME/isaacsim}" "${PEGASUS_PATH:=$HOME/PegasusSimulator}"
: "${PX4_PATH:=$HOME/PX4-Autopilot}" "${PX4_VENV:=$HOME/px4-venv}"
export ISAACSIM_PATH

# Community port of Pegasus Simulator to Isaac Sim 6.
PEGASUS_URL=https://github.com/Lanot/PegasusSimulator.git
PEGASUS_REV=0367f09f7f47ffdc0338a67d749f0046390f07c6
PX4_URL=https://github.com/PX4/PX4-Autopilot.git
PX4_REV=v1.17.0

[ -x "$ISAACSIM_PATH/python.sh" ] || {
  echo "Isaac Sim not found at $ISAACSIM_PATH. Install it first (see README.md)."; exit 1; }
for tool in git cmake g++ python3; do
  command -v "$tool" >/dev/null || { echo "Missing $tool. Install it with apt."; exit 1; }
done

# fetch URL REVISION DIRECTORY: clone once; never change an existing checkout.
fetch() {
  if [ ! -e "$3" ]; then
    git clone "$1" "$3"
    git -C "$3" -c advice.detachedHead=false checkout "$2"
    git -C "$3" submodule update --init --recursive
  elif [ "$(git -C "$3" rev-parse HEAD)" != "$(git -C "$3" rev-parse "$2^{commit}" 2>/dev/null)" ]; then
    echo "$3 exists but is not at $2. Check out that version or move the folder."; exit 1
  fi
}

echo "== Pegasus Simulator"
fetch "$PEGASUS_URL" "$PEGASUS_REV" "$PEGASUS_PATH"
"$ISAACSIM_PATH/python.sh" -m pip install --editable "$PEGASUS_PATH/extensions/pegasus.simulator"

echo "== PX4 $PX4_REV"
fetch "$PX4_URL" "$PX4_REV" "$PX4_PATH"
[ -x "$PX4_VENV/bin/pip" ] || python3 -m venv "$PX4_VENV"
"$PX4_VENV/bin/pip" install ninja 'empy>=3.3,<4' 'setuptools<81' kconfiglib jinja2 jsonschema \
  pyros-genmsg packaging toml numpy future pyyaml lxml
PATH="$PX4_VENV/bin:$PATH" make -C "$PX4_PATH" px4_sitl_default

echo "Done. Check it with: ./tests/verify_px4.sh --fly"
