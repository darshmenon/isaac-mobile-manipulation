"""Computes world poses of every TidyBot body for each row of the MuJoCo log, so Isaac can just draw the links in place without simulating joints."""
"""python tidybot_link_poses.py qpos_log.csv link_poses.npz     (set MENAGERIE_DIR to your MuJoCo Menagerie clone)"""
import mujoco, numpy as np, os, sys
MEN = os.path.join(os.path.expanduser(os.environ.get("MENAGERIE_DIR", "mujoco_menagerie")), "stanford_tidybot")
m = mujoco.MjModel.from_xml_path(MEN + "/scene.xml"); d = mujoco.MjData(m)
log = np.loadtxt(sys.argv[1], delimiter=",", skiprows=0)
names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, i) for i in range(m.nbody)]
P = np.zeros((len(log), m.nbody, 3)); Q = np.zeros((len(log), m.nbody, 4))
for r, row in enumerate(log):
    d.qpos[:18] = row[1:19]; mujoco.mj_kinematics(m, d); P[r] = d.xpos; Q[r] = d.xquat
np.savez(sys.argv[2], names=np.array(names), parent=m.body_parentid, P=P, Q=Q)
print(len(log), "rows", m.nbody, "bodies", names[:12])
