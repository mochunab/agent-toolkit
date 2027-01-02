"""Keep the top of a solid AI-made hair model as it is and turn only the part below a line into strands.
blender -b -P hair_mix.py -- hair.glb OUT --look                 four pictures, one for each --front value
blender -b -P hair_mix.py -- hair.glb OUT --anyhair DIR [--line .55] [--front 90] [--strands 42000] [--width 1]
hair.glb   the hair alone, or a whole character with --dark      OUT     folder for hair_mix.blend and the pictures; OUT/line55 for --line .55
DIR        the unpacked AnyHair wheel            --line  height of the join: 0 = lowest tip, 1 = top of the head
--dark     for a character whose hair and face are one piece: everything darker than this (0..1, try .12) that hangs together is hair
--front    which way the face looks, in degrees (0 = -Y, 90 = +X)"""
import argparse, math, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector, kdtree

p = argparse.ArgumentParser(); p.add_argument("hair"); p.add_argument("out"); p.add_argument("--anyhair"); p.add_argument("--look", action="store_true"); p.add_argument("--line", type=float, default=.55)
p.add_argument("--front", type=float, default=0); p.add_argument("--strands", type=int, default=42000); p.add_argument("--width", type=float, default=1); p.add_argument("--dark", type=float); p.add_argument("--size", type=int, default=640)
a = p.parse_args(sys.argv[sys.argv.index("--") + 1:]); out = Path(a.out) if a.look else Path(a.out) / f"line{round(a.line * 100)}"; out.mkdir(parents=True, exist_ok=True)
if not a.look:
    if not a.anyhair: sys.exit("--anyhair: the folder the AnyHair wheel was unpacked into")
    sys.path.insert(0, a.anyhair); from anyhair.model import MeshData, solve_groom_mesh

bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(Path(a.hair).resolve()))
meshes = [o for o in bpy.data.objects if o.type == "MESH"]; bpy.ops.object.select_all(action="DESELECT")
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1: bpy.ops.object.join()
hair = bpy.context.view_layer.objects.active; hair.name = "OriginalHair"; bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM"); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
def picture(o):
    """the colour picture of the model, as linear light"""
    for s in o.material_slots:
        for n in s.material.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED" and n.inputs["Base Color"].links:
                q = n.inputs["Base Color"].links[0].from_node
                while q.type != "TEX_IMAGE" and any(i.links for i in q.inputs): q = next(i for i in q.inputs if i.links).links[0].from_node
                if getattr(q, "image", None):
                    w, h = q.image.size; px = np.empty(w * h * 4, "f4"); q.image.pixels.foreach_get(px); px = px.reshape(h, w, 4)[..., :3]
                    return np.where(px <= .04045, px / 12.92, ((px + .055) / 1.055) ** 2.4) if q.image.colorspace_settings.name == "sRGB" else px
def paint(loops, w, tri=None, pic=None):
    pic = globals()["pic"] if pic is None else pic
    if pic is None or not m.uv_layers.active: return np.tile([.03, .02, .015], (len(loops), 1))
    uv = np.empty(len(m.loops) * 2, "f4"); m.uv_layers.active.uv.foreach_get("vector", uv); u = (uv.reshape(-1, 2)[loops] * w).sum(1) % 1; h_, w_ = pic.shape[:2]
    return pic[(u[:, 1] * h_).astype(int).clip(0, h_ - 1), (u[:, 0] * w_).astype(int).clip(0, w_ - 1)]
def read():
    global m, V, T, L
    m = hair.data; m.calc_loop_triangles(); V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
    T = np.empty(len(m.loop_triangles) * 3, "i4"); m.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3); L = np.empty(len(T) * 3, "i4"); m.loop_triangles.foreach_get("loops", L); L = L.reshape(-1, 3)
