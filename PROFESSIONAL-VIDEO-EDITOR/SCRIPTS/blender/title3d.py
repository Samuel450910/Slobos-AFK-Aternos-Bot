"""3D title with real extruded + bevelled geometry (Blender, Cycles CPU, transparent background).

Run through the wrapper (it encodes the PNG frames to ProRes 4444 with alpha):
  .venv/bin/python SCRIPTS/title3d.py "EPISÓDIO 1" EXPORTS/ep1_title.mov --canvas 1920x1080 --seconds 2.5
or directly:
  blender -b -P SCRIPTS/blender/title3d.py -- --text "EPISÓDIO 1" --font FONTS/Anton-Regular.ttf --out CACHE/t3d/ \
          --w 1920 --h 1080 --fps 30 --frames 75 --samples 32 --style gold
Animation: text swings in (Y rotation -38° -> -8°, expo ease-out) while the camera pushes in; a bright
rim light sweeps across the bevel. Styles: gold, chrome, neon, plastic.
"""
import argparse
import math
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--text", required=True)
ap.add_argument("--font", required=True)
ap.add_argument("--out", required=True, help="output folder for PNG frames")
ap.add_argument("--w", type=int, default=1920)
ap.add_argument("--h", type=int, default=1080)
ap.add_argument("--fps", type=int, default=30)
ap.add_argument("--frames", type=int, default=75)
ap.add_argument("--samples", type=int, default=32)
ap.add_argument("--style", default="gold", choices=["gold", "chrome", "neon", "plastic"])
ap.add_argument("--color", default=None, help="hex base colour (plastic/neon)")
ap.add_argument("--still", action="store_true", help="render only the last (settled) frame")
a = ap.parse_args(argv)

STYLES = {  # base colour, metallic, roughness, emission strength
    "gold": ((1.0, 0.6, 0.14), 1.0, 0.2, 0.0),
    "chrome": ((0.92, 0.93, 0.95), 1.0, 0.08, 0.0),
    "neon": ((0.21, 0.85, 1.0), 0.0, 0.4, 6.0),
    "plastic": ((1.0, 0.9, 0.0), 0.0, 0.35, 0.0),
}


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = a.samples
sc.cycles.use_denoising = True
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.04
sc.cycles.max_bounces = 4
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 3
sc.cycles.transmission_bounces = 0
sc.cycles.volume_bounces = 0
sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False
sc.render.use_persistent_data = True
sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y = a.w, a.h
sc.render.fps = a.fps
sc.frame_start, sc.frame_end = 1, a.frames
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.render.image_settings.color_depth = "8"
sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
sc.view_settings.look = "None"

# --- text geometry
font = bpy.data.fonts.load(a.font)
cu = bpy.data.curves.new("title", "FONT")
cu.body = a.text
cu.font = font
cu.align_x, cu.align_y = "CENTER", "CENTER"
cu.extrude = 0.12
cu.bevel_depth = 0.018
cu.bevel_resolution = 4
cu.size = 1.0
txt = bpy.data.objects.new("title", cu)
sc.collection.objects.link(txt)
bpy.context.view_layer.update()
# fit: the text may use ~72% of the frame width at the final camera distance (it rests turned -8°,
# so the near side is a bit larger).
width = txt.dimensions.x or 1.0
cam_d, fov = 7.0, math.radians(32)
vis_w = 2 * cam_d * math.tan(fov / 2)        # sensor fit is always HORIZONTAL -> fov spans the width
s = min(1.6, 0.72 * vis_w / width)
txt.scale = (s, s, s)

# --- material
base, metal, rough, emit = STYLES[a.style]
if a.color:
    base = hex2rgb(a.color)
mat = bpy.data.materials.new("title_mat")
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value = (*base, 1)
bsdf.inputs["Metallic"].default_value = metal
bsdf.inputs["Roughness"].default_value = rough
if emit:
    bsdf.inputs["Emission Color"].default_value = (*base, 1)
    bsdf.inputs["Emission Strength"].default_value = emit
txt.data.materials.append(mat)

