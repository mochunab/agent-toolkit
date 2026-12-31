"""Distance haze (aerial perspective) for Blender materials: far surfaces fade into the sky colour behind them.

Use it two ways.
1) Import or paste `add_haze` into the code that builds the scene.
2) Test strengths on any .blend. The file itself is never changed:

   blender -b scene.blend -P blender_haze.py -- --list --frame 120
   blender -b scene.blend -P blender_haze.py -- --out DIR --mats Ground,Rock --frame 120
   blender -b scene.blend -P blender_haze.py -- --out DIR --mats Ground,Rock --L 290 --frame 1,24,48
   blender -b scene.blend -P blender_haze.py -- --out DIR --mats Ground,Rock --L 290 --clip 1-48 --pct 50
   blender -b scene.blend -P blender_haze.py -- --mats Ground,Rock --L 290 --save new.blend

   --list   print the sky colour and each material: objects that use it, share of the picture, nearest and farthest
            visible distance. Then stop. Glass hides what is behind it. A material that already changes with
            distance is marked, because a second haze on top would be too thick
   --out    folder for the stills. Each frame gets one without haze, then one per strength: f0120_0_none.png, f0120_1_L520.png
   --frame  one frame or several. The sky colour and the distances are measured in the first
   --mats   materials to haze: ground, walls, far buildings. Leave the hero object out
   --L      haze distances in scene units, weakest first, such as 520,290,150. A surface this far away is a bit over
            half hazed. Left out, three are worked out from the farthest visible point of --mats
   --color  sky colour at the horizon, linear RGB. Left out, it is measured in the direction the camera looks
   --clip   render these frames in a row with the one chosen --L, to check the movement
   --save   write a new .blend with the one chosen --L. It does not overwrite a file
   also     --samples 4   --pct 100 (picture size)   --exposure .15
"""
import bpy


def add_haze(mat, L, sky, mx=.90, clump=.012):
    """Fade `mat` toward the sky with distance from the camera.

    L     distance where the haze covers a bit over half. Shorter is thicker
    sky   (r, g, b) in linear colour, or f(node_tree, direction_socket) -> colour socket.
          Give the function that also colours the world, and far ground meets the sky with no seam
    mx    haze never covers more than this, so far silhouettes stay readable
    clump noise scale of the uneven patches (1 / size). It uses object coordinates, so the patches
          stay on the ground when the ground slides under a flying camera or ship
    Returns the node that holds -L, so a test can change the strength without rebuilding.
    """
    tree = mat.node_tree; end = next((n for n in tree.nodes if n.bl_idname == "ShaderNodeOutputMaterial" and n.is_active_output), None) if tree else None
    if not end or not end.inputs[0].links: raise SystemExit(f"{mat.name}: this material has no shader connected to its output, so there is nothing to haze")
    nodes, links = tree.nodes, tree.links; out = end.inputs[0]; surface = out.links[0].from_socket

    def math(op, a, b=None):
        n = nodes.new("ShaderNodeMath"); n.operation = op
        for s, v in zip(n.inputs, (a, b)):
            if v is None: continue
            if isinstance(v, bpy.types.NodeSocket): links.new(v, s)
            else: s.default_value = v
        return n.outputs[0]

    noise = nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = clump; noise.inputs["Detail"].default_value = 3
    links.new(nodes.new("ShaderNodeTexCoord").outputs["Object"], noise.inputs["Vector"])
    dist = math("MULTIPLY", nodes.new("ShaderNodeCameraData").outputs["View Distance"], math("ADD", .55, math("MULTIPLY", noise.outputs[0], .9)))
    ratio = math("DIVIDE", dist, -L)
    cover = math("MULTIPLY", math("SUBTRACT", 1., math("EXPONENT", ratio)), mx)

    glow = nodes.new("ShaderNodeEmission")
    if callable(sky):
        look = nodes.new("ShaderNodeVectorMath"); look.operation = "SCALE"; look.inputs["Scale"].default_value = -1      # Incoming points at the camera, so flip it
        links.new(nodes.new("ShaderNodeNewGeometry").outputs["Incoming"], look.inputs[0]); links.new(sky(tree, look.outputs[0]), glow.inputs[0])
    else: glow.inputs[0].default_value = (*sky[:3], 1)
    mix = nodes.new("ShaderNodeMixShader"); links.new(cover, mix.inputs[0]); links.new(surface, mix.inputs[1]); links.new(glow.outputs[0], mix.inputs[2]); links.new(mix.outputs[0], out)
    return ratio.node


def seen(sc, nx=96, ny=54):
    """Look through a perspective camera with nx * ny rays. Returns {material name: sorted distances to what the rays hit}."""
    dg = bpy.context.evaluated_depsgraph_get(); cam = sc.camera.evaluated_get(dg); eye = cam.matrix_world.translation.copy()
    tr, br, bl, tl = (cam.matrix_world @ v for v in cam.data.view_frame(scene=sc)); got = {}
    for i in range(nx):
        top, low = tl.lerp(tr, (i + .5) / nx), bl.lerp(br, (i + .5) / nx)
        for j in range(ny):
            hit, at, _, face, ob, _ = sc.ray_cast(dg, eye, (top.lerp(low, (j + .5) / ny) - eye).normalized(), distance=cam.data.clip_end)
            if not hit: continue
            polys = getattr(ob.evaluated_get(dg).data, "polygons", ()); slot = polys[face].material_index if 0 <= face < len(polys) else 0
            mat = ob.material_slots[slot].material if slot < len(ob.material_slots) else None
            got.setdefault(mat.name if mat else "(no material)", []).append((at - eye).length)
    return {k: sorted(v) for k, v in got.items()}