pic, rest = picture(hair), None; read()
if a.look:      # which way does the face look
    s = bpy.context.scene; s.render.engine = "BLENDER_WORKBENCH"; s.display.shading.light = "STUDIO"; s.display.shading.color_type = "TEXTURE"; s.render.resolution_x, s.render.resolution_y = 480, 576; s.world = bpy.data.worlds.new("w"); s.world.color = (.5, .5, .5); s.view_settings.view_transform = "Standard"
    lo, hi = V.min(0), V.max(0); mid, H = Vector((lo + hi) / 2), max(hi - lo); cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); s.collection.objects.link(cam); s.camera = cam; cam.data.type = "ORTHO"; cam.data.ortho_scale = H * 1.15
    for d in (0, 90, 180, 270):
        v = Vector((math.sin(math.radians(d)), -math.cos(math.radians(d)), 0)); cam.location = mid + v * 3 * H; cam.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler(); s.render.filepath = str((out / f"front_{d}.png").resolve()); bpy.ops.render.render(write_still=True)
    print("the picture that shows the face opening names the --front value:", out); sys.exit(0)
if a.dark:      # take the hair off the rest
    grey = paint(L, np.full((len(L), 3, 1), 1 / 3)) @ [.3, .6, .1]; _, same = np.unique(np.round(V / np.ptp(V, 0).max(), 5), axis=0, return_inverse=True); F = same.ravel()[T]; isdark = grey ** (1 / 2.2) < a.dark ** (1 / 1)
    for _ in range(3):      # a lone light triangle in the hair is hair, a lone dark one in the face is not
        v = np.bincount(F.ravel(), np.repeat(isdark, 3), same.max() + 1) / np.maximum(np.bincount(F.ravel(), minlength=same.max() + 1), 1); isdark = v[F].mean(1) > .5
    lab = np.arange(same.max() + 1); D = F[isdark]
    while True:      # what hangs together
        lo = lab[D].min(1); new = lab.copy(); np.minimum.at(new, D.ravel(), np.repeat(lo, 3)); new = new[new]
        if (new == lab).all(): break
        lab = new
    top_ = V[T[:, 0], 2]; ids, n = np.unique(lab[D[:, 0]], return_counts=True); big = ids[n > .02 * len(T)]; high_ = [top_[isdark & (lab[F[:, 0]] == i)].max() for i in big]; pick = isdark & (lab[F[:, 0]] == big[int(np.argmax(high_))]); print("hair triangles", int(pick.sum()), "of", len(T))
    poly = np.empty(len(T), "i4"); m.loop_triangles.foreach_get("polygon_index", poly); is_ = np.zeros(len(m.polygons), bool); is_[poly[pick]] = True
    rest = hair.copy(); rest.data = hair.data.copy(); rest.name = "Rest"; bpy.context.scene.collection.objects.link(rest)
    import bmesh
    for o, out_ in ((hair, ~is_), (rest, is_)):
        bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.flatnonzero(out_)], context="FACES"); bm.to_mesh(o.data); bm.free()
    read()
low, high = V[:, 2].min(), V[:, 2].max(); H = high - low; line = low + a.line * H; print("height", H, "triangles", len(T))

# strands of the whole hair
axis = {0: "NEG_Y", 90: "POS_X", 180: "POS_Y", 270: "NEG_X"}[int(a.front) % 360]
lean = hair.copy(); lean.data = hair.data.copy(); bpy.context.scene.collection.objects.link(lean); w_ = lean.modifiers.new("w", "WELD"); w_.merge_threshold = H * 1e-5      # the importer splits the surface along its picture seams
if rest: so = lean.modifiers.new("s", "SOLIDIFY"); so.thickness = .012 * H; so.offset = -1      # the solver wants a closed body
if len(T) > 300000: lean.modifiers.new("d", "DECIMATE").ratio = 200000 / len(T)      # millions of triangles take minutes, or are not solved at all
e = lean.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); SV = np.empty(len(e.vertices) * 3); e.vertices.foreach_get("co", SV); SV = SV.reshape(-1, 3); ST = np.empty(len(e.loop_triangles) * 3, "i4"); e.loop_triangles.foreach_get("vertices", ST); ST = ST.reshape(-1, 3); bpy.data.objects.remove(lean)
r = solve_groom_mesh(MeshData(positions=SV, indices=ST.astype("u4"), meters_per_unit=.5 / H), dict(strand_count=a.strands, points_per_strand=32, auto_budget=False, front_axis=axis, gn_children=0))
off, P = np.asarray(r.curves["offsets"]).astype(int), np.asarray(r.points["positions_xyz"]); print("strands", r.curve_count, "points", len(P))

