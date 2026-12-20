"""Pass only if PX4 is streaming live telemetry on its offboard UDP port.

LOCAL_POSITION_NED needs a converged EKF, so it proves that Isaac Sim's
sensor data is reaching PX4, not just that the PX4 process is alive. ATTITUDE
must be roughly level, because bad accelerometer data makes PX4 think the
parked drone is upside down.
"""
import argparse
import sys
import time

from pymavlink import mavutil

p = argparse.ArgumentParser()
p.add_argument("--port", type=int, default=14540)
p.add_argument("--timeout", type=float, default=600)
a = p.parse_args()

PX4 = mavutil.mavlink.MAV_AUTOPILOT_PX4
need = {"HEARTBEAT", "ATTITUDE", "LOCAL_POSITION_NED"}
seen = {}
tilted = None
link = mavutil.mavlink_connection(f"udpin:127.0.0.1:{a.port}")
print(f"Waiting up to {a.timeout:.0f}s for PX4 telemetry on UDP {a.port}...", flush=True)
end = time.monotonic() + a.timeout
while time.monotonic() < end and need - seen.keys():
    m = link.recv_match(type=list(need), blocking=True, timeout=1)
    if m is None or (m.get_type() == "HEARTBEAT" and m.autopilot != PX4):
        continue
    if m.get_type() == "ATTITUDE" and max(abs(m.roll), abs(m.pitch)) > 0.35:
        tilted = m
        continue
    if m.get_type() not in seen:
        print("  received", m, flush=True)
    seen[m.get_type()] = m

missing = need - seen.keys()
if missing:
    print("FAIL: no", ", ".join(sorted(missing)))
    if "ATTITUDE" in missing and tilted:
        print(f"PX4 thinks the drone is tilted: roll {tilted.roll:.2f}, pitch {tilted.pitch:.2f} rad")
    sys.exit(1)
print("PASS: PX4 is connected to the simulator and MAVLink telemetry is live.")
