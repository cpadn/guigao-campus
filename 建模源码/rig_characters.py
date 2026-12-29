"""Rig & export the 3 harmonious character outfits as web-ready skinned GLBs for Three.js."""
import math
import os
import sys
import bpy
from mathutils import Vector

SRC_BLEND = r"D:\贵高\2026-12-27_读取贵高校园最终版\03_最终输出\人物重构_和谐版\日系少年_和谐三套造型.blend"
OUT_DIR = r"D:\贵高\20261227_贵高校园实景精细化建模\02_思考过程\验收校样\v6_精修\棒2_角色光影\候选"
os.makedirs(OUT_DIR, exist_ok=True)

SCENES = [
    ("01 日常", "01_daily.glb"),
    ("02 蓝白校服外套", "02_uniform.glb"),
    ("03 橙红夏装", "03_summer.glb"),
]

# Anatomical bone specs in Blender space (character faces -Y, +X is character's left, +Z is up)
BONES = [
    ("Hips",       None,         (0.000, -0.010, 0.945), (0.000, -0.010, 1.065)),
    ("Spine",      "Hips",       (0.000, -0.010, 1.065), (0.000, -0.008, 1.240)),
    ("Chest",      "Spine",      (0.000, -0.008, 1.240), (0.000, -0.015, 1.445)),
    ("Neck",       "Chest",      (0.000, -0.015, 1.445), (0.000, -0.024, 1.535)),
    ("Head",       "Neck",       (0.000, -0.024, 1.535), (0.000, -0.030, 1.760)),

    ("UpperArm_L", "Chest",      ( 0.168,  0.000, 1.410), ( 0.242,  0.008, 1.145)),
    ("Forearm_L",  "UpperArm_L", ( 0.242,  0.008, 1.145), ( 0.262, -0.035, 0.900)),
    ("Hand_L",     "Forearm_L",  ( 0.262, -0.035, 0.900), ( 0.248, -0.068, 0.745)),

    ("UpperArm_R", "Chest",      (-0.168,  0.000, 1.410), (-0.242,  0.008, 1.145)),
    ("Forearm_R",  "UpperArm_R", (-0.242,  0.008, 1.145), (-0.262, -0.035, 0.900)),
    ("Hand_R",     "Forearm_R",  (-0.262, -0.035, 0.900), (-0.248, -0.068, 0.745)),

    ("Thigh_L",    "Hips",       ( 0.100, -0.010, 0.915), ( 0.103,  0.010, 0.495)),
    ("Shin_L",     "Thigh_L",    ( 0.103,  0.010, 0.495), ( 0.105, -0.018, 0.095)),
    ("Foot_L",     "Shin_L",     ( 0.105, -0.018, 0.095), ( 0.108, -0.155, 0.032)),

    ("Thigh_R",    "Hips",       (-0.100, -0.010, 0.915), (-0.103,  0.010, 0.495)),
    ("Shin_R",     "Thigh_R",    (-0.103,  0.010, 0.495), (-0.105, -0.018, 0.095)),
    ("Foot_R",     "Shin_R",     (-0.105, -0.018, 0.095), (-0.108, -0.155, 0.032)),
]

BONE_SEG = {name: (Vector(h), Vector(t)) for name, _, h, t in BONES}


def smoothstep(e0, e1, x):
    if e1 == e0:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def seg_dist_t(p, a, b):
    ab = b - a
    l2 = ab.length_squared
    if l2 < 1e-12:
        return (p - a).length, 0.0
    t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
    proj = a + ab * t
    return (p - proj).length, t


def components_below(me, cut_z):
    """Connected islands in the unscaled, world-baked mesh below a horizontal cut."""
    n = len(me.vertices)
    below = [v.co.z < cut_z for v in me.vertices]
    adj = [[] for _ in range(n)]
    for e in me.edges:
        a, b = e.vertices[0], e.vertices[1]
        if below[a] and below[b]:
            adj[a].append(b)
            adj[b].append(a)
    vis = [False] * n
    for i in range(n):
        if not below[i] or vis[i]:
            continue
        comp = []
        stack = [i]
        vis[i] = True
        while stack:
            u = stack.pop()
            comp.append(u)
            for nb in adj[u]:
                if not vis[nb]:
                    vis[nb] = True
                    stack.append(nb)
        yield comp