# the colour of the hair model beside every point
rng = np.random.default_rng(1); X = V[T]; area = np.linalg.norm(np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]), axis=1); t = rng.choice(len(T), 300000, p=area / area.sum()); w = rng.dirichlet([1, 1, 1], len(t))[..., None]; at = (X[t] * w).sum(1)
c = paint(L[t], w, T[t])
tree = kdtree.KDTree(len(at))
for i, v in enumerate(at): tree.insert(v, i)
tree.balance(); near = np.array([tree.find(v)[1] for v in P[::4]]); colour = np.repeat(c[near], 4, 0)[:len(P)]

def strands(name, cut):
    """cut: leave out every strand down to where it has passed the line for good, each at its own height so that no edge shows"""
    first = off[:-1].copy()
    if cut:
        own = line + rng.normal(0, .022, len(first)) * H
        for i, (s, e) in enumerate(zip(off[:-1], off[1:])):
            above = np.flatnonzero(P[s:e, 2] > own[i]); first[i] = s + (above[-1] if len(above) else 0)
    k = off[1:] - first; ok = k >= 3; ids = np.concatenate([np.arange(s, e) for s, e in zip(first[ok], off[1:][ok])]); k = k[ok]
    d = bpy.data.hair_curves.new(name); d.add_curves(k.tolist()); d.position_data.foreach_set("vector", P[ids].astype("f4").ravel())
    along = (ids - np.repeat(off[:-1][ok], k)) / np.repeat((off[1:] - off[:-1])[ok], k); rad = .00042 * H * a.width * np.where(along > .6, 1 - .8 * (along - .6) / .4, 1)
    d.attributes.new("radius", "FLOAT", "POINT").data.foreach_set("value", rad.astype("f4")); d.attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[colour[ids], np.ones(len(ids))].astype("f4").ravel())
    o = bpy.data.objects.new(name, d); bpy.context.scene.collection.objects.link(o); d.materials.append(mat); print(name, len(k)); return o