# --- lights: key, fill, moving rim (the "light sweep")
def area(name, loc, energy, size, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.size, ld.color = energy, size, color
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    sc.collection.objects.link(ob)
    c = ob.constraints.new("TRACK_TO")
    c.target = txt
    return ob


area("key", (-4, -6, 5), 900, 5)
area("fill", (6, -4, 1), 250, 6, (0.75, 0.85, 1.0))
rim = area("rim", (-8, 3, 2), 1600, 1.2)
rim.keyframe_insert("location", frame=1)
rim.location = (8, 3, 2)
rim.keyframe_insert("location", frame=a.frames)

# softbox behind the camera: what the front faces of metal letters reflect (invisible to the camera)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -16, 1.5), rotation=(math.radians(90), 0, 0))
box = bpy.context.active_object
box.scale = (22, 7, 1)
bm = bpy.data.materials.new("softbox")
bm.use_nodes = True
nodes = bm.node_tree.nodes
nodes.clear()
em = nodes.new("ShaderNodeEmission")
em.inputs["Strength"].default_value = 1.3
tc = nodes.new("ShaderNodeTexCoord")
gr = nodes.new("ShaderNodeTexGradient")
rp = nodes.new("ShaderNodeValToRGB")
rp.color_ramp.elements[0].color = (0.15, 0.15, 0.17, 1)
rp.color_ramp.elements[1].color = (1.0, 0.98, 0.95, 1)
sep = nodes.new("ShaderNodeSeparateXYZ")
cmb = nodes.new("ShaderNodeCombineXYZ")
out = nodes.new("ShaderNodeOutputMaterial")
bm.node_tree.links.new(tc.outputs["UV"], sep.inputs["Vector"])
bm.node_tree.links.new(sep.outputs["Y"], cmb.inputs["X"])       # vertical gradient on the softbox
bm.node_tree.links.new(cmb.outputs["Vector"], gr.inputs["Vector"])
bm.node_tree.links.new(gr.outputs["Color"], rp.inputs["Fac"])
bm.node_tree.links.new(rp.outputs["Color"], em.inputs["Color"])
bm.node_tree.links.new(em.outputs["Emission"], out.inputs["Surface"])
box.data.materials.append(bm)
box.visible_camera = False
box.visible_shadow = False

# reflections for metals: a bright gradient world that is invisible to the camera
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
nt = w.node_tree
bg = nt.nodes["Background"]
grad = nt.nodes.new("ShaderNodeTexGradient")
coord = nt.nodes.new("ShaderNodeTexCoord")
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (0.02, 0.02, 0.03, 1)
ramp.color_ramp.elements[1].color = (1.4, 1.3, 1.2, 1)
nt.links.new(coord.outputs["Generated"], grad.inputs["Vector"])
nt.links.new(grad.outputs["Color"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 1.6

# --- camera + animation
cd = bpy.data.cameras.new("cam")
cd.angle = fov
cd.sensor_fit = "HORIZONTAL"
cam = bpy.data.objects.new("cam", cd)
sc.collection.objects.link(cam)
sc.camera = cam
cam.rotation_euler = (math.radians(90), 0, 0)
cam.location = (0, -(cam_d + 4), 0)
cam.keyframe_insert("location", frame=1)
cam.location = (0, -cam_d, 0)
cam.keyframe_insert("location", frame=int(a.frames * 0.55))
txt.rotation_euler = (math.radians(90 + 12), 0, math.radians(-38))
txt.keyframe_insert("rotation_euler", frame=1)
txt.rotation_euler = (math.radians(90), 0, math.radians(-8))
txt.keyframe_insert("rotation_euler", frame=int(a.frames * 0.55))
for ob in (cam, txt):
    ad = ob.animation_data
    fcurves = []
    if ad and ad.action:
        act = ad.action
        if hasattr(act, "fcurves"):
            fcurves = list(act.fcurves)
        else:  # Blender 5 layered actions
            for layer in act.layers:
                for strip in layer.strips:
                    for cb in strip.channelbags:
                        fcurves += list(cb.fcurves)
    for fc in fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "EXPO"
            kp.easing = "EASE_OUT"

if a.still:
    sc.frame_start = a.frames
sc.render.filepath = a.out.rstrip("/") + "/f_"
bpy.ops.render.render(animation=True)
print("TITLE3D_DONE", a.out)
