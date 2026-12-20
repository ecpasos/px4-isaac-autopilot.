"""Arm, take off, hover and land through PX4 over MAVLink, checking each step.

The simulator must already be running (see verify_px4.sh --fly).
All waits use simulated time, because the simulator can run slower than real time.
"""
import math
import sys
import time

from pymavlink import mavutil

ALT = 3.0
mav = mavutil.mavlink
link = mavutil.mavlink_connection("udpin:127.0.0.1:14540", source_system=255)
state = {}
last_hb = 0.0


def pump(timeout=0.5):
    """Receive one message and keep PX4 supplied with ground-station heartbeats."""
    global last_hb
    if time.monotonic() - last_hb > 0.5 and link.target_system:
        link.mav.heartbeat_send(mav.MAV_TYPE_GCS, mav.MAV_AUTOPILOT_INVALID, 0, 0, 0)
        last_hb = time.monotonic()
    m = link.recv_match(blocking=True, timeout=timeout)
    if m is None:
        return
    if m.get_type() == "STATUSTEXT":
        print("  PX4:", m.text, flush=True)
    if m.get_type() == "HEARTBEAT" and m.autopilot != mav.MAV_AUTOPILOT_PX4:
        return
    state[m.get_type()] = m


def sim_time():
    return state["LOCAL_POSITION_NED"].time_boot_ms / 1000


def height():
    return -state["LOCAL_POSITION_NED"].z


def armed():
    return bool(state["HEARTBEAT"].base_mode & mav.MAV_MODE_FLAG_SAFETY_ARMED)


def wait(name, done, sim_seconds, wall_seconds=300):
    t0, w0 = sim_time(), time.monotonic()
    while not done():
        if sim_time() - t0 > sim_seconds or time.monotonic() - w0 > wall_seconds:
            print(f"FAIL {name} (height {height():.2f} m)\nRESULT: FAIL", flush=True)
            sys.exit(1)
        pump()
    print(f"PASS {name} (height {height():.2f} m, sim time {sim_time():.1f}s)", flush=True)


def command(cmd, *params):
    params = list(params) + [0] * (7 - len(params))
    state.pop("COMMAND_ACK", None)
    link.mav.command_long_send(link.target_system, 1, cmd, 0, *params)
    end = time.monotonic() + 10
    while time.monotonic() < end:
        pump()
        ack = state.get("COMMAND_ACK")
        if ack and ack.command == cmd:
            return ack.result == mav.MAV_RESULT_ACCEPTED
    return False


link.wait_heartbeat(timeout=60)
need = {"HEARTBEAT", "LOCAL_POSITION_NED", "GLOBAL_POSITION_INT"}
end = time.monotonic() + 120
while need - state.keys() and time.monotonic() < end:
    pump()
if need - state.keys():
    sys.exit(f"FAIL: no {need - state.keys()}\nRESULT: FAIL")

# PX4 refuses to arm until its position estimate is ready, so retry.
t0, w0 = sim_time(), time.monotonic()
while not command(mav.MAV_CMD_COMPONENT_ARM_DISARM, 1):
    if sim_time() - t0 > 60 or time.monotonic() - w0 > 240:
        sys.exit("FAIL arm: PX4 kept refusing\nRESULT: FAIL")
    hold = time.monotonic() + 2
    while time.monotonic() < hold:
        pump()
wait("arm", armed, 5)
sim0, wall0 = sim_time(), time.monotonic()

amsl = state["GLOBAL_POSITION_INT"].alt / 1000 + ALT
base = height()
nan = math.nan
if not command(mav.MAV_CMD_NAV_TAKEOFF, nan, 0, 0, nan, nan, nan, amsl):
    sys.exit("FAIL takeoff: command rejected\nRESULT: FAIL")
wait("takeoff", lambda: height() - base > ALT - 0.4, 40)

t0 = sim_time()
while sim_time() - t0 < 5:
    pump()
samples = []
t0 = sim_time()
while sim_time() - t0 < 10:
    pump()
    p = state["LOCAL_POSITION_NED"]
    samples.append((p.x, p.y, -p.z - base))
spread = [max(c) - min(c) for c in zip(*samples)]
mean_h = sum(s[2] for s in samples) / len(samples)
steady = max(spread) < 0.5 and abs(mean_h - ALT) < 0.5
print(f"{'PASS' if steady else 'FAIL'} hover (mean height {mean_h:.2f} m, drift x/y/z "
      f"{spread[0]:.2f}/{spread[1]:.2f}/{spread[2]:.2f} m over 10s)", flush=True)

if not command(mav.MAV_CMD_NAV_LAND, 0, 0, 0, nan, nan, nan, 0):
    sys.exit("FAIL land: command rejected\nRESULT: FAIL")
wait("land and disarm", lambda: not armed(), 60)
print(f"speed: {(sim_time() - sim0) / (time.monotonic() - wall0):.2f}x real time", flush=True)
print("RESULT:", "PASS" if steady else "FAIL", flush=True)
sys.exit(0 if steady else 1)