# First vertex connecting the two cuffs when flooding upward in the source mesh.
# Below it the two islands contain 5337 and 5330 vertices, including 182 across X=0.
PANTS_FORK_Z = 0.8226341


def classify_vertices(me, obj_name):
    if any(k in obj_name for k in ("腰带", "鞋", "发", "眉", "眼", "睫", "腕表", "包")):
        return {}
    pants = "裤" in obj_name
    role = {}
    for comp in components_below(me, PANTS_FORK_Z if pants else 1.305):
        mean_x = sum(me.vertices[u].co.x for u in comp) / len(comp)
        if pants:
            tag = "L" if mean_x > 0 else "R"
        elif mean_x > 0.145:
            tag = "L"
        elif mean_x < -0.145:
            tag = "R"
        else:
            tag = "T"
        for u in comp:
            role[u] = tag
    return role


def tailor(me, name, roles):
    """Shape the baked surface in metres. Keep the rest skeleton and UVs intact."""
    pants = "裤" in name
    skin = "全身" in name
    if not (pants or skin or any(k in name for k in ("外搭", "校服", "内搭", "包"))):
        return
    for v in me.vertices:
        p = v.co
        x, y, z = p
        side = 1 if x > 0 else -1
        if pants:
            if z >= .68:
                continue
            left = roles[v.index] == "L"
            # The right cuff sits farther forward. Keep its shoe clearance.
            t = smoothstep(.025, .23, z) * smoothstep(.63, .33, z)
            ankle = smoothstep(.22, .07, z)
            cx = .103 if left else -.136
            cy = .037 if left else -.012
            p.x = cx + (x-cx)*(1-.23*t-.075*ankle) + (.002 if left else .016)*t
            p.y = cy + (y-cy)*(1-.145*t-.05*ankle) - (.012 if left else .004)*t
            continue
        if skin and "同源 2" in name and abs(x) > .21:
            wrist = smoothstep(.87,.91,z)*smoothstep(1.06,.953,z)
            p.x += (side*.255-x)*.27*wrist
            p.y += (-.043-y)*.27*wrist
        if skin and z < .89 and abs(x) > .15:
            # Close in toward the palm, flex the shorter ulnar fingers earlier.
            ulnar = smoothstep(-.087, .002, y)
            curl = max(0., (.816+.022*ulnar-z)/.102)
            thumb = smoothstep(-.080, -.113, y)*smoothstep(.882, .81, z)
            p.x += side * (.002*smoothstep(.9, .82, z) - .026*curl**2 + .009*thumb)
            p.z += .015*curl**2 + .004*thumb
            p.y += .004*curl + .014*thumb
        # Round off the cap and carry the slope down the sleeve. Keep chest decals fixed.
        if 1.05 < z < 1.54 and abs(x) > .128:
            span = smoothstep(.128, .273, abs(x))
            shoulder = smoothstep(1.05, 1.38, z)*smoothstep(1.54, 1.47, z)
            p.x -= side * .030 * span * shoulder
            p.z -= .031 * span * shoulder * smoothstep(1.30, 1.45, z)
            p.y -= .06 * y * span * shoulder
    # Relax high-frequency dents without erasing garment folds or seams.
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    if pants:
        region = [v for v in bm.verts if .14 < v.co.z < .49]
    elif skin:
        region = [v for v in bm.verts if v.co.z < .85 and abs(v.co.x) > .15]
    else:
        region = [v for v in bm.verts if 1.29 < v.co.z < 1.46 and abs(v.co.x) > .142 and not v.is_boundary]
    for _ in range(2 if skin or pants else 5):
        bmesh.ops.smooth_vert(bm, verts=region, factor=.29, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(me)
    bm.free()
    me.update()



def compute_weights(obj_name, p, topo_tag=None):
    """Return dict[bone_name -> weight] summing to 1.0 (<= 4 bones)."""
    # Rigid facial & hair attachments -> 100% Head
    if any(k in obj_name for k in ("发", "眉", "眼", "睫")):
        return {"Head": 1.0}

    # Watch -> 100% forearm of its side
    if "腕表" in obj_name:
        return {"Forearm_L" if p.x >= 0 else "Forearm_R": 1.0}

    # Canvas tote bag -> follows Chest/Spine cleanly
    if "包" in obj_name:
        if p.z > 1.30:
            w_arm = 0.22 * smoothstep(0.15, 0.22, abs(p.x))
            arm_b = "UpperArm_L" if p.x >= 0 else "UpperArm_R"
            return {"Chest": 1.0 - w_arm, arm_b: w_arm} if w_arm > 0.01 else {"Chest": 1.0}
        w_sp = smoothstep(1.26, 1.02, p.z)
        w_hip = smoothstep(1.04, 0.88, p.z) * 0.45
        w_ch = max(0.0, 1.0 - w_sp)
        w_sp = max(0.0, w_sp - w_hip)
        return {"Chest": w_ch, "Spine": w_sp, "Hips": w_hip}

    # Shoes -> Foot_L/R with smooth ankle blend at cuff
    if "鞋" in obj_name:
        sfx = "_L" if p.x >= 0 else "_R"
        w_shin = smoothstep(0.095, 0.155, p.z)
        return {f"Foot{sfx}": 1.0 - w_shin, f"Shin{sfx}": w_shin}

    x, y, z = p.x, p.y, p.z
    ax = abs(x)
    sfx = "_L" if x >= 0 else "_R"

    # 1. Head & Neck zone
    if z >= 1.545:
        return {"Head": 1.0}
    if z >= 1.445 and ax < 0.14:
        w_head = smoothstep(1.485, 1.545, z)
        w_neck = smoothstep(1.445, 1.490, z) * (1.0 - w_head)
        w_chest = max(0.0, 1.0 - w_head - w_neck)
        return {"Head": w_head, "Neck": w_neck, "Chest": w_chest}

    # 2. Arms vs Torso (topologically exact below armpit z < 1.305, smooth deltoid blend above!)
    is_pants = ("裤" in obj_name) or ("腰带" in obj_name)
    if not is_pants and z >= 0.65 and z <= 1.50:
        arm_blend = 0.0
        arm_sfx = sfx
        if topo_tag in ("L", "R"):
            arm_blend = 1.0
            arm_sfx = "_L" if topo_tag == "L" else "_R"
        elif topo_tag == "T":
            arm_blend = 0.0
        elif z >= 1.305 and ax >= 0.123:
            # Smooth deltoid shoulder cap transition above armpit seam
            d_ua, _ = seg_dist_t(p, *BONE_SEG[f"UpperArm{sfx}"])
            torso_half = 0.148 + 0.017 * smoothstep(1.30, 1.44, z)
            arm_blend = smoothstep(torso_half - 0.025, torso_half + 0.043, ax) if d_ua < 0.13 else 0.0

        if arm_blend > 0.01:
            if z > 1.19:
                w_ua, w_fa, w_ha = 1.0, 0.0, 0.0
            elif z > 1.08:
                w_fa = smoothstep(1.19, 1.09, z)
                w_ua, w_ha = 1.0 - w_fa, 0.0
            elif z > 0.94:
                w_ua, w_fa, w_ha = 0.0, 1.0, 0.0
            elif z > 0.855:
                w_ha = smoothstep(0.94, 0.86, z)
                w_ua, w_fa = 0.0, 1.0 - w_ha
            else:
                w_ua, w_fa, w_ha = 0.0, 0.0, 1.0

            out = {}
            if arm_blend < 0.999:
                out["Chest"] = 1.0 - arm_blend
            if w_ua > 0.001:
                out[f"UpperArm{arm_sfx}"] = arm_blend * w_ua
            if w_fa > 0.001:
                out[f"Forearm{arm_sfx}"] = arm_blend * w_fa
            if w_ha > 0.001:
                out[f"Hand{arm_sfx}"] = arm_blend * w_ha
            return out

    # 3. Torso (Hips -> Spine -> Chest -> Neck) above crotch
    if z >= 0.955 or topo_tag == "T":
        w_neck = smoothstep(1.415, 1.465, z) * (1.0 - smoothstep(0.08, 0.14, ax))
        w_chest = smoothstep(1.175, 1.295, z) * (1.0 - w_neck)
        w_spine = smoothstep(0.985, 1.095, z) * (1.0 - w_chest - w_neck)
        w_hips = max(0.0, 1.0 - w_neck - w_chest - w_spine)
        return {"Hips": w_hips, "Spine": w_spine, "Chest": w_chest, "Neck": w_neck}

    # Keep the whole tube on its own leg, even where folds cross the midline.
    # The inseam reaches Hips at the fork, the outside follows the thigh to the hip.
    if "裤" in obj_name:
        if topo_tag:
            sfx = "_" + topo_tag
        if z >= 0.65:
            outside = smoothstep(0.012, 0.15, ax)
            end = PANTS_FORK_Z + (0.955 - PANTS_FORK_Z) * outside
            w_thigh = 1.0 - smoothstep(0.65 + 0.075 * outside, end, z)
            return {"Hips": 1.0 - w_thigh, f"Thigh{sfx}": w_thigh}
        # Spread the bend over the loose cloth, keeping the hem with the shoe.
        if z >= 0.39:
            w_shin = smoothstep(0.589, 0.401, z)
            return {f"Thigh{sfx}": 1.0 - w_shin, f"Shin{sfx}": w_shin}
        w_foot = smoothstep(0.176, 0.073, z)
        return {f"Shin{sfx}": 1.0 - w_foot, f"Foot{sfx}": w_foot}

    # 4. Original pelvis transition for non-trouser meshes
    if z >= 0.835:
        # Smoothly transition from Hips at top to Thigh_L/R at bottom
        w_thigh = smoothstep(0.950, 0.840, z)
        # Near centerline (|x| < 0.025) keep slightly more Hips so crotch stays smooth
        center_damp = 0.65 + 0.35 * smoothstep(0.0, 0.045, ax)
        w_thigh *= center_damp
        return {"Hips": 1.0 - w_thigh, f"Thigh{sfx}": w_thigh}

    # 5. Thigh, knee and ankle on the assigned side
    if z >= 0.555:
        return {f"Thigh{sfx}": 1.0}
    if z >= 0.435:
        w_shin = smoothstep(0.555, 0.435, z)
        return {f"Thigh{sfx}": 1.0 - w_shin, f"Shin{sfx}": w_shin}
    if z >= 0.135:
        return {f"Shin{sfx}": 1.0}
    if z >= 0.065:
        w_foot = smoothstep(0.135, 0.065, z)
        return {f"Shin{sfx}": 1.0 - w_foot, f"Foot{sfx}": w_foot}
    return {f"Foot{sfx}": 1.0}


def build_armature(scene, name, scale_f=1.0, z_shift=0.0):
    arm_data = bpy.data.armatures.new(name + "_Armature")
    arm_obj = bpy.data.objects.new(name + "_Rig", arm_data)
    scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    ebones = arm_data.edit_bones
    created = {}
    for bname, parent_name, head, tail in BONES:
        eb = ebones.new(bname)
        eb.head = Vector((head[0] * scale_f, head[1] * scale_f, (head[2] + z_shift) * scale_f))
        eb.tail = Vector((tail[0] * scale_f, tail[1] * scale_f, (tail[2] + z_shift) * scale_f))
        eb.roll = 0.0
        if parent_name:
            eb.parent = created[parent_name]
            eb.use_connect = False
        created[bname] = eb
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def downsample_packed_images(max_dim=1024):
    """Keep textures crisp (1024px) while keeping GLB files snappy (~3-5 MB) for web."""
    for img in bpy.data.images:
        if img.size[0] > max_dim or img.size[1] > max_dim:
            scale = max_dim / max(img.size[0], img.size[1])
            nw = max(64, int(round(img.size[0] * scale)))
            nh = max(64, int(round(img.size[1] * scale)))
            try:
                img.scale(nw, nh)
            except Exception as e:
                print("Warn scale img:", img.name, e)


def process_scene(scene_name, out_filename):
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
    downsample_packed_images(1024)

    scene = bpy.data.scenes[scene_name]
    bpy.context.window.scene = scene

    # Remove studio backdrop planes completely so exporter cannot touch them
    for o in list(bpy.data.objects):
        if "地台" in o.name or (o.type == "MESH" and o.data and o.data.name.startswith("Plane")):
            bpy.data.objects.remove(o, do_unlink=True)

    # Collect target mesh objects in this scene (strictly exclude studio planes/backdrops)
    src_objs = []
    for o in list(scene.objects):
        if o.type != "MESH" or o.hide_render:
            continue
        if o.dimensions.x > 1.5 or o.dimensions.y > 1.5:
            continue
        src_objs.append(o)

    exp_col = bpy.data.collections.new("ExportRig")
    scene.collection.children.link(exp_col)

    deps = bpy.context.evaluated_depsgraph_get()
    for src in src_objs:
        base_verts = len(src.data.vertices)
        for mod in src.modifiers:
            if mod.type == "SUBSURF":
                # Keep subsurf=0 on already-dense meshes (>4500 verts) for crisp 40k-tri 60FPS web models
                lvl = 0 if base_verts > 4500 else 1
                mod.levels = min(mod.levels, lvl)
                mod.render_levels = min(mod.render_levels, lvl)

    deps.update()

    min_z, max_z = 1e9, -1e9
    baked_data = []
    for src in src_objs:
        ev = src.evaluated_get(deps)
        me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=deps)
        me.transform(src.matrix_world)
        for v in me.vertices:
            if v.co.z < min_z:
                min_z = v.co.z
            if v.co.z > max_z:
                max_z = v.co.z
        baked_data.append((src.name, me))

    height = max_z - min_z
    scale_f = 1.73 / height if height > 0.5 else 1.0
    z_shift = -min_z

    arm_obj = build_armature(scene, out_filename.replace(".glb", ""), scale_f, z_shift)
    scene.collection.objects.unlink(arm_obj)
    exp_col.objects.link(arm_obj)

    exported_meshes = []
    for orig_name, me in baked_data:
        obj = bpy.data.objects.new(orig_name + "_Rigged", me)
        exp_col.objects.link(obj)
        obj.vertex_groups.clear()
        vgs = {bname: obj.vertex_groups.new(name=bname) for bname, _, _, _ in BONES}

        topo_roles = classify_vertices(me, orig_name)
        tailor(me, orig_name, topo_roles)
        for v in me.vertices:
            # Compute weights in original anatomical space BEFORE scaling/shifting
            wmap = compute_weights(orig_name, v.co, topo_roles.get(v.index))
            items = [(k, val) for k, val in wmap.items() if val > 1e-4]
            items.sort(key=lambda kv: -kv[1])
            items = items[:4]
            tot = sum(val for _, val in items)
            if tot <= 0:
                items = [("Hips", 1.0)]
                tot = 1.0
            for k, val in items:
                vgs[k].add([v.index], val / tot, "REPLACE")
            # Bake normalized scale & foot-on-floor directly into mesh vertices (root identity transform -> 0 glTF warnings!)
            v.co = Vector((v.co.x * scale_f, v.co.y * scale_f, (v.co.z + z_shift) * scale_f))

        me.update()
        # Keep skinned mesh at scene root (NOT parented under arm_obj) per glTF 2.0 spec -> 0 warnings!
        mod = obj.modifiers.new(name="Armature", type="ARMATURE")
        mod.object = arm_obj
        exported_meshes.append(obj)

    bpy.context.view_layer.update()

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    for o in exported_meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj

    out_path = os.path.join(OUT_DIR, out_filename)
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_skins=True,
        export_all_influences=False,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_jpeg_quality=85,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_animations=False,
    )
    sz = os.path.getsize(out_path) / (1024 * 1024)
    tris = sum(len(o.data.polygons) for o in exported_meshes)
    print(f"EXPORTED {out_filename}: {sz:.2f} MB, {len(exported_meshes)} meshes, {tris} polys, scale={scale_f:.4f}, minZ={min_z:.4f}")


if __name__ == "__main__":
    for sc_name, fname in SCENES:
        process_scene(sc_name, fname)
    print("ALL_CHARACTERS_RIGGED_OK")
