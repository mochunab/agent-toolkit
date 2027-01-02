"""Measure a 3D humanoid walk against the normal range of 7 real women (Van Criekinge et al. 2023, CC0)
and optionally calm down exaggerated (catwalk / swagger) motion in Blender.

Usage:
  blender -b --python-exit-code 1 -P walk_check.py -- model.fbx OUT [--fix] [--start F0] [--end F1] [--armature NAME] [--save-glb]
  model.fbx / .glb / .blend  rigged walk animation (Rocketbox Bip01, Mixamo, standard Hips/LeftUpLeg, Rigify)
  OUT                        folder for report.json, before/after pictures, and (with --fix) walk_fixed.blend
"""
import argparse, json, math, re, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Quaternion, Vector

# Range of 7 young women (21-25 yrs, 52 double steps, Van Criekinge et al. 2023, CC0)
WOMEN = {
    "two_steps_sec":    ("두 걸음 시간 (초)",      0.96,  1.09,  1.04),
    "two_steps_m":      ("두 걸음 길이 (m)",       1.19,  1.38,  1.29),
    "pelvis_side_cm":   ("골반 좌우 흔들림 (cm)",  2.6,   3.9,   3.2),
    "shoulder_side_cm": ("어깨 좌우 흔들림 (cm)",  2.1,   3.7,   3.0),
    "pelvis_bob_cm":    ("골반 위아래 흔들림 (cm)", 2.9,  4.7,   3.6),
    "pelvis_turn_deg":  ("골반 회전 각도 (도)",    6.7,  17.7,  11.0),
    "pelvis_tilt_deg":  ("골반 기울기 각도 (도)",  4.6,  12.2,   8.0),
    "arm_swing_deg":    ("윗팔 흔드는 각도 (도)", 22.7,  38.8,  30.5),
    "knee_bend_deg":    ("무릎 최대 굽힘 (도)",   58.9,  67.6,  64.0),
    "foot_width_cm":    ("두 발 사이 폭 (cm)",     4.3,  10.2,   7.5),
}

BONE_PATTERNS = {
    "hips":        [r"^hips$", r"pelvis$", r"mixamorig.*hips$", r"root.*hips$"],
    "spine":       [r"spine2$", r"spine1$", r"chest$", r"upperchest$", r"spine$"],
    "head":        [r"(?:^|[\s:._-])head$"],
    "l_thigh":     [r"(?:^|[\s:._-])l(?:eft)?[\s._-]*up[\s._-]*leg$", r"(?:^|[\s:._-])l(?:eft)?[\s._-]*thigh$", r"thigh[\s._-]*l$"],
    "r_thigh":     [r"(?:^|[\s:._-])r(?:ight)?[\s._-]*up[\s._-]*leg$", r"(?:^|[\s:._-])r(?:ight)?[\s._-]*thigh$", r"thigh[\s._-]*r$"],
    "l_shin":      [r"(?:^|[\s:._-])l(?:eft)?[\s._-]*leg$", r"(?:^|[\s:._-])l(?:eft)?[\s._-]*calf$", r"(?:^|[\s:._-])l(?:eft)?[\s._-]*shin$", r"shin[\s._-]*l$"],
    "r_shin":      [r"(?:^|[\s:._-])r(?:ight)?[\s._-]*leg$", r"(?:^|[\s:._-])r(?:ight)?[\s._-]*calf$", r"(?:^|[\s:._-])r(?:ight)?[\s._-]*shin$", r"shin[\s._-]*r$"],
    "l_foot":      [r"(?:^|[\s:._-])l(?:eft)?[\s._-]*foot$", r"foot[\s._-]*l$"],
    "r_foot":      [r"(?:^|[\s:._-])r(?:ight)?[\s._-]*foot$", r"foot[\s._-]*r$"],
    "l_arm":       [r"(?:^|[\s:._-])l(?:eft)?[\s._-]*upper[\s._-]*arm$", r"(?:^|[\s:._-])l(?:eft)?[\s._-]*arm$", r"upper_?arm[\s._-]*l$"],
    "r_arm":       [r"(?:^|[\s:._-])r(?:ight)?[\s._-]*upper[\s._-]*arm$", r"(?:^|[\s:._-])r(?:ight)?[\s._-]*arm$", r"upper_?arm[\s._-]*r$"],
    "l_forearm":   [r"(?:^|[\s:._-])l(?:eft)?[\s._-]*fore[\s._-]*arm$", r"forearm[\s._-]*l$"],
    "r_forearm":   [r"(?:^|[\s:._-])r(?:ight)?[\s._-]*fore[\s._-]*arm$", r"forearm[\s._-]*r$"],
    "l_hand":      [r"(?:^|[\s:._-])l(?:eft)?[\s._-]*hand$", r"hand[\s._-]*l$"],
    "r_hand":      [r"(?:^|[\s:._-])r(?:ight)?[\s._-]*hand$", r"hand[\s._-]*r$"],
}


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("src")
    p.add_argument("out")
    p.add_argument("--fix", action="store_true", help="Calm exaggerated walk channels into the 7-women range")
    p.add_argument("--start", type=int)
    p.add_argument("--end", type=int)
    p.add_argument("--armature")
    p.add_argument("--save-glb", action="store_true")
    p.add_argument("--size", type=int, default=600)
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:])


