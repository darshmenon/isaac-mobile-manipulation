"""Camera helpers for Isaac Sim stills: aim, distance from the real field of view, no debug rays, optional plain look for unpainted robots.
Needs nothing but the standard library; the Isaac objects are only touched through the methods named below.
Self-check on the CPU: python framing.py"""
import math


def look_at(eye, target):
    """Returns (pitch, yaw) in degrees for Isaac's Camera, which looks along +X; positive pitch looks down. Pass them as euler (0, pitch, yaw)."""
    dx, dy, dz = target[0] - eye[0], target[1] - eye[1], target[2] - eye[2]
    return math.degrees(math.atan2(-dz, math.hypot(dx, dy))), math.degrees(math.atan2(dy, dx))


def set_lens(cam, hfov_deg=70.0):
    """Wide lens so tall robots fit without the camera leaving a small room."""
    ap = float(cam.get_horizontal_aperture())
    cam.set_focal_length(ap / 2 / math.tan(math.radians(hfov_deg) / 2))


def fit_distance(cam, size, margin=1.35, floor=1.6):
    """size = (x, y, z) extents of the thing to frame, in metres. Returns the camera distance from its centre:
    the larger of the height fit and the width fit with `margin`, and at least `floor` times the largest side."""
    try:
        hfov = float(cam.get_horizontal_fov())
    except Exception:
        hfov = math.radians(47.0)
    if not (0.1 < hfov < 3.0):
        hfov = math.radians(47.0)
    w, h = cam.get_resolution()
    vfov = 2 * math.atan(math.tan(hfov / 2) * h / w)
    width = max(size[0], size[1]) * 1.15
    d = max(size[2] * margin / 2 / math.tan(vfov / 2), width * margin / 2 / math.tan(hfov / 2)) + max(size[0], size[1]) / 2
    return max(d, floor * max(size))


def orbit_eye(centre, distance, azimuth_deg, elevation_deg):
    a, e = math.radians(azimuth_deg), math.radians(elevation_deg)
    return [centre[0] + distance * math.cos(a) * math.cos(e), centre[1] + distance * math.sin(a) * math.cos(e), centre[2] + distance * math.sin(e)]


def hide_lidar(stage):
    """Switches off lidar prims so their debug ray drawing does not cover the picture (keep them for a SLAM image)."""
    n = 0
    for p in stage.Traverse():
        if "lidar" in str(p.GetPath()).lower() or "lidar" in p.GetTypeName().lower():
            if p.IsActive():
                p.SetActive(False); n += 1
    return n


def style_robot(stage, root_path, force=False):
    """Gives plain white or unpainted robots graphite and brushed steel parts with an orange accent on some links.
    Only runs when most meshes are white or have no material. Returns the number of meshes changed."""
    from pxr import Usd, UsdGeom, UsdShade, Sdf, Gf
    meshes = [p for p in Usd.PrimRange(stage.GetPrimAtPath(root_path)) if p.IsA(UsdGeom.Mesh)]

    def plain(m):
        try:
            mat = UsdShade.MaterialBindingAPI(m).ComputeBoundMaterial()[0]
            if not mat:
                return True
            for ch in mat.GetPrim().GetChildren():
                inp = UsdShade.Shader(ch).GetInput("diffuseColor")
                if inp and inp.Get() is not None:
                    return min(inp.Get()) > 0.8
            return False
        except Exception:
            return False
    flags = [plain(m) for m in meshes]
    if not meshes or (sum(flags) < 0.6 * len(meshes) and not force):
        return 0
    looks = [((0.10, 0.10, 0.12), 0.35, 0.45), ((0.72, 0.74, 0.78), 0.95, 0.28), ((0.55, 0.57, 0.60), 0.9, 0.35), ((0.95, 0.45, 0.08), 0.2, 0.4)]
    made = {}
    for k, (col, met, rough) in enumerate(looks):
        path = Sdf.Path(f"/World/Looks/robot_look_{k}")
        mat = UsdShade.Material.Define(stage, path); sh = UsdShade.Shader.Define(stage, path.AppendChild("shader")); sh.CreateIdAttr("UsdPreviewSurface")
        sh.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*col)); sh.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(met); sh.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(rough)
        mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(), "surface"); made[k] = mat
    n = 0
    for m, f in zip(meshes, flags):
        if not (f or force):
            continue
        h = abs(hash(str(m.GetParent().GetPath()))) % 12
        UsdShade.MaterialBindingAPI.Apply(m).Bind(made[3 if h == 0 else (0 if h % 3 == 0 else (1 if h % 3 == 1 else 2))], UsdShade.Tokens.strongerThanDescendants); n += 1
    return n


if __name__ == "__main__":
    class Cam:
        def get_horizontal_fov(self): return 1.2
        def get_resolution(self): return (1920, 1080)
    d1, d2 = fit_distance(Cam(), (0.6, 0.6, 1.2)), fit_distance(Cam(), (3.6, 2.4, 2.0))
    print("distance for a 1.2 m robot", round(d1, 2), "m; for a 3.6 m group", round(d2, 2), "m")
    assert 1.5 < d1 < 4 and d2 > d1
    print("pitch, yaw", [round(v, 1) for v in look_at((2, 0, 1), (0, 0, 0))])
