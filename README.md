# isaac-mobile-manipulation

A TidyBot (mobile base with a 7-joint arm and a gripper) that drives to a table and picks up a cube: Nav2 plans the base motion in MuJoCo, an inverse-kinematics routine moves the arm. A second part shows the MuJoCo motion in Isaac Sim (RTX), in a real-looking room.

![TidyBot picking a cube in a room](docs/tidybot_isaac_room.gif)

Robot renders in Isaac RTX, following a MuJoCo run. Isaac does not simulate the robot here, and nothing is learned.

## Demos

| Demo | What it really shows | Measured result |
|---|---|---|
| `mujoco_nav2/run_demo.sh` | Nav2 drives the TidyBot base to a table in MuJoCo, then a scripted inverse-kinematics arm picks the cube | One saved run (`result.json`): goal reached in 26.5 simulated s, cube placed at (0.992, 0.219), arm placement error under 2 mm in the logged IK check |
| `isaac/mujoco_replay_isaac.py` | The same motion drawn in Isaac RTX, link by link, in a room | None. Not verified in its current form. |
| `mujoco_nav2/mujoco_tidybot_demo.py` | Stand-alone MuJoCo pick without Nav2 | No result logged. |

## ROS 2 topics and TF

Provided by `mujoco_nav2/bridge_tidybot.py`, used by Nav2 (`use_sim_time:=true`, `ROS_DOMAIN_ID=77`):

| Topic | Type | Direction (from the robot) |
|---|---|---|
| `/clock` | Clock | out |
| `/odom` | Odometry, `odom` to `base_link` (true simulator pose) | out |
| `/scan` | LaserScan, frame `base_link` (simulated) | out |
| `/cmd_vel` | Twist (forward speed and turn rate) | in |
| `/arm_cmd` | String, from `nav_pick.py` | in |
| `/arm_status` | String | out |

TF: `odom` to `base_link` from the bridge; `map` to `odom` is a fixed identity transform started by `run_demo.sh`; the map comes from `map_server`. The Isaac part uses no ROS 2.

## Status (read this first)

- **What runs:** the MuJoCo part runs on the CPU (ROS 2 Humble, Nav2, MuJoCo 3.x, software rendering). One clean run was kept after many reruns; the result file `result.json` says whether the cube ended on the target.
- **No learned policy.** The arm moves by scripted inverse kinematics. The base is driven by Nav2's Regulated Pure Pursuit controller (the default DWB controller stalled with this base).
- **Simplifications:** the holonomic base is treated as a differential-drive robot for Nav2; the lidar scan is simulated; the odometry is the true pose; the final base trim after Nav2 reaches the goal area is not Nav2.
- **Isaac part:** `isaac/` places link poses computed from the MuJoCo log. Isaac does not simulate the robot, it only draws it, so nothing is physical there. The script was rewritten to place each link from the log and is **in progress**: it has not been verified in its current form, and the earlier version left the robot static.
- **Not done:** picking by perception, a learned grasp, contact-based grasping in Isaac, a MoveIt version of the arm motion.

## Layout

| Path | What it is |
|---|---|
| `mujoco_nav2/run_demo.sh` | Starts the map server, Nav2 and the bridge, sends the goal, runs the pick, stops everything. `./run_demo.sh OUTDIR` |
| `mujoco_nav2/tidybot_scene.py`, `make_map.py` | The MuJoCo scene (table, cube) and the occupancy map made from it |
| `mujoco_nav2/bridge_tidybot.py`, `nav_pick.py`, `nav2_params.yaml` | ROS 2 bridge (simulated lidar, odometry, velocity commands), the goal and pick sequence, Nav2 settings |
| `mujoco_nav2/mujoco_tidybot_demo.py` | A stand-alone MuJoCo version without Nav2 |
| `mujoco_nav2/stop77.sh` | Stops only the processes started under ROS domain 77 (this demo) |
| `isaac/tidybot_link_poses.py` | MuJoCo log to world poses for every body |
| `isaac/mujoco_replay_isaac.py` | Places the TidyBot links from those poses in Isaac Sim (RTX) (needs the TidyBot as USD) |

## Requirements

- **MuJoCo and Nav2 part (CPU):** Ubuntu 22.04, ROS 2 Humble with Nav2, Python 3.10, MuJoCo 3.x, and a clone of MuJoCo Menagerie for the TidyBot model.
- **Isaac part (optional):** an NVIDIA RTX GPU with 12 GB, about 15 GB of RAM, Isaac Sim 4.5, and the TidyBot converted to USD.