def load_scene(src: Path, arm_name: str | None):
    ext = src.suffix.lower()
    if ext == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(src.resolve()))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if ext == ".fbx":
            bpy.ops.import_scene.fbx(filepath=str(src.resolve()))
        elif ext in (".glb", ".gltf"):
            bpy.ops.import_scene.gltf(filepath=str(src.resolve()))
        else:
            sys.exit(f"Unsupported format: {ext} (use .fbx, .glb, .gltf, or .blend)")
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    if not arms:
        sys.exit("No armature found in file")
    if arm_name:
        arm = next((o for o in arms if o.name == arm_name), None)
        if not arm:
            sys.exit(f"Armature {arm_name!r} not found (available: {[o.name for o in arms]})")
    else:
        arm = next((o for o in arms if o.animation_data and o.animation_data.action), arms[0])
    if not (arm.animation_data and arm.animation_data.action):
        sys.exit(f"Armature {arm.name!r} has no animation action")
    return arm


def map_bones(arm):
    names = [b.name for b in arm.pose.bones]
    out = {}
    for role, pats in BONE_PATTERNS.items():
        found = None
        for pat in pats:
            rx = re.compile(pat, re.I)
            for n in names:
                if rx.search(n.strip()):
                    found = n
                    break
            if found:
                break
        if found:
            out[role] = found
    req = ("hips", "l_thigh", "r_thigh", "l_shin", "r_shin", "l_foot", "r_foot", "l_arm", "r_arm", "l_forearm", "r_forearm")
    missing = [k for k in req if k not in out]
    if missing:
        sys.exit(f"Could not detect bones for {missing}. Available bones: {names[:30]}")
    return out


def unit(v):
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.maximum(n, 1e-8)


def sample_positions(arm, bmap, f0, f1):
    scene = bpy.context.scene
    frames = list(range(f0, f1 + 1))
    pos = {k: [] for k in bmap}
    for f in frames:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        mw = arm.matrix_world
        for role, bname in bmap.items():
            pos[role].append(np.array((mw @ arm.pose.bones[bname].head), dtype=float))
    pos = {k: np.array(v) for k, v in pos.items()}
    travel = pos["hips"][-1] - pos["hips"][0]
    travel_xy = np.array([travel[0], travel[1], 0.0])
    lr_mean = (pos["l_thigh"] - pos["r_thigh"]).mean(0)
    lr_xy = np.array([lr_mean[0], lr_mean[1], 0.0])
    up = np.array([0.0, 0.0, 1.0])
    if np.linalg.norm(travel_xy) > 0.15:
        fwd = travel_xy / np.linalg.norm(travel_xy)
        in_place = False
    else:
        fwd = np.cross(lr_xy, up)
        fwd = fwd / max(np.linalg.norm(fwd), 1e-8)
        in_place = True
    left = np.cross(up, fwd)
    left = left / max(np.linalg.norm(left), 1e-8)
    if np.dot(left, lr_xy) < 0:
        fwd = -fwd
        left = -left
    basis = np.stack([left, up, fwd], axis=0)
    canon = {k: v @ basis.T for k, v in pos.items()}
    return canon, basis, in_place, frames


