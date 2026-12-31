"""One warm lamp, a weak blue light from behind, almost nothing else: a flat, evenly lit Blender scene becomes a night room.

The .blend itself is never changed:

   blender -b scene.blend -P blender_night.py -- --target Robot --out DIR
   blender -b scene.blend -P blender_night.py -- --target Robot --save new.blend

   --target  the hero object. Everything is placed and powered from its size, so scale does not matter
   --out     folder for before.png and after.png, taken by the scene's own camera
   --save    write a new .blend with the lights in it. It does not overwrite a file
   --side    left or right: where the lamp stands, seen from the camera (default right). The blue light takes the other side
   --lamp 1  --blue 1  --fill 1   strength of each light, as a multiple of the default
   --keep    keep the lights that are already in the scene
   also      --pct 100 (picture size)   --samples 16   --exposure .3
"""
import bpy
from mathutils import Vector


def night(sc, target, side="right", lamp=1., blue=1., fill=1., keep=False, exposure=.3):
    """Light `target` for `sc.camera`. Returns the three new lights: lamp, blue, fill"""
    dg = bpy.context.evaluated_depsgraph_get(); family = [target, *target.children_recursive]
    P = [o.matrix_world @ Vector(c) for o in family if o.type == "MESH" for c in o.evaluated_get(dg).bound_box]
    if not P: raise SystemExit(f"{target.name}: no mesh here, so its size is unknown")
    lo, hi = (Vector(f(p[i] for p in P) for i in range(3)) for f in (min, max)); h = hi.z - lo.z; mid = (lo + hi) / 2
    out = sc.camera.matrix_world.translation - mid; out.z = 0; out.normalize(); right = Vector((-out.y, out.x, 0)) * (1 if side == "right" else -1)      # out: toward the camera

    def add(name, kind, watt, r, o, z, color, size, aim):
        d = bpy.data.lights.new(name, kind); d.energy = watt * (h / .4) ** 2; d.color = color                       # the numbers were chosen on a 0.4 m figure
        if kind == "AREA": d.size = size * h
        else: d.shadow_soft_size = size * h; d.spot_size = 2.15; d.spot_blend = .55
        ob = bpy.data.objects.new(name, d); sc.collection.objects.link(ob); ob.location = Vector((mid.x, mid.y, lo.z)) + right * r * h + out * o * h + Vector((0, 0, z * h))
        ob.rotation_euler = (Vector((mid.x, mid.y, lo.z + aim * h)) - ob.location).to_track_quat("-Z", "Y").to_euler(); return ob

    if not keep:
        for o in sc.objects:
            if o.type == "LIGHT": o.hide_render = True
    new = [add("Lamp warm", "SPOT", 44 * lamp, 1.15, .35, 1.85, (1, .74, .46), .11, .5),
           add("Back blue", "AREA", 9 * blue, -1.1, -1.3, 1.55, (.36, .48, 1), .9, .6),
           add("Front fill", "AREA", 9 * fill, -.8, 3.6, 1.75, (1, .84, .68), 2.7, .5)]
    new[2].data.specular_factor = .06                                                                              # no white square in shiny faces
    w = bpy.data.worlds.new("Night"); w.use_nodes = True; b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = (.020, .022, .050, 1); sc.world = w
    v = sc.view_settings; v.view_transform = "AgX"; v.look = "AgX - Medium High Contrast"; v.exposure = exposure
    return new


def main(argv):
    import argparse, os
    p = argparse.ArgumentParser(prog="blender_night.py"); a = p.add_argument
    a("--target", required=True); a("--out"); a("--save"); a("--side", choices=("left", "right"), default="right"); a("--keep", action="store_true")
    a("--lamp", type=float, default=1); a("--blue", type=float, default=1); a("--fill", type=float, default=1); a("--pct", type=int, default=100); a("--samples", type=int, default=16); a("--exposure", type=float, default=.3)
    q = p.parse_args(argv); sc = bpy.context.scene; r = sc.render; ob = bpy.data.objects.get(q.target)
    if not sc.camera: raise SystemExit("the scene has no active camera")
    if not ob: raise SystemExit(f"no object named {q.target}. Meshes here: {[o.name for o in sc.objects if o.type == 'MESH'][:30]}")
    if not (q.out or q.save): raise SystemExit("give --out, --save or both")
    if q.save and os.path.exists(q.save): raise SystemExit(f"{q.save} is already there. Give a new file name")

    def still(name):
        os.makedirs(q.out, exist_ok=True); r.filepath = os.path.abspath(os.path.join(q.out, name)); bpy.ops.render.render(write_still=True); print("@@", r.filepath, flush=True)
    was = r.resolution_percentage, r.image_settings.file_format, r.filepath
    if hasattr(r.image_settings, "media_type"): r.image_settings.media_type = "IMAGE"
    r.resolution_percentage = q.pct; r.image_settings.file_format = "PNG"
    if r.engine.startswith("BLENDER_EEVEE"): sc.eevee.taa_render_samples = q.samples
    if q.out: still("before.png")
    night(sc, ob, q.side, q.lamp, q.blue, q.fill, q.keep, q.exposure)
    if q.out: still("after.png")
    if q.save:
        r.resolution_percentage, r.image_settings.file_format, r.filepath = was
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(q.save), copy=True); print("@@", q.save)


if __name__ == "__main__":
    import sys
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
