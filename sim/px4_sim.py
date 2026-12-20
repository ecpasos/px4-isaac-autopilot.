"""One PX4-controlled drone in Isaac Sim. Pegasus starts PX4 automatically.

Run with: ~/isaacsim/python.sh sim/px4_sim.py [--headless] [--robot Iris] [--world "Box Room"]
"""
import argparse
import os

parser = argparse.ArgumentParser()
parser.add_argument("--headless", action="store_true")
parser.add_argument("--robot", default="Iris", help="Iris or Pegasus")
parser.add_argument("--world", default="Box Room", help="a name from pegasus.simulator.params")
args, _ = parser.parse_known_args()

from isaacsim import SimulationApp

app = SimulationApp({"headless": args.headless})

import omni.timeline
import omni.usd
from pegasus.simulator.logic.backends.px4_mavlink_backend import PX4MavlinkBackend, PX4MavlinkBackendConfig
from pegasus.simulator.logic.interface.pegasus_interface import PegasusInterface
from pegasus.simulator.logic.vehicles.multirotor import Multirotor, MultirotorConfig
from pegasus.simulator.params import ROBOTS, SIMULATION_ENVIRONMENTS

pg = PegasusInterface()
pg.initialize_world()
pg.load_environment(SIMULATION_ENVIRONMENTS[args.world])

# The world loads in the background. Starting physics before the floor exists
# drops the drone, and PX4 then starts up with a wrong idea of which way is up.
context = omni.usd.get_context()
for _ in range(30):
    app.update()
while context.get_stage_loading_status()[2] > 0:
    app.update()

config = MultirotorConfig()
config.backends = [
    PX4MavlinkBackend(
        PX4MavlinkBackendConfig(
            {
                "vehicle_id": 0,
                "px4_autolaunch": True,
                "px4_dir": os.environ.get("PX4_PATH", pg.px4_path),
                "px4_vehicle_model": pg.px4_default_airframe,
            }
        )
    )
]
Multirotor("/World/quadrotor", ROBOTS[args.robot], 0, [0.0, 0.0, 0.07], [0.0, 0.0, 0.0, 1.0], config=config)
for _ in range(10):
    app.update()

timeline = omni.timeline.get_timeline_interface()
timeline.play()
while app.is_running():
    app.update()
timeline.stop()
app.close()
