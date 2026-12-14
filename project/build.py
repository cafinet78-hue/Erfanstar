import os, subprocess, urllib.request

os.makedirs("output", exist_ok=True)
os.makedirs("frames", exist_ok=True)

BLENDER_SCRIPT = r'''
import bpy, math

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 10
scene.cycles.max_bounces = 3
scene.cycles.use_adaptive_sampling = True
scene.render.resolution_x = 960
scene.render.resolution_y = 540
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.frame_start = 1
scene.frame_end = 120
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = 'frames/frame_'

# Dark Noir World
world = bpy.data.worlds.new("NoirWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.012, 0.018, 0.038, 1.0)
bg.inputs[1].default_value = 0.6

def make_mat(name, color, rough=0.4, metal=0.1, emit_col=None, emit_str=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit_col and emit_str > 0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emit_col, 1.0)
        elif "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = (*emit_col, 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emit_str
    return mat

mat_ground = make_mat("WetAsphalt", (0.02, 0.025, 0.035), rough=0.12, metal=0.25)
mat_coat   = make_mat("CamelCoat", (0.48, 0.34, 0.20), rough=0.55)
mat_skin   = make_mat("Skin", (0.72, 0.54, 0.42), rough=0.45)
mat_dark   = make_mat("DarkCloth", (0.06, 0.07, 0.09), rough=0.6)
mat_amber  = make_mat("NeonAmber", (1.0, 0.65, 0.15), rough=0.2, emit_col=(1.0, 0.62, 0.12), emit_str=14.0)
mat_blue   = make_mat("NeonBlue", (0.18, 0.55, 1.0), rough=0.2, emit_col=(0.15, 0.52, 1.0), emit_str=12.0)
mat_red    = make_mat("NeonRed", (0.95, 0.15, 0.22), rough=0.2, emit_col=(0.95, 0.12, 0.22), emit_str=10.0)

# Wet Reflective Street Ground
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
ground = bpy.context.active_object
ground.data.materials.append(mat_ground)

# Neo-Noir Street Pillars & Glowing Neon Strips
for side in (-1, 1):
    for i in range(5):
        y = -4 + i * 3.5
        bpy.ops.mesh.primitive_cube_add(size=1, location=(side * 3.2, y, 2.2))
        pil = bpy.context.active_object
        pil.scale = (0.35, 0.35, 2.2)
        pil.data.materials.append(mat_dark)

        bpy.ops.mesh.primitive_cube_add(size=1, location=(side * 2.8, y, 2.4))
        neon = bpy.context.active_object
        neon.scale = (0.06, 0.08, 1.5)
        neon.data.materials.append(mat_amber if side == -1 else mat_blue)

# Stylized 3D Articulated Character (Root + Body + Animated Head & Arms)
root = bpy.data.objects.new("CharacterRoot", None)
scene.collection.objects.link(root)
root.location = (0, -2.5, 0)

def add_part(kind, name, loc, scale, mat, parent):
    if kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, location=loc)
    elif kind == "cyl":
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, location=loc)
    else:
        bpy.ops.mesh.primitive_cube_add(location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    obj.parent = parent
    return obj

torso = add_part("cyl", "Torso", (0, 0, 1.15), (0.28, 0.18, 0.45), mat_coat, root)
head  = add_part("sphere", "Head", (0, 0, 1.76), (0.17, 0.19, 0.21), mat_skin, root)
hair  = add_part("sphere", "Hair", (0, 0.03, 1.81), (0.185, 0.20, 0.19), mat_dark, head)
arm_l = add_part("cyl", "ArmL", (-0.34, 0, 1.15), (0.075, 0.075, 0.36), mat_coat, root)
arm_r = add_part("cyl", "ArmR", (0.34, 0, 1.15), (0.075, 0.075, 0.36), mat_coat, root)
leg_l = add_part("cyl", "LegL", (-0.12, 0, 0.42), (0.09, 0.09, 0.42), mat_dark, root)
leg_r = add_part("cyl", "LegR", (0.12, 0, 0.42), (0.09, 0.09, 0.42), mat_dark, root)

# Animate Character Walking Forward + Turning Head + Swinging Arms/Legs
for f in range(1, 121, 6):
    t = (f - 1) / 24.0
    root.location = (0, -2.5 + t * 0.75, abs(math.sin(t * 4.2)) * 0.04)
    root.keyframe_insert(data_path="location", frame=f)

    swing = math.sin(t * 4.2) * 0.35
    arm_l.rotation_euler = (swing, 0, 0.08)
    arm_r.rotation_euler = (-swing, 0, -0.08)
    leg_l.rotation_euler = (-swing * 0.85, 0, 0)
    leg_r.rotation_euler = (swing * 0.85, 0, 0)
    for p in (arm_l, arm_r, leg_l, leg_r):
        p.keyframe_insert(data_path="rotation_euler", frame=f)

    head.rotation_euler = (0.05 * math.sin(t * 2.0), 0, math.sin(t * 1.1) * 0.28)
    head.keyframe_insert(data_path="rotation_euler", frame=f)

# Animated Glowing Floating Bokeh/Rain Orbs
for k in range(16):
    ang = k * 0.8
    x = math.cos(ang) * (1.2 + (k % 3) * 0.8)
    y = -1.5 + (k % 5) * 1.8
    z0 = 0.8 + (k % 4) * 0.7
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, location=(x, y, z0))
    orb = bpy.context.active_object
    orb.scale = (0.035, 0.035, 0.035)
    orb.data.materials.append(mat_amber if k % 3 == 0 else (mat_red if k % 3 == 1 else mat_blue))
    orb.keyframe_insert(data_path="location", frame=1)
    orb.location = (x + 0.15, y, z0 + 0.45)
    orb.keyframe_insert(data_path="location", frame=120)

# Cinematic Rim & Key Lighting
def add_light(name, ltype, loc, energy, color, size=2.0):
    ld = bpy.data.lights.new(name=name, type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == 'AREA': ld.size = size
    lo = bpy.data.objects.new(name=name, object_data=ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    return lo

add_light("KeyAmber", 'AREA', (-2.4, -2.8, 2.8), 260, (1.0, 0.72, 0.38), 2.5)
add_light("RimBlue",  'AREA', (2.6, 1.5, 2.6),  320, (0.25, 0.62, 1.0), 2.2)
add_light("BackRed",  'POINT', (0.0, 4.5, 2.2), 180, (1.0, 0.20, 0.28))

# Cinematic Orbiting 3D Camera with Depth of Field
cam_data = bpy.data.cameras.new("StudioCam")
cam_data.lens = 42
cam_data.dof.use_dof = True
cam_data.dof.focus_object = head
cam_data.dof.aperture_fstop = 2.8
cam = bpy.data.objects.new("StudioCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

track = cam.constraints.new(type='TRACK_TO')
track.target = head
track.track_axis = 'TRACK_NEGATIVE_Z'
track.up_axis = 'UP_Y'

cam.location = (-1.6, -5.0, 1.65)
cam.keyframe_insert(data_path="location", frame=1)
cam.location = (1.4, -2.2, 1.85)
cam.keyframe_insert(data_path="location", frame=120)

bpy.ops.render.render(animation=True)
'''

