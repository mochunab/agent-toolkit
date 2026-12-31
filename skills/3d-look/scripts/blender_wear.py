"""Make new-looking paint old: chips down to dark metal, streaks, grime, uneven shine. Works on Principled materials.

The .blend itself is never changed:

   blender -b scene.blend -P blender_wear.py -- --mats Cream,Orange --out DIR
   blender -b scene.blend -P blender_wear.py -- --mats Cream,Orange --wear 1 --save new.blend

   --mats   painted materials. Leave out eyes, screens and glass
   --size   height of the object in scene units. Left out, it is taken from the largest object that uses --mats
   --wear   0.5 is a well kept toy, 1 shows on a phone screen, 1.6 is a wreck (default 1)
   --out    folder for before.png and after.png, taken by the scene's own camera
   --save   write a new .blend. It does not overwrite a file
   also     --pct 100 (picture size)   --samples 16
"""
import bpy


def add_wear(mat, size, wear=1.):
    """Lay chips, streaks and grime over whatever colour the material has now. `size`: height of the object in scene units"""
    tree = mat.node_tree; nodes, links = tree.nodes, tree.links; b = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not b: raise SystemExit(f"{mat.name}: no Principled BSDF, so there is no paint to age")

    def node(kind, op=None, **k):
        n = nodes.new("ShaderNode" + kind)
        if op: n.operation = op
        for q, v in k.items(): put(n.inputs[q], v)
        return n
    def put(sock, v): links.new(v, sock) if isinstance(v, bpy.types.NodeSocket) else setattr(sock, "default_value", v)
    def math(op, x, y): n = node("Math", op); put(n.inputs[0], x); put(n.inputs[1], y); return n.outputs[0]
    def span(v, a, z, lo=0., hi=1.): n = node("MapRange"); n.clamp = True; [put(n.inputs[i], x) for i, x in enumerate((v, a, z, lo, hi))]; return n.outputs[0]
    def mix(f, x, y, how="MIX"): n = nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = how; put(n.inputs[0], f); put(n.inputs[6], x); put(n.inputs[7], y); return n.outputs[2]
    at = node("TexCoord").outputs["Object"]; k = 2.8 / size                                                          # patterns were chosen on a 0.4 m figure with scale 7
    def noise(scale, detail=8, rough=.6, v=at): return node("TexNoise", Vector=v, Scale=scale * k, Detail=detail, Roughness=rough).outputs[0]
    s = b.inputs["Base Color"]; c = s.links[0].from_socket if s.links else tuple(s.default_value)

    c = mix(span(noise(1.3), .35, .7, 0, .32 * wear), c, (.15, .10, .05, 1), "MULTIPLY"); c = mix(span(noise(9), .45, .75, 0, .27 * wear), c, (.25, .20, .11, 1), "MULTIPLY")      # grime
    long = node("Mapping", Vector=at); long.inputs["Scale"].default_value = (7, 7, .55); c = mix(span(noise(1, 6, .6, long.outputs[0]), .56, .74, 0, .55 * wear), c, (.14, .05, .015, 1), "MULTIPLY")      # streaks running down
    chip = span(math("ADD", noise(6.5, 12, .68), span(noise(1.7, 3), .5 - .12 * wear, .72, 0, .11)), .70 - .05 * wear, .715 - .05 * wear)
    c = mix(chip, c, mix(span(noise(23, 4), .4, .62), (.17, .16, .15, 1), (.12, .05, .022, 1)))                      # bare metal, partly rusty
    old = b.inputs["Roughness"].default_value; bump = node("Bump", Strength=.5, Distance=.015 * size, Height=math("MULTIPLY", chip, -1.))
    for l in list(b.inputs["Normal"].links): links.new(l.from_socket, bump.inputs["Normal"])
    put(s, c); put(b.inputs["Metallic"], math("MULTIPLY", chip, .75)); put(b.inputs["Normal"], bump.outputs[0])
    if not b.inputs["Roughness"].links: put(b.inputs["Roughness"], span(noise(4), .3, .7, max(.05, old - .1), min(1, old + .22)))


def main(argv):
    import argparse, os
    p = argparse.ArgumentParser(prog="blender_wear.py"); a = p.add_argument
    a("--mats", required=True); a("--size", type=float); a("--wear", type=float, default=1); a("--out"); a("--save"); a("--pct", type=int, default=100); a("--samples", type=int, default=16)
    q = p.parse_args(argv); sc = bpy.context.scene; r = sc.render; names = [x for x in q.mats.split(",") if x]; missing = [x for x in names if x not in bpy.data.materials]
    if missing: raise SystemExit(f"unknown materials: {missing}. Here: {[m.name for m in bpy.data.materials][:40]}")
    if not (q.out or q.save): raise SystemExit("give --out, --save or both")
    if q.save and os.path.exists(q.save): raise SystemExit(f"{q.save} is already there. Give a new file name")
    users = [o for o in sc.objects if o.type == "MESH" and any(s.material and s.material.name in names for s in o.material_slots)]
    size = q.size or max((max(o.bound_box[i][2] for i in range(8)) - min(o.bound_box[i][2] for i in range(8)) for o in users), default=0)      # object coordinates, so before object scale
    if not size: raise SystemExit("no object uses these materials. Give --size")
    print(f"@@ size {size:.3g}")

    def still(name):
        os.makedirs(q.out, exist_ok=True); r.filepath = os.path.abspath(os.path.join(q.out, name)); bpy.ops.render.render(write_still=True); print("@@", r.filepath, flush=True)
    was = r.resolution_percentage, r.image_settings.file_format, r.filepath
    if hasattr(r.image_settings, "media_type"): r.image_settings.media_type = "IMAGE"
    r.resolution_percentage = q.pct; r.image_settings.file_format = "PNG"
    if r.engine.startswith("BLENDER_EEVEE"): sc.eevee.taa_render_samples = q.samples
    if q.out and sc.camera: still("before.png")
    for n in names: add_wear(bpy.data.materials[n], size, q.wear)
    if q.out and sc.camera: still("after.png")
    if q.save:
        r.resolution_percentage, r.image_settings.file_format, r.filepath = was
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(q.save), copy=True); print("@@", q.save)


if __name__ == "__main__":
    import sys
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