def horizon(sc):
    """Linear colour of the sky just above the horizon, in the direction the camera looks. Renders 16 x 16 pixels of sky alone."""
    import math, os, tempfile
    look = sc.camera.matrix_world.to_3x3().col[2]                                                                       # points away from the view
    s = bpy.data.scenes.new("sky probe"); s.world = sc.world; lens = bpy.data.cameras.new("sky probe"); lens.angle = .02
    cam = bpy.data.objects.new("sky probe", lens); cam.rotation_euler = (math.pi / 2 + .012, 0, math.atan2(look.x, -look.y)); s.collection.objects.link(cam); s.camera = cam
    r = s.render; r.engine = sc.render.engine; r.resolution_x = r.resolution_y = 16; r.image_settings.file_format = "OPEN_EXR"; s.frame_set(sc.frame_current)
    with tempfile.TemporaryDirectory() as d:
        r.filepath = os.path.join(d, "sky.exr"); bpy.ops.render.render(write_still=True, scene=s.name)
        im = bpy.data.images.load(r.filepath); px = im.pixels[:]; n = im.channels; bpy.data.images.remove(im)
    bpy.data.scenes.remove(s); bpy.data.objects.remove(cam); bpy.data.cameras.remove(lens)
    return tuple(round(sorted(px[c::n])[len(px) // n // 2], 4) for c in range(3))                                       # the middle value ignores a small sun disk


def main(argv):
    import argparse, collections, os, time
    p = argparse.ArgumentParser(prog="blender_haze.py"); a = p.add_argument
    a("--list", action="store_true"); a("--out"); a("--mats", default=""); a("--L", default=""); a("--color"); a("--clip"); a("--save")
    a("--frame", default=""); a("--samples", type=int, default=4); a("--pct", type=int, default=100); a("--exposure", type=float)
    q = p.parse_args(argv); sc = bpy.context.scene; r = sc.render
    if not sc.camera: raise SystemExit("the scene has no active camera")
    frames = [int(x) for x in q.frame.split(",")] if q.frame else [sc.frame_current]; sc.frame_set(frames[0])
    names = [x for x in q.mats.split(",") if x]; missing = [x for x in names if x not in bpy.data.materials]; one = q.clip or q.save
    if not q.list:
        if missing or not names or not (q.out or q.save): raise SystemExit(f"need --mats and --out. Unknown materials: {missing}. Try --list")
        if one and (not q.L or "," in q.L): raise SystemExit("--clip and --save need one chosen --L")
        if q.save and os.path.exists(q.save): raise SystemExit(f"{q.save} is already there. Give a new file name")
    sky = tuple(map(float, q.color.split(","))) if q.color else horizon(sc); print("@@ sky colour at the horizon", *sky)
    view = {} if one else seen(sc); far = lambda name: view[name][-1] if name in view else 0.
    if q.list:
        used = collections.Counter(s.material.name for o in sc.objects for s in o.material_slots if s.material)
        print("@@ objects  picture  nearest  farthest  material")
        for name in sorted({*used, *view}, key=lambda n: -far(n)):
            d = view.get(name); m = bpy.data.materials.get(name); hazed = m and m.node_tree and any(l.from_node.bl_idname == "ShaderNodeCameraData" for l in m.node_tree.links)
            print(f"@@ {used[name]:7d}", f"{len(d) / 51.84:7.1f}% {d[0]:8.1f} {d[-1]:9.1f} " if d else " not in this picture        ", name, "  <- already changes with distance" if hazed else "")
        return
    reach = max(map(far, names))
    if not (q.L or reach): raise SystemExit("the camera does not see --mats in this frame. Pick another --frame or give --L")
    steps = [float(x) for x in q.L.split(",")] if q.L else [float(f"{reach * k:.2g}") for k in (1.3, .7, .35)]
    print("@@ haze distances", *steps, f"(farthest visible {reach:.1f})" if reach else "", flush=True)
    if q.save:
        for n in names: add_haze(bpy.data.materials[n], steps[0], sky)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(q.save), copy=True); print("@@", q.save); return
    os.makedirs(q.out, exist_ok=True); r.resolution_percentage = q.pct; r.use_persistent_data = True
    if hasattr(r.image_settings, "media_type"): r.image_settings.media_type = "IMAGE"                                   # Blender 5: a scene set to video refuses PNG
    r.image_settings.file_format = "PNG"
    if r.engine.startswith("BLENDER_EEVEE"): sc.eevee.taa_render_samples = q.samples
    elif r.engine == "CYCLES": sc.cycles.samples = q.samples
    if q.exposure is not None: sc.view_settings.exposure = q.exposure

    def still(tag):
        t = time.time(); r.filepath = os.path.join(q.out, tag + ".png"); bpy.ops.render.render(write_still=True); print("@@", r.filepath, f"{time.time() - t:.1f}s", flush=True)
    if not q.clip:
        for f in frames: sc.frame_set(f); still(f"f{f:04d}_0_none")
    knobs = [add_haze(bpy.data.materials[n], steps[0], sky) for n in names]
    if q.clip:
        first, last = map(int, q.clip.split("-"))
        for f in range(first, last + 1): sc.frame_set(f); still(f"clip_{f:04d}")
        return
    for i, L in enumerate(steps, 1):
        for k in knobs: k.inputs[1].default_value = -L
        for f in frames: sc.frame_set(f); still(f"f{f:04d}_{i}_L{L:g}")


if __name__ == "__main__":
    import sys
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