def detect_double_step(canon, fps):
    N = len(canon["hips"])
    dur = (N - 1) / fps
    if dur <= 1.55:
        return 0, N - 1
    lz = canon["l_foot"][:, 2] - canon["hips"][:, 2]
    peaks = [i for i in range(2, N - 2) if lz[i] >= lz[i - 1] and lz[i] > lz[i + 1] and lz[i] > lz.mean() + 0.3 * lz.std()]
    for a, b in zip(peaks, peaks[1:]):
        d = (b - a) / fps
        if 0.65 <= d <= 1.75:
            return a, b
    return 0, N - 1


def measure_gait(canon, fps, i0, i1, in_place):
    C = {k: v[i0:i1 + 1] for k, v in canon.items()}
    n = len(C["hips"])
    sec = (n - 1) / fps
    u = np.linspace(0, 1, n)[:, None]
    detrend = lambda v: v - (v[-1] - v[0]) * u

    mid_hip = (C["l_thigh"] + C["r_thigh"]) / 2
    mid_sh = (C["l_arm"] + C["r_arm"]) / 2
    hips_vec = C["l_thigh"] - C["r_thigh"]

    if not in_place:
        stride_m = float(C["hips"][-1, 2] - C["hips"][0, 2])
    else:
        span_l = np.ptp(C["l_foot"][:, 2] - C["hips"][:, 2])
        span_r = np.ptp(C["r_foot"][:, 2] - C["hips"][:, 2])
        stride_m = float((span_l + span_r) * 1.15)

    pelvis_side_cm = float(np.ptp(detrend(mid_hip)[:, 0]) * 100)
    shoulder_side_cm = float(np.ptp(detrend(mid_sh)[:, 0]) * 100)
    pelvis_bob_cm = float(np.ptp(detrend(mid_hip)[:, 1]) * 100)
    pelvis_turn_deg = float(np.ptp(np.degrees(np.arctan2(-hips_vec[:, 2], hips_vec[:, 0]))))
    pelvis_tilt_deg = float(np.ptp(np.degrees(np.arctan2(hips_vec[:, 1], hips_vec[:, 0]))))

    def arm_swing(side):
        v = C[f"{side}_forearm"] - C[f"{side}_arm"]
        return float(np.ptp(np.degrees(np.arctan2(v[:, 2], -v[:, 1]))))

    def knee_bend(side):
        u1 = unit(C[f"{side}_shin"] - C[f"{side}_thigh"])
        u2 = unit(C[f"{side}_foot"] - C[f"{side}_shin"])
        return float(np.degrees(np.arccos(np.clip((u1 * u2).sum(-1), -1.0, 1.0))).max())

    def stance_x(side):
        fy = C[f"{side}_foot"][:, 1]
        fx = detrend(C[f"{side}_foot"])[:, 0]
        k = max(3, int(round(0.2 * len(fy))))
        return float(fx[np.argsort(fy)[:k]].mean())

    return {
        "two_steps_sec": round(sec, 2),
        "two_steps_m": round(stride_m, 2),
        "pelvis_side_cm": round(pelvis_side_cm, 1),
        "shoulder_side_cm": round(shoulder_side_cm, 1),
        "pelvis_bob_cm": round(pelvis_bob_cm, 1),
        "pelvis_turn_deg": round(pelvis_turn_deg, 1),
        "pelvis_tilt_deg": round(pelvis_tilt_deg, 1),
        "arm_swing_deg": round((arm_swing("l") + arm_swing("r")) / 2, 1),
        "knee_bend_deg": round((knee_bend("l") + knee_bend("r")) / 2, 1),
        "foot_width_cm": round((stance_x("l") - stance_x("r")) * 100, 1),
    }


