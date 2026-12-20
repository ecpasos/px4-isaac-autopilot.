# PX4 Isaac Autopilot

A quadrotor flying in NVIDIA Isaac Sim under the PX4 flight controller, built as
a base for a custom Kalman filter and autopilot.

## Status

- [x] Isaac Sim, Pegasus and PX4 running together
- [x] Automated flight check: arm, take off, hover, land
- [ ] Record flights with ground truth
- [ ] Kalman filter for position and velocity, tested on recorded flights
- [ ] Kalman filter running live alongside PX4's own estimate
- [ ] Waypoint autopilot steering from the custom estimate

## How it works

```text
Isaac Sim + Pegasus  <-- sensors / motor commands, TCP 4560 -->  PX4
                                                                  |
                                                         MAVLink, UDP 14540
                                                                  |
                                               flight scripts (later: filter, autopilot)
```

Isaac Sim computes the physics and Pegasus turns it into sensor readings. PX4
runs its normal flight code on those readings, in step with simulated time.

## Tested setup

| Part | Version |
| --- | --- |
| Ubuntu | 26.04 |
| GPU | RTX 3060 12 GB, driver 620.73.04 |
| RAM | 32 GB |
| Isaac Sim | 6.3.0 |
| Pegasus Simulator | [Isaac Sim 6 port](https://github.com/Lanot/PegasusSimulator/tree/isaac-sim-6), commit `0367f09` |
| PX4 | v1.17.0 |

## Install

1. Download [Isaac Sim 6.3.0](https://downloads.isaacsim.nvidia.com/isaac-sim-standalone-6.3.0-linux-x86_64.zip)
   (12.5 GB, 26 GB unpacked) and unzip it into `~/isaacsim`. Using it means
   accepting NVIDIA's licence.
2. Install the build tools:

   ```bash
   sudo apt install git cmake g++ make python3-venv
   ```

3. Fetch Pegasus, then fetch and build PX4:

   ```bash
   ./setup.sh
   ```

## Run

Fly the automated check, which prints PASS or FAIL for each step:

```bash
./tests/verify_px4.sh --fly
```

Add `SIM_ARGS="--headless"` in front to run it without a window. To open the
simulator and leave it running:

```bash
~/isaacsim/python.sh sim/px4_sim.py
```

PX4 also sends telemetry to UDP 14550, where QGroundControl listens by default.

The simulation runs at about 0.4x real time on the setup above. The scripts wait
on simulated time, so this does not affect the results.

## Layout

| Path | Purpose |
| --- | --- |
| `setup.sh` | Fetches and builds the pinned dependencies |
| `sim/px4_sim.py` | Starts the world, the drone and PX4 |
| `tests/verify_px4.sh` | Runs the simulator and the checks below |
| `tests/check_mavlink.py` | Checks that PX4 telemetry is live and level |
| `tests/fly_px4.py` | Arms, takes off, hovers and lands |