rough = .5      # as glossy as the model above
for sl in hair.material_slots:
    b = next((n for n in sl.material.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if b and not b.inputs["Roughness"].links: rough = b.inputs["Roughness"].default_value
    elif b:
        q = b.inputs["Roughness"].links[0].from_node; q = q.inputs[0].links[0].from_node if q.type != "TEX_IMAGE" and q.inputs[0].links else q
        if getattr(q, "image", None): w_, h_ = q.image.size; px = np.empty(w_ * h_ * 4, "f4"); q.image.pixels.foreach_get(px); rough = float(np.median(paint(L[t], w, pic=px.reshape(h_, w_, 4)[..., :3])[:, 1]))
rough = min(max(rough, .2), .8); print("roughness", round(rough, 2))
mat = bpy.data.materials.new("Strands"); mat.use_nodes = True; nt = mat.node_tree; nt.nodes.clear(); o_ = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled"); b.inputs["Roughness"].default_value = rough      # the same kind of surface as the model above, or the colour jumps at the join
at_ = nt.nodes.new("ShaderNodeAttribute"); at_.attribute_name = "col"; nt.links.new(at_.outputs["Color"], b.inputs["Base Color"]); nt.links.new(b.outputs[0], o_.inputs[0])
whole, below = strands("AnyHairOnly", False), strands("StrandsBelow", True)

# the original model fades out below the line, in streaks
top = hair.copy(); top.data = hair.data.copy(); top.name = "OriginalAbove"; bpy.context.scene.collection.objects.link(top)
for s in top.material_slots:
    s.material = s.material.copy(); nt = s.material.node_tree; N, K = nt.nodes.new, nt.links.new; end = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); old = end.inputs[0].links[0].from_socket
    g, sc, no, sep, ad, mr, tr, mx = N("ShaderNodeNewGeometry"), N("ShaderNodeVectorMath"), N("ShaderNodeTexNoise"), N("ShaderNodeSeparateXYZ"), N("ShaderNodeMath"), N("ShaderNodeMapRange"), N("ShaderNodeBsdfTransparent"), N("ShaderNodeMixShader")
    sc.operation = "MULTIPLY"; sc.inputs[1].default_value = (220 / H, 220 / H, 14 / H); K(g.outputs["Position"], sc.inputs[0]); K(sc.outputs[0], no.inputs["Vector"]); K(g.outputs["Position"], sep.inputs[0])
    ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = .16 * H; K(no.outputs[0], ad.inputs[0]); K(sep.outputs["Z"], ad.inputs[2]); mr.inputs["From Min"].default_value = line + .03 * H; mr.inputs["From Max"].default_value = line + .05 * H
    K(ad.outputs[0], mr.inputs["Value"]); K(mr.outputs[0], mx.inputs[0]); K(tr.outputs[0], mx.inputs[1]); K(old, mx.inputs[2]); K(mx.outputs[0], end.inputs[0])

s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.samples = 40; s.cycles.use_denoising = True; s.cycles.transparent_max_bounces = 24
pr = bpy.context.preferences.addons["cycles"].preferences
for kind in ("METAL", "OPTIX", "CUDA", "HIP"):
    try: pr.compute_device_type = kind; pr.get_devices(); s.cycles.device = "GPU"; break
    except TypeError: pass
for d in pr.devices: d.use = d.type != "CPU"
s.render.resolution_x, s.render.resolution_y = a.size, int(a.size * 1.2); s.view_settings.view_transform = "AgX"; s.world = bpy.data.worlds.new("w"); s.world.use_nodes = True; s.world.node_tree.nodes["Background"].inputs[0].default_value = (.62, .65, .7, 1); s.world.node_tree.nodes["Background"].inputs[1].default_value = .75
mid = Vector(((V[:, 0].min() + V[:, 0].max()) / 2, (V[:, 1].min() + V[:, 1].max()) / 2, (low + high) / 2)); way = lambda deg, up=0: Vector((math.sin(math.radians(deg)), -math.cos(math.radians(deg)), up)).normalized()
for deg, up, power, size in ((a.front - 40, .9, 60, 1.2), (a.front + 60, .3, 18, 2), (a.front + 170, 1, 70, 1)):
    l = bpy.data.lights.new("l", "AREA"); l.energy = power * H * H; l.size = size * H; o = bpy.data.objects.new("l", l); v = way(deg, up); o.location = mid + v * 2.2 * H; o.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(o)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); s.collection.objects.link(cam); s.camera = cam; cam.data.lens = 70
for view, deg in (("front", 0), ("side", 50), ("back", 180)):
    v = way(a.front + deg, .05); cam.location = mid + v * 2.75 * H; cam.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()
    for name, show in (("1_original", [hair]), ("2_anyhair", [whole]), ("3_mix", [top, below])):
        for o in (hair, top, whole, below): o.hide_render = o not in show
        s.render.filepath = str((out / f"{view}_{name}.png").resolve()); bpy.ops.render.render(write_still=True)
for o in (hair, whole): bpy.data.objects.remove(o)
for o in (top, below): o.hide_render = False
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str((out / "hair_mix.blend").resolve()))