def print_report(title, metrics):
    print(f"\n=== {title} ===")
    print(f"{'항목':24s} {'여성 7명 범위':14s} {'측정값':>8s}  판정")
    bad = []
    for k, (label, lo, hi, _) in WOMEN.items():
        v = metrics[k]
        ok = lo <= v <= hi
        if not ok:
            bad.append(k)
        print(f"{label:24s} {lo:5.2f}..{hi:<6.2f} {v:8.2f}  {'OK' if ok else '! 범위 밖'}")
    return bad


def render_views(arm, bmap, basis, f_front, f_side, out_dir: Path, prefix: str, size: int):
    """Render front and side stills. For skeleton-only FBX, draw a clean articulated mannequin connecting real joints."""
    scene = bpy.context.scene
    has_mesh = any(o.type == "MESH" and not o.hide_render for o in bpy.data.objects)

    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.render.resolution_x = size
    scene.render.resolution_y = int(size * 1.35)
    scene.view_settings.view_transform = "Standard"
    if not scene.world:
        scene.world = bpy.data.worlds.new("w")
    scene.world.color = (0.48, 0.50, 0.54)

    cam_data = bpy.data.cameras.new("walk_cam")
    cam_data.lens = 65
    cam = bpy.data.objects.new("walk_cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    left, up, fwd = Vector(basis[0]), Vector(basis[1]), Vector(basis[2])

    def build_mannequin():
        temp = []
        mat_body = bpy.data.materials.new("_m_body"); mat_body.diffuse_color = (0.86, 0.84, 0.78, 1.0)
        mat_joint = bpy.data.materials.new("_m_joint"); mat_joint.diffuse_color = (0.28, 0.30, 0.36, 1.0)
        mat_foot = bpy.data.materials.new("_m_foot"); mat_foot.diffuse_color = (0.90, 0.35, 0.30, 1.0) if prefix == "before" else (0.95, 0.80, 0.25, 1.0)

        J = {role: arm.matrix_world @ arm.pose.bones[bn].head for role, bn in bmap.items()}
        # Estimate missing hand/head positions from bone tail if needed
        for side in ("l", "r"):
            if f"{side}_hand" not in J:
                J[f"{side}_hand"] = arm.matrix_world @ arm.pose.bones[bmap[f"{side}_forearm"]].tail
        if "head" not in J:
            J["head"] = J.get("spine", J["hips"]) + up * 0.28

        def rod(a, b, r, mat):
            d = b - a; ln = d.length
            if ln < 1e-4: return
            bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=ln, vertices=16, location=(a + b) / 2)
            o = bpy.context.active_object; o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); o.data.materials.append(mat); temp.append(o)

        def ball(p, r, mat):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=16, ring_count=10, location=p)
            o = bpy.context.active_object; o.data.materials.append(mat); temp.append(o)

        links = [
            ("l_thigh", "r_thigh", 0.045, mat_body),
            ("hips", "spine", 0.055, mat_body),
            ("spine", "head", 0.032, mat_body),
            ("l_arm", "r_arm", 0.042, mat_body),
            ("l_thigh", "l_shin", 0.044, mat_body), ("l_shin", "l_foot", 0.034, mat_body),
            ("r_thigh", "r_shin", 0.044, mat_body), ("r_shin", "r_foot", 0.034, mat_body),
            ("l_arm", "l_forearm", 0.030, mat_body), ("l_forearm", "l_hand", 0.024, mat_body),
            ("r_arm", "r_forearm", 0.030, mat_body), ("r_forearm", "r_hand", 0.024, mat_body),
        ]
        for a, b, r, m in links:
            if a in J and b in J: rod(J[a], J[b], r, m)
        ball(J["head"] + up * 0.08, 0.095, mat_body)
        for role in ("l_thigh", "r_thigh", "l_shin", "r_shin", "l_arm", "r_arm", "l_forearm", "r_forearm"):
            if role in J: ball(J[role], 0.036, mat_joint)
        for role in ("l_foot", "r_foot"):
            if role in J:
                rod(J[role] - fwd * 0.04, J[role] + fwd * 0.14, 0.034, mat_foot)
        return temp

    for tag, frame, view_dir in (("front", f_front, fwd), ("side", f_side, (fwd * 0.25 + left * 0.97).normalized())):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        temp_objs = [] if has_mesh else build_mannequin()
        pts = [arm.matrix_world @ arm.pose.bones[b].head for b in bmap.values()]
        xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
        center = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2 + 0.04))
        height = max(0.8, max(zs) - min(zs) + 0.25)
        dist = height * 2.2
        cam.location = center + view_dir * dist + up * (height * 0.06)
        cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str((out_dir / f"{prefix}_{tag}.png").resolve())
        bpy.ops.render.render(write_still=True)
        for o in temp_objs:
            bpy.data.objects.remove(o, do_unlink=True)

    bpy.data.objects.remove(cam, do_unlink=True)