## Install

```bash
# ROS 2 Humble: follow docs.ros.org/en/humble, then the Nav2 packages
sudo apt install ros-humble-navigation2 ros-humble-nav2-bringup ros-humble-tf2-ros

git clone https://github.com/darshmenon/isaac-mobile-manipulation.git
git clone https://github.com/google-deepmind/mujoco_menagerie.git
python3 -m venv --system-site-packages env && . env/bin/activate      # keeps ROS python packages visible
pip install mujoco numpy pillow

# Isaac part only
pip install "isaacsim[all,extscache]==4.5.0" --extra-index-url https://pypi.nvidia.com
pip install mujoco-usd-converter          # converts the Menagerie TidyBot to USD
export OMNI_KIT_ACCEPT_EULA=YES
```

## Launch

**1. MuJoCo and Nav2 (CPU):**

```bash
cd isaac-mobile-manipulation
export MENAGERIE_DIR=/path/to/mujoco_menagerie
export TEXTURE_DIR=/path/to/textures      # optional folder of CC0 floor textures
source /opt/ros/humble/setup.bash
./mujoco_nav2/run_demo.sh out
```

The script starts the map server, Nav2 and the bridge under `ROS_DOMAIN_ID=77`, sends the goal, runs the arm pick, and stops what it started. It prints `result.json` at the end, which says whether the cube ended on the target. A run takes a few minutes. If something is left running afterwards, `./mujoco_nav2/stop77.sh` stops only the processes in domain 77.

**2. Isaac Sim part (optional):**

```bash
# convert the Menagerie TidyBot to USD first (see the mujoco-usd-converter docs), then, with the Isaac venv:
python isaac/tidybot_link_poses.py out/qpos_log.csv link_poses.npz
python isaac/mujoco_replay_isaac.py --usd tidybot.usda --log out/qpos_log.csv --poses link_poses.npz --out replay [--env ENV_USD]
```

## Troubleshooting

| Problem | Fix |
|---|---|
| `ros2` or `nav2_simple_commander` not found | Source `/opt/ros/humble/setup.bash` before activating the venv, and make the venv with `--system-site-packages`. |
| Nav2 never becomes active | See `out/nav2.log`. The script waits up to 90 s, then the goal request would be lost. Close other ROS 2 jobs or change `ROS_DOMAIN_ID`. |
| Black or empty MuJoCo images | The script sets `MUJOCO_GL=osmesa` (software rendering). Install `libosmesa6-dev` if it is missing. |
| Robot does not grasp the cube | The base must reach the pick pose; the final trim after Nav2 stops is part of the demo. Check the logs in `out/`. |
| Robot model not found | `MENAGERIE_DIR` must point at the Menagerie clone that contains `stanford_tidybot`. |
| Isaac part loads an empty robot | Convert the TidyBot to USD first and pass its path with `--usd`. |

## Credits

- MuJoCo Menagerie `stanford_tidybot` (Stanford TidyBot): MIT for the base model, BSD for the arm and gripper parts; keep the licence files with any copy.
- MuJoCo (Apache-2.0), [Nav2](https://github.com/ros-navigation/navigation2) and ROS 2 (Apache-2.0), mujoco-usd-converter. slam_toolbox and rtabmap_ros are not used here (see isaac-navigation).
- Poly Haven floor textures (CC0), if used.
- NVIDIA Isaac Sim 4.5 (RTX) for the rendering in the Isaac part. Environments loaded from NVIDIA's asset server stay under NVIDIA's asset terms and are not part of this repository.

MIT licence for the scripts, see [LICENSE](LICENSE).

## Works well with

| Repo | How |
|---|---|
| [pickplace-rl-mobile-manipulator](https://github.com/darshmenon/pickplace-rl-mobile-manipulator) | Gazebo and MuJoCo version |
| [isaac-navigation](https://github.com/darshmenon/isaac-navigation) | navigation in Isaac |
| [isaac-arms](https://github.com/darshmenon/isaac-arms) | arm scenes |

More robotics tools and stacks: [github.com/darshmenon](https://github.com/darshmenon?tab=repositories). If this helps you, a star on the repos you use is appreciated.
