# isaac-mobile-manipulation

A TidyBot (mobile base with a 7-joint arm and a gripper) that drives to a table and picks up a cube: Nav2 plans the base motion in MuJoCo, an inverse-kinematics routine moves the arm. A second part replays the MuJoCo motion in Isaac Sim (RTX) so it can be drawn in a real-looking room.

## Status (read this first)

- **What runs:** the MuJoCo part runs on the CPU (ROS 2 Humble, Nav2, MuJoCo 3.x, software rendering). One clean run was kept after many reruns; the result file `result.json` says whether the cube ended on the target.
- **No learned policy.** The arm moves by scripted inverse kinematics. The base is driven by Nav2's Regulated Pure Pursuit controller (the default DWB controller stalled with this base).
- **Simplifications:** the holonomic base is treated as a differential-drive robot for Nav2; the lidar scan is simulated; the odometry is the true pose; the final base trim after Nav2 reaches the goal area is not Nav2.
- **Isaac part:** `isaac/` replays link poses computed from the MuJoCo log. Isaac does not simulate the robot, it only draws it, so nothing is physical there. The replay script was rewritten to place each link from the log and has **not been verified** in its current form; the earlier version left the robot static.
- **Not done:** picking by perception, a learned grasp, contact-based grasping in Isaac, a MoveIt version of the arm motion.

## Layout

| Path | What it is |
|---|---|
| `mujoco_nav2/run_demo.sh` | Starts the map server, Nav2 and the bridge, sends the goal, runs the pick, stops everything. `./run_demo.sh OUTDIR` |
| `mujoco_nav2/tidybot_scene.py`, `make_map.py` | The MuJoCo scene (table, cube) and the occupancy map made from it |
| `mujoco_nav2/bridge_tidybot.py`, `nav_pick.py`, `nav2_params.yaml` | ROS 2 bridge (simulated lidar, odometry, velocity commands), the goal and pick sequence, Nav2 settings |
| `mujoco_nav2/replay_render.py`, `mujoco_tidybot_demo.py` | Render the logged motion on the CPU, and a stand-alone MuJoCo version without Nav2 |
| `mujoco_nav2/stop77.sh` | Stops only the processes started under ROS domain 77 (this demo) |
| `isaac/tidybot_link_poses.py` | MuJoCo log to world poses for every body |
| `isaac/mujoco_replay_isaac.py` | Places the TidyBot links from those poses in Isaac Sim and renders (needs the TidyBot as USD) |

## Run

```bash
# needs a clone of MuJoCo Menagerie; optional folder of CC0 floor textures
export MENAGERIE_DIR=/path/to/mujoco_menagerie TEXTURE_DIR=/path/to/textures
./mujoco_nav2/run_demo.sh out                      # CPU, ROS 2 Humble with Nav2

# Isaac part (Isaac Sim python): convert the Menagerie TidyBot to USD first, for example with mujoco-usd-converter
python isaac/tidybot_link_poses.py out/qpos_log.csv link_poses.npz
python isaac/mujoco_replay_isaac.py --usd tidybot.usda --log out/qpos_log.csv --poses link_poses.npz --out replay [--env ENV_USD]
```

## Credits

- MuJoCo Menagerie `stanford_tidybot` (Stanford TidyBot): MIT for the base model, BSD for the arm and gripper parts; keep the licence files with any copy.
- MuJoCo (Apache-2.0), Nav2 and ROS 2 (Apache-2.0), mujoco-usd-converter.
- Poly Haven floor textures (CC0), if used.
- NVIDIA Isaac Sim 4.5 for the rendering in the Isaac part. Environments loaded from NVIDIA's asset server stay under NVIDIA's asset terms and are not part of this repository.

MIT licence for the scripts, see [LICENSE](LICENSE).