with open("scene_blender.py", "w", encoding="utf-8") as f:
    f.write(BLENDER_SCRIPT)

print("=== Rendering 3D Animated Character Scene in Blender (Cycles CPU) ===")
subprocess.run(["blender", "--background", "--python", "scene_blender.py"], check=True)

print("=== Downloading CC0 Noir Music from alvana-audio ===")
music_url = "https://raw.githubusercontent.com/seyedpouramir/alvana-audio/main/music/dark/game-over-1.mp3"
subprocess.run(["curl", "-fsSL", "--retry", "3", "-o", "music.mp3", music_url], check=True)

print("=== Mastering Final BT.709 / -14 LUFS MP4 with FFmpeg ===")
subprocess.run([
    "ffmpeg", "-y",
    "-framerate", "24", "-i", "frames/frame_%04d.png",
    "-i", "music.mp3",
    "-t", "5",
    "-vf", "scale=1280:720:flags=lanczos,drawbox=x=0:y=0:w=iw:h=44:color=black:t=fill,drawbox=x=0:y=ih-44:w=iw:h=44:color=black:t=fill",
    "-af", "afade=t=in:st=0:d=0.4,afade=t=out:st=4.0:d=1.0,loudnorm=I=-14.0:TP=-1.5",
    "-c:v", "libx264", "-preset", "medium", "-crf", "19",
    "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
    "output/erfanstar_blender_3d_test.mp4"
], check=True)
print("SUCCESS: output/erfanstar_blender_3d_test.mp4")