def calm_walk(arm, bmap, basis, f0, f1, metrics):
    """Calm exaggerated walk channels directly into the 7-women normal range.
    Handles BOTH armature-object root motion (Rocketbox/3dsMax) and hips-bone root motion (Mixamo/GLB).
    Uses up to 3 closed-loop refinement passes so coupled joints converge inside all 10 human ranges."""
    scene = bpy.context.scene
    frames = list(range(f0, f1 + 1))
    n = len(frames)
    left, up, fwd = Vector(basis[0]), Vector(basis[1]), Vector(basis[2])

    scene.frame_set(f0); bpy.context.view_layer.update()
    mw0 = arm.matrix_world
    leg_len = max(0.4, ((mw0 @ arm.pose.bones[bmap["l_thigh"]].head) - (mw0 @ arm.pose.bones[bmap["l_foot"]].head)).length)

    # Capture original armature-object AND pose-bone transforms once
    all_bones = list(arm.pose.bones)
    orig_arm_loc, orig_arm_quat = [], []
    orig_loc = {b.name: [] for b in all_bones}
    orig_quat = {b.name: [] for b in all_bones}
    orig_world = {role: [] for role in bmap}
    foot_y_diff = []

    for f in frames:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        orig_arm_loc.append(arm.location.copy())
        aq = arm.rotation_quaternion.copy() if arm.rotation_mode == "QUATERNION" else arm.rotation_euler.to_quaternion()
        orig_arm_quat.append(aq)
        for b in all_bones:
            orig_loc[b.name].append(b.location.copy())
            q = b.rotation_quaternion.copy() if b.rotation_mode == "QUATERNION" else b.rotation_euler.to_quaternion()
            orig_quat[b.name].append(q)
        mw = arm.matrix_world
        for role, bn in bmap.items():
            orig_world[role].append((mw @ arm.pose.bones[bn].matrix).to_3x3().normalized())
        ly = (mw @ arm.pose.bones[bmap["l_foot"]].head).dot(up)
        ry = (mw @ arm.pose.bones[bmap["r_foot"]].head).dot(up)
        foot_y_diff.append(ry - ly)

    def avg_quat(qs):
        ref = qs[0]; acc = np.zeros(4)
        for q in qs:
            v = np.array([q.w, q.x, q.y, q.z])
            if np.dot(v, [ref.w, ref.x, ref.y, ref.z]) < 0: v = -v
            acc += v
        acc /= max(np.linalg.norm(acc), 1e-8)
        return Quaternion(acc)

    def damp_quat_list(qs, factor):
        if abs(factor - 1.0) < 1e-3: return [q.copy() for q in qs]
        qm = avg_quat(qs); qmi = qm.inverted(); out = []
        for q in qs:
            dq = qmi @ q
            if dq.w < 0: dq = -dq
            axis, angle = dq.to_axis_angle()
            out.append(qm @ Quaternion(axis, angle * factor))
        return out

    arm_span = np.ptp(np.array([[v.x, v.y, v.z] for v in orig_arm_loc]), axis=0).max()
    hips_n = bmap["hips"]
    hips_pb = arm.pose.bones[hips_n]
    parent_mat = (arm.matrix_world @ hips_pb.bone.matrix_local).to_3x3()
    parent_inv = parent_mat.inverted()
    spine_bones = [b.name for b in all_bones if re.search(r"spine|chest", b.name, re.I)]
    clav_bones = [b.name for b in all_bones if re.search(r"clavicle|shoulder", b.name, re.I)]

    # Initial gain estimates
    g = dict(
        hip=min(
            WOMEN["pelvis_turn_deg"][3] / max(metrics["pelvis_turn_deg"], 1e-3) if metrics["pelvis_turn_deg"] > WOMEN["pelvis_turn_deg"][2] else 1.0,
            WOMEN["pelvis_tilt_deg"][3] / max(metrics["pelvis_tilt_deg"], 1e-3) if metrics["pelvis_tilt_deg"] > WOMEN["pelvis_tilt_deg"][2] else 1.0,
        ),
        bob=WOMEN["pelvis_bob_cm"][3] / max(metrics["pelvis_bob_cm"], 1e-3) if metrics["pelvis_bob_cm"] > WOMEN["pelvis_bob_cm"][2] else 1.0,
        arm=WOMEN["arm_swing_deg"][3] / max(metrics["arm_swing_deg"], 1e-3) if metrics["arm_swing_deg"] > WOMEN["arm_swing_deg"][2] else 1.0,
        knee=WOMEN["knee_bend_deg"][3] / max(metrics["knee_bend_deg"], 1e-3) if metrics["knee_bend_deg"] > WOMEN["knee_bend_deg"][2] else 1.0,
        stride=WOMEN["two_steps_m"][3] / max(metrics["two_steps_m"], 1e-3) if metrics["two_steps_m"] > WOMEN["two_steps_m"][2] else 1.0,
        sway_m=0.024 if metrics["pelvis_side_cm"] < WOMEN["pelvis_side_cm"][1] else 0.0,
        splay=math.asin(min(0.25, max(0.0, (WOMEN["foot_width_cm"][3] - metrics["foot_width_cm"]) / 200.0) / leg_len)) * 0.5,
    )

    # Adjust scene FPS once if two-step duration is outside 0.96..1.09s
    fps = scene.render.fps / scene.render.fps_base
    if metrics["two_steps_sec"] > WOMEN["two_steps_sec"][2] or metrics["two_steps_sec"] < WOMEN["two_steps_sec"][1]:
        target_fps = round((n - 1) / WOMEN["two_steps_sec"][3])
        scene.render.fps = max(24, min(60, target_fps))
        scene.render.fps_base = 1.0
        print(f"재생 속도 조정: {fps:.1f} -> {scene.render.fps} fps (두 걸음 {(n-1)/scene.render.fps:.2f}초)")

    base_act_name = arm.animation_data.action.name

    for it in range(4):
        def adjust_world_root_locs(world_vecs):
            arr = np.array([[v.x, v.y, v.z] for v in world_vecs])
            p0 = arr[0]; can = (arr - p0) @ basis.T; u = np.linspace(0, 1, n)
            z_lin = can[-1, 2] * u; z_osc = can[:, 2] - z_lin
            y_mean = can[:, 1].mean(); x_mean = can[:, 0].mean()
            cur_sway_cm = np.ptp(can[:, 0]) * 100
            if cur_sway_cm > WOMEN["pelvis_side_cm"][2]:
                x_new = x_mean + (can[:, 0] - x_mean) * (WOMEN["pelvis_side_cm"][3] / cur_sway_cm)
            elif g["sway_m"] > 0:
                fy = np.array(foot_y_diff); fy -= fy.mean()
                x_new = x_mean + (fy / max(np.ptp(fy), 1e-6)) * g["sway_m"]
            else:
                x_new = can[:, 0]
            can_new = np.column_stack([x_new, y_mean + (can[:, 1] - y_mean) * g["bob"], z_lin * g["stride"] + z_osc * g["bob"]])
            return [Vector(v) for v in (can_new @ basis + p0)]

        new_arm_loc = adjust_world_root_locs(orig_arm_loc) if arm_span > 0.05 else [v.copy() for v in orig_arm_loc]
        new_arm_quat = damp_quat_list(orig_arm_quat, g["hip"])
        new_loc = {k: [v.copy() for v in vs] for k, vs in orig_loc.items()}
        new_quat = {k: [q.copy() for q in qs] for k, qs in orig_quat.items()}

        if arm_span <= 0.05:
            h_world = [parent_mat @ v for v in orig_loc[hips_n]]
            new_loc[hips_n] = [parent_inv @ v for v in adjust_world_root_locs(h_world)]

        new_quat[hips_n] = damp_quat_list(orig_quat[hips_n], g["hip"])
        for sb in spine_bones:
            new_quat[sb] = damp_quat_list(orig_quat[sb], min(1.0, g["hip"] * 0.6))
        for role in ("l_arm", "r_arm"):
            new_quat[bmap[role]] = damp_quat_list(orig_quat[bmap[role]], g["arm"])
        for cb in clav_bones:
            new_quat[cb] = damp_quat_list(orig_quat[cb], min(1.0, g["arm"] * 0.6))
        if g["knee"] < 1.0:
            for role in ("l_shin", "r_shin"):
                out_k = []
                for q in orig_quat[bmap[role]]:
                    q1 = -q if q.w < 0 else q
                    ax, ang = q1.to_axis_angle()
                    out_k.append(Quaternion(ax, ang * g["knee"]))
                new_quat[bmap[role]] = out_k

        leg_factor = max(0.78, g["stride"])
        for role, sign in (("l_thigh", 1.0), ("r_thigh", -1.0)):
            bn = bmap[role]
            qs = damp_quat_list(orig_quat[bn], leg_factor)
            if abs(g["splay"]) > 1e-4:
                q_world_delta = Quaternion(fwd, sign * g["splay"])
                qs = [q @ (orig_world[role][i].inverted() @ q_world_delta.to_matrix() @ orig_world[role][i]).to_quaternion() for i, q in enumerate(qs)]
            new_quat[bn] = qs

        new_act = bpy.data.actions.new(name=f"{base_act_name}_calmed_{it}")
        arm.animation_data.action = new_act
        arm.rotation_mode = "QUATERNION"
        for b in all_bones:
            b.rotation_mode = "QUATERNION"
        for idx, f in enumerate(frames):
            scene.frame_set(f)
            arm.location = new_arm_loc[idx]
            arm.rotation_quaternion = new_arm_quat[idx]
            arm.keyframe_insert(data_path="location", frame=f)
            arm.keyframe_insert(data_path="rotation_quaternion", frame=f)
            for b in all_bones:
                b.location = new_loc[b.name][idx]
                b.rotation_quaternion = new_quat[b.name][idx]
                b.keyframe_insert(data_path="location", frame=f)
                b.keyframe_insert(data_path="rotation_quaternion", frame=f)

        # Measure and refine any remaining out-of-range metric
        fps_now = scene.render.fps / scene.render.fps_base
        c_now, _, ip_now, _ = sample_positions(arm, bmap, f0, f1)
        m_now = measure_gait(c_now, fps_now, 0, n - 1, ip_now)
        bad = [k for k, (_, lo, hi, _) in WOMEN.items() if not (lo <= m_now[k] <= hi)]
        if m_now["foot_width_cm"] > 9.2:
            bad.append("foot_width_cm")
        if not bad:
            print(f"보정 수렴 완료 ({it + 1}회차, 10/10 범위 안)")
            break
        if "pelvis_tilt_deg" in bad or "pelvis_turn_deg" in bad:
            r_t = WOMEN["pelvis_tilt_deg"][3] / max(m_now["pelvis_tilt_deg"], 1e-3) if m_now["pelvis_tilt_deg"] > WOMEN["pelvis_tilt_deg"][2] else 1.0
            r_y = WOMEN["pelvis_turn_deg"][3] / max(m_now["pelvis_turn_deg"], 1e-3) if m_now["pelvis_turn_deg"] > WOMEN["pelvis_turn_deg"][2] else 1.0
            g["hip"] *= min(r_t, r_y)
        if "pelvis_side_cm" in bad and g["sway_m"] > 0:
            g["sway_m"] *= WOMEN["pelvis_side_cm"][3] / max(m_now["pelvis_side_cm"], 1e-3)
        if "pelvis_bob_cm" in bad:
            g["bob"] *= WOMEN["pelvis_bob_cm"][3] / max(m_now["pelvis_bob_cm"], 1e-3)
        if "arm_swing_deg" in bad:
            g["arm"] *= WOMEN["arm_swing_deg"][3] / max(m_now["arm_swing_deg"], 1e-3)
        if "knee_bend_deg" in bad:
            g["knee"] *= WOMEN["knee_bend_deg"][3] / max(m_now["knee_bend_deg"], 1e-3)
        if "foot_width_cm" in bad:
            err_m = (WOMEN["foot_width_cm"][3] - m_now["foot_width_cm"]) / 100.0
            g["splay"] += math.asin(max(-0.2, min(0.2, (err_m / 2.0) / leg_len))) * 0.85
    print(f"최종 보정 계수: hip={g['hip']:.2f} bob={g['bob']:.2f} arm={g['arm']:.2f} knee={g['knee']:.2f} splay={math.degrees(g['splay']):.2f}° stride={g['stride']:.2f}")


def main():
    a = parse_args()
    src, out = Path(a.src), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    arm = load_scene(src, a.armature)
    bmap = map_bones(arm)
    print("감지된 뼈:", bmap)

    scene = bpy.context.scene
    act = arm.animation_data.action
    r0, r1 = int(round(act.frame_range[0])), int(round(act.frame_range[1]))
    f0 = a.start if a.start is not None else r0
    f1 = a.end if a.end is not None else r1
    fps = scene.render.fps / scene.render.fps_base

    canon, basis, in_place, frames = sample_positions(arm, bmap, f0, f1)
    i0, i1 = detect_double_step(canon, fps)
    before = measure_gait(canon, fps, i0, i1, in_place)
    bad_before = print_report("수정 전 걸음", before)

    # Pick peak front stride (widest Z spread of feet) and peak arm swing for side view
    fz_diff = np.abs(canon["l_foot"][i0:i1 + 1, 2] - canon["r_foot"][i0:i1 + 1, 2])
    az_diff = np.abs(canon["l_forearm"][i0:i1 + 1, 2] - canon["r_forearm"][i0:i1 + 1, 2])
    rel_front = int(np.argmax(fz_diff))
    rel_side = int(np.argmax(az_diff))
    render_views(arm, bmap, basis, frames[i0 + rel_front], frames[i0 + rel_side], out, "before", a.size)

    report = {"source": str(src), "bones": bmap, "in_place": in_place, "cycle_frames": [frames[i0], frames[i1]], "before": before, "before_out_of_range": bad_before}

    if a.fix:
        calm_walk(arm, bmap, basis, frames[i0], frames[i1], before)
        fps_after = scene.render.fps / scene.render.fps_base
        canon2, basis2, in_place2, frames2 = sample_positions(arm, bmap, frames[i0], frames[i1])
        after = measure_gait(canon2, fps_after, 0, len(frames2) - 1, in_place2)
        bad_after = print_report("수정 후 걸음", after)
        render_views(arm, bmap, basis2, frames2[rel_front], frames2[rel_side], out, "after", a.size)
        report["after"] = after
        report["after_out_of_range"] = bad_after
        # Keep only the final calmed action so exported .blend / .glb always plays the fixed walk
        final_act = arm.animation_data.action
        final_act.name = "WalkCalmed"
        for t in list(arm.animation_data.nla_tracks):
            arm.animation_data.nla_tracks.remove(t)
        for act_other in list(bpy.data.actions):
            if act_other != final_act:
                bpy.data.actions.remove(act_other)
        scene.frame_start = frames2[0]
        scene.frame_end = frames2[-1]
        bpy.ops.wm.save_as_mainfile(filepath=str((out / "walk_fixed.blend").resolve()))
        if a.save_glb:
            bpy.ops.export_scene.gltf(filepath=str((out / "walk_fixed.glb").resolve()), export_format="GLB", export_nla_strips=False, export_animations=True)
        print("저장:", out / "walk_fixed.blend")

    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
