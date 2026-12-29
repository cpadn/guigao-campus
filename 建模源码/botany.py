"""校园乔木与写实岭南植物系统（V4 丰盈舒展精修版）。
面向 Blender Cycles 与 Three.js 双端视觉舒适度深度重构：
- 全叶片升级为 6 顶点微拱圆润曲面卵叶（光滑法线过渡，彻底告别 4 顶点菱形折纸感）；
- 乔木主干与三级分枝采用优雅舒展的岭南大树伞冠姿态（自然板根、柔和枝干过渡、丰盈连贯且具呼吸感）；
- 宫粉紫荆改为「温润翠叶承托柔雅粉白花云」，去除刺眼霓虹碎屑感；
- Cycles 端注入 Object Info 个体微色差与柔和叶片半透光，glTF 端严格保留远景 LOD 饱满度。
"""
from functools import lru_cache
from math import sin, cos, pi, sqrt
from random import Random
from mathutils import Vector
from kit import Mesh, material, rgb, mix, M


def _foliage_material(name, lo, hi, base_hex=None, rough=0.66, translucent=0.38, spec=0.22):
    """兼顾 glTF 标准 PBR 与 Cycles 真实叶片透光及个体自然色差的写实叶材。"""
    if base_hex is None:
        base_col = tuple(a * 0.48 + b * 0.52 for a, b in zip(rgb(lo), rgb(hi)))
    else:
        base_col = rgb(base_hex)
    m = material(name, lo, rough)
    m.diffuse_color = base_col
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new
    sh = nodes.get('Principled BSDF')
    sh.inputs['Base Color'].default_value = base_col
    sh.inputs['Roughness'].default_value = rough
    if 'Specular IOR Level' in sh.inputs:
        sh.inputs['Specular IOR Level'].default_value = spec

    nt = nodes.new
    out = nt('ShaderNodeOutputMaterial')
    out.target = 'CYCLES'

    geom = nt('ShaderNodeNewGeometry')
    obj_info = nt('ShaderNodeObjectInfo')

    broad = nt('ShaderNodeTexNoise')
    broad.inputs['Scale'].default_value = 1.65
    broad.inputs['Detail'].default_value = 3.8
    broad.inputs['Roughness'].default_value = 0.60
    link(geom.outputs['Position'], broad.inputs[0])

    fine = nt('ShaderNodeTexNoise')
    fine.inputs['Scale'].default_value = 32.0
    fine.inputs['Detail'].default_value = 4.2
    fine.inputs['Roughness'].default_value = 0.65
    link(geom.outputs['Position'], fine.inputs[0])

    blend = nt('ShaderNodeMix')
    blend.data_type = 'FLOAT'
    blend.inputs[0].default_value = 0.34
    link(broad.outputs['Fac'], blend.inputs[2])
    link(fine.outputs['Fac'], blend.inputs[3])

    ramp = nt('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.24
    ramp.color_ramp.elements[0].color = rgb(lo)
    ramp.color_ramp.elements[1].position = 0.76
    ramp.color_ramp.elements[1].color = rgb(hi)
    link(blend.outputs[0], ramp.inputs[0])

    # 利用对象随机值给相邻同模板乔木注入轻微自然的色相与明度呼吸感（仅 Cycles）
    h_map = nt('ShaderNodeMapRange')
    h_map.inputs[1].default_value = 0.0
    h_map.inputs[2].default_value = 1.0
    h_map.inputs[3].default_value = 0.484
    h_map.inputs[4].default_value = 0.516
    link(obj_info.outputs['Random'], h_map.inputs[0])

    v_map = nt('ShaderNodeMapRange')
    v_map.inputs[1].default_value = 0.0
    v_map.inputs[2].default_value = 1.0
    v_map.inputs[3].default_value = 0.89
    v_map.inputs[4].default_value = 1.11
    link(obj_info.outputs['Random'], v_map.inputs[0])

    hsv = nt('ShaderNodeHueSaturation')
    hsv.inputs['Saturation'].default_value = 0.96
    link(h_map.outputs[0], hsv.inputs['Hue'])
    link(v_map.outputs[0], hsv.inputs['Value'])
    link(ramp.outputs[0], hsv.inputs['Color'])

    bump = nt('ShaderNodeBump')
    bump.inputs['Distance'].default_value = 0.008
    bump.inputs['Strength'].default_value = 0.18
    link(fine.outputs['Fac'], bump.inputs['Height'])

    front = nt('ShaderNodeBsdfPrincipled')
    front.inputs['Roughness'].default_value = rough * 0.84
    if 'Specular IOR Level' in front.inputs:
        front.inputs['Specular IOR Level'].default_value = spec
    if 'Coat Weight' in front.inputs:
        front.inputs['Coat Weight'].default_value = 0.12
        front.inputs['Coat Roughness'].default_value = 0.34
    link(hsv.outputs['Color'], front.inputs['Base Color'])
    link(bump.outputs['Normal'], front.inputs['Normal'])

    back = nt('ShaderNodeBsdfTranslucent')
    link(hsv.outputs['Color'], back.inputs['Color'])
    link(bump.outputs['Normal'], back.inputs['Normal'])

    scatter = nt('ShaderNodeMixShader')
    scatter.inputs[0].default_value = translucent
    link(front.outputs[0], scatter.inputs[1])
    link(back.outputs[0], scatter.inputs[2])
    link(scatter.outputs[0], out.inputs['Surface'])

    for i, col in enumerate(((geom, obj_info), (broad, fine, h_map, v_map), (blend,), (ramp, hsv, bump), (front, back), (scatter,), (out,))):
        for j, node in enumerate(col):
            node.location = (-1320 + i * 210, -420 - j * 220)
    return m


def _bark_material(name, lo, hi, rough=0.90):
    """带纵向细腻树皮纹理与温和木质色调的写实树干材质。"""
    base_col = tuple(a * 0.48 + b * 0.52 for a, b in zip(rgb(lo), rgb(hi)))
    m = material(name, lo, rough)
    m.diffuse_color = base_col
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new
    sh = nodes.get('Principled BSDF')
    sh.inputs['Base Color'].default_value = base_col
    sh.inputs['Roughness'].default_value = rough

    nt = nodes.new
    out = nt('ShaderNodeOutputMaterial')
    out.target = 'CYCLES'
    geom = nt('ShaderNodeNewGeometry')
    stretch = nt('ShaderNodeVectorMath')
    stretch.operation = 'MULTIPLY'
    stretch.inputs[1].default_value = (7.4, 7.4, 1.32)
    link(geom.outputs['Position'], stretch.inputs[0])

    noise = nt('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 4.0
    noise.inputs['Detail'].default_value = 6.5
    noise.inputs['Roughness'].default_value = 0.70
    link(stretch.outputs[0], noise.inputs[0])

    ramp = nt('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = rgb(lo)
    ramp.color_ramp.elements[1].position = 0.74
    ramp.color_ramp.elements[1].color = rgb(hi)
    link(noise.outputs['Fac'], ramp.inputs[0])

    bump = nt('ShaderNodeBump')
    bump.inputs['Distance'].default_value = 0.018
    bump.inputs['Strength'].default_value = 0.48
    link(noise.outputs['Fac'], bump.inputs['Height'])

    bsdf = nt('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = rough
    link(ramp.outputs[0], bsdf.inputs['Base Color'])
    link(bump.outputs['Normal'], bsdf.inputs['Normal'])
    link(bsdf.outputs[0], out.inputs['Surface'])
    return m


def _mat(key, fallback):
    return key if key in M else fallback


def palette():
    material('Tree.Lime', 'e2dfd4', 0.90, 0, 26)
    material('Canopy.Trumpet', 'f6c536', .63)
    material('Canopy.Lemon', 'ffe683', .61)
    material('Tree.Soil', '473a2f', 0.95, 0, 42)
    _bark_material('Tree.Bark', '4b3e33', '705f50', 0.91)
    _bark_material('Tree.BarkDark', '3a2f26', '594a3d', 0.92)

    # 温润舒服、呼吸感强的写实岭南植物色板（告别死黑墨绿与霓虹刺眼洋红）
    for name, lo, hi, base_hex, rough, trans, spec in (
        ('Canopy.Deep',    '213c26', '385a34', '2c4b2d', 0.72, 0.28, 0.20),
        ('Canopy.Green',   '33562f', '567a40', '446837', 0.66, 0.36, 0.24),
        ('Canopy.Tips',    '587b39', '87a354', '6e8f45', 0.60, 0.44, 0.26),
        ('Canopy.Sage',    '2d5140', '517860', '3e6550', 0.68, 0.34, 0.22),
        # 柔雅宫粉紫荆 / 羊蹄甲（干枯玫瑰粉 → 柔樱粉 → 珍珠粉白，绝不艳俗刺眼）
        ('Canopy.Petal',   '9e5673', 'c97c9b', 'b56a88', 0.56, 0.44, 0.18),
        ('Canopy.Blush',   'c887a4', 'e8bbd0', 'd9a1ba', 0.52, 0.48, 0.16),
        ('Canopy.Snow',    'e7d0dc', 'faf2f6', 'f2e2ea', 0.48, 0.52, 0.15),
        # 垂柳清新柔绿系（前缀 Leaf.，自动归入 WebGL family === 6）
        ('Leaf.WillowDark', '2e502c', '4c7139', '3d6033', 0.68, 0.38, 0.20),
        ('Leaf.WillowMid',  '486d37', '709248', '5b803f', 0.64, 0.42, 0.22),
        ('Leaf.WillowTip',  '688c40', '94b05a', '7e9e4c', 0.60, 0.46, 0.24),
        # 红叶石楠温润新梢（前缀 Leaf.）
        ('Leaf.Photinia',   '742c34', 'a64b4b', '8d3c40', 0.58, 0.30, 0.28),
    ):
        _foliage_material(name, lo, hi, base_hex, rough, trans, spec)


def _frame(v):
    vn = v.normalized()
    ref = Vector((0, 0, 1)) if abs(vn.z) < 0.88 else Vector((1, 0, 0))
    u = vn.cross(ref).normalized()
    w = vn.cross(u).normalized()
    return u, w


def branch_chain(b, pts, r0, r1, mat, n=6, cap_start=False, cap_end=True, wave=0.0):
    """沿多段折点连续放样平滑弯枝，平行传输标架无扭绞、无节间缝隙。"""
    pts_v = [Vector(p) for p in pts]
    m = len(pts_v)
    if m < 2:
        return
    lens = [0.0]
    for a, c in zip(pts_v, pts_v[1:]):
        lens.append(lens[-1] + (c - a).length)
    total = max(lens[-1], 1e-5)

    rings = []
    prev_u = None
    for i, p in enumerate(pts_v):
        t = lens[i] / total
        r = r0 + (r1 - r0) * t
        if i == 0:
            tan = (pts_v[1] - pts_v[0]).normalized()
        elif i == m - 1:
            tan = (pts_v[-1] - pts_v[-2]).normalized()
        else:
            tan = (pts_v[i + 1] - pts_v[i - 1]).normalized()
        if prev_u is None:
            u, w = _frame(tan)
        else:
            u = prev_u - tan * prev_u.dot(tan)
            if u.length < 1e-4:
                u, w = _frame(tan)
            else:
                u.normalize()
                w = tan.cross(u).normalized()
        prev_u = u
        ring = []
        for j in range(n):
            ang = 2.0 * pi * j / n
            dz = wave * sin(3.0 * ang + 0.7) if (wave and i == m - 1) else 0.0
            q = p + (u * cos(ang) + w * sin(ang)) * r + tan * dz
            ring.append((q.x, q.y, q.z))
        rings.append(ring)

    start_idx = len(b.v)
    for ring in rings:
        b.v.extend(ring)
    for i in range(m - 1):
        base = start_idx + i * n
        for j in range(n):
            k = (j + 1) % n
            b.face((base + j, base + k, base + n + k, base + n + j), mat, True)
    if cap_start:
        b.face(tuple(range(start_idx + n - 1, start_idx - 1, -1)), mat, False)
    if cap_end:
        last = start_idx + (m - 1) * n
        b.face(tuple(range(last, last + n)), mat, False)


def _dir_basis(yaw, pitch, roll=0.0):
    cy, sy = cos(yaw), sin(yaw)
    cp, sp = cos(pitch), sin(pitch)
    fwd = (cy * cp, sy * cp, sp)
    s0 = (-sy, cy, 0.0)
    u0 = (-cy * sp, -sy * sp, cp)
    if roll == 0.0:
        return fwd, s0, u0
    cr, sr = cos(roll), sin(roll)
    side = (s0[0] * cr + u0[0] * sr, s0[1] * cr + u0[1] * sr, s0[2] * cr + u0[2] * sr)
    up = (-s0[0] * sr + u0[0] * cr, -s0[1] * sr + u0[1] * cr, -s0[2] * sr + u0[2] * cr)
    return fwd, side, up


def _kite_blade(b, root, fwd, side, up, length, width, arch, mat):
    """内膛深荫曲面托叶（光滑着色 + 自然拱度），专供树冠腹心保阴与 Three.js >88m 远景 LOD。"""
    hw = width * 0.50
    mid_f = length * 0.48
    cup = width * 0.12
    left = (
        root[0] + fwd[0] * mid_f - side[0] * hw + up[0] * (arch - cup),
        root[1] + fwd[1] * mid_f - side[1] * hw + up[1] * (arch - cup),
        root[2] + fwd[2] * mid_f - side[2] * hw + up[2] * (arch - cup),
    )
    right = (
        root[0] + fwd[0] * mid_f + side[0] * hw + up[0] * (arch - cup),
        root[1] + fwd[1] * mid_f + side[1] * hw + up[1] * (arch - cup),
        root[2] + fwd[2] * mid_f + side[2] * hw + up[2] * (arch - cup),
    )
    tip = (
        root[0] + fwd[0] * length + up[0] * (arch * 0.18 - length * 0.10),
        root[1] + fwd[1] * length + up[1] * (arch * 0.18 - length * 0.10),
        root[2] + fwd[2] * length + up[2] * (arch * 0.18 - length * 0.10),
    )
    k = len(b.v)
    b.v.extend((root, left, tip, right))
    b.face((k, k + 1, k + 2), mat, True)
    b.face((k, k + 2, k + 3), mat, True)


def _soft_ovate(b, root, fwd, side, up, length, width, arch, mat):
    """6 顶点有机弧弯圆润卵叶（光滑法线 + 自然微杯拱 + 柔垂叶端），彻底告别尖锐菱形纸片。"""
    f1 = length * 0.36
    f2 = length * 0.74
    w1 = width * 0.49
    w2 = width * 0.38
    a1 = arch * 0.85
    a2 = arch * 0.52 - length * 0.05
    cup1 = width * 0.09
    cup2 = width * 0.05
    p1L = (
        root[0] + fwd[0] * f1 - side[0] * w1 + up[0] * (a1 + cup1),
        root[1] + fwd[1] * f1 - side[1] * w1 + up[1] * (a1 + cup1),
        root[2] + fwd[2] * f1 - side[2] * w1 + up[2] * (a1 + cup1),
    )
    p1R = (
        root[0] + fwd[0] * f1 + side[0] * w1 + up[0] * (a1 + cup1),
        root[1] + fwd[1] * f1 + side[1] * w1 + up[1] * (a1 + cup1),
        root[2] + fwd[2] * f1 + side[2] * w1 + up[2] * (a1 + cup1),
    )
    p2L = (
        root[0] + fwd[0] * f2 - side[0] * w2 + up[0] * (a2 + cup2),
        root[1] + fwd[1] * f2 - side[1] * w2 + up[1] * (a2 + cup2),
        root[2] + fwd[2] * f2 - side[2] * w2 + up[2] * (a2 + cup2),
    )
    p2R = (
        root[0] + fwd[0] * f2 + side[0] * w2 + up[0] * (a2 + cup2),
        root[1] + fwd[1] * f2 + side[1] * w2 + up[1] * (a2 + cup2),
        root[2] + fwd[2] * f2 + side[2] * w2 + up[2] * (a2 + cup2),
    )
    tip = (
        root[0] + fwd[0] * length + up[0] * (arch * 0.10 - length * 0.13),
        root[1] + fwd[1] * length + up[1] * (arch * 0.10 - length * 0.13),
        root[2] + fwd[2] * length + up[2] * (arch * 0.10 - length * 0.13),
    )
    k = len(b.v)
    b.v.extend((root, p1L, p1R, p2L, p2R, tip))
    b.face((k, k + 1, k + 2), mat, True)
    b.face((k + 1, k + 3, k + 4, k + 2), mat, True)
    b.face((k + 3, k + 5, k + 4), mat, True)


def _ovate_rosette(b, rng, p, yaw, pitch, scale, mat_dark, mat_mid, mat_tip, leaves=3):
    """叶柄共点的柔和舒展多叶小枝簇（圆润曲面卵叶，柔软饱满无尖刺）。"""
    specs = ((-1.08, -0.08, 0.90), (0.0, 0.15, 1.06), (1.08, -0.05, 0.92), (2.78, -0.14, 0.82))[:leaves]
    for s_idx, (dyaw, dpitch, l_mul) in enumerate(specs):
        roll = rng.uniform(-0.48, 0.48)
        fwd, side, up = _dir_basis(yaw + dyaw + rng.uniform(-0.22, 0.22),
                                   pitch + dpitch + rng.uniform(-0.18, 0.18), roll)
        length = scale * l_mul * rng.uniform(0.88, 1.14)
        width = length * rng.uniform(0.76, 0.94)
        if s_idx == 1 and pitch > 0.08:
            mat = mat_tip
        elif s_idx == 0 or s_idx == 3:
            mat = mat_dark
        else:
            mat = mat_mid
        _soft_ovate(b, p, fwd, side, up, length, width, length * 0.14, mat)


def cluster(b, rng, p, r, h, shade, sun, near):
    """分叉枝梢与花篱的柔和写实叶簇（零实心多面体核，兼容全部外部调用签名）。"""
    x, y, z = p
    a0 = rng.uniform(0.0, 2.0 * pi)

    n_core = 4 if near else 3
    for i in range(n_core):
        ang = a0 + i * 2.39996 + rng.uniform(-0.24, 0.24)
        elev = -0.22 + 0.56 * (i / max(1, n_core - 1))
        fwd, side, up = _dir_basis(ang, rng.uniform(-0.14, 0.36) + elev * 0.22, rng.uniform(-0.40, 0.40))
        root = (x - fwd[0] * r * 0.22, y - fwd[1] * r * 0.22, z + h * elev * 0.36)
        _soft_ovate(b, root, fwd, side, up, r * rng.uniform(0.74, 0.94), r * rng.uniform(0.64, 0.82),
                    h * 0.14, shade if elev < 0.20 else sun)

    n_ros = 10 if near else 7
    for i in range(n_ros):
        ang = a0 + 0.8 + i * 2.39996 + rng.uniform(-0.24, 0.24)
        u, v = cos(ang), sin(ang)
        dz = rng.uniform(-0.42, 0.84)
        rr = r * sqrt(max(0.14, 1.0 - 0.66 * dz * dz)) * rng.uniform(0.20, 0.84)
        root = (x + rr * u, y + rr * v, z + h * dz * 0.72)
        pitch = rng.uniform(-0.20, 0.50) + dz * 0.26
        sc = r * rng.uniform(0.40, 0.54)
        _ovate_rosette(b, rng, root, ang, pitch, sc, shade, sun if dz > -0.05 else shade, sun, leaves=3)


def _foliage_pad(b, rng, center, rx, ry, h, dark, mid, bright, near=True, density=1.0):
    """写实岭南乔木丰盈云团叶簇：
    1. 深藏腹心的柔和内阴叶托（2*area ≈ 0.18 > 0.145 保 Three.js 远景 LOD 不秃）；
    2. 外层紧密交错的 6 顶点圆润曲面卵叶簇，打造柔和舒展、透气有层次的树冠云团。
    """
    cx, cy, cz = center
    a0 = rng.uniform(0.0, 2.0 * pi)

    # 1. 深藏内膛暗影托叶（居中紧缩于 0.34*rx 内，绝不探出外缘，同时保 Three.js >88m 远景饱满）
    n_core = max(3, int(round((4 if near else 4) * density)))
    for i in range(n_core):
        ang = a0 + i * 2.39996 + rng.uniform(-0.24, 0.24)
        layer = (i / max(1, n_core - 1)) - 0.48
        fwd, side, up = _dir_basis(ang, rng.uniform(-0.14, 0.24) + layer * 0.18, rng.uniform(-0.34, 0.34))
        length = max(0.58, min(0.68, rx * 0.56))
        width = max(0.54, min(0.64, ry * 0.54))
        root = (
            cx - fwd[0] * length * 0.50 + rng.uniform(-0.04, 0.04) * rx,
            cy - fwd[1] * length * 0.50 + rng.uniform(-0.04, 0.04) * ry,
            cz + h * layer * 0.28 - h * 0.06,
        )
        _kite_blade(b, root, fwd, side, up, length, width, h * 0.09, dark if layer < 0.24 else mid)

    # 2. 中外层高密精致柔润曲面卵叶簇（14~20cm 细腻叶廓，近看柔和通透无大纸片）
    n_ros = max(8, int(round((18 if near else 12) * density)))
    for i in range(n_ros):
        ang = a0 + 0.9 + i * 2.39996 + rng.uniform(-0.26, 0.26)
        u, v = cos(ang), sin(ang)
        dz = rng.uniform(-0.48, 0.90)
        shell_r = rng.uniform(0.18, 0.92) * sqrt(max(0.16, 1.0 - 0.54 * dz * dz))
        pt_root = (
            cx + rx * shell_r * u,
            cy + ry * shell_r * v,
            cz + h * dz * 0.74,
        )
        pitch = rng.uniform(-0.24, 0.52) + dz * 0.26
        scale = rng.uniform(0.145, 0.205) * (0.94 + 0.06 * rx)
        if dz < -0.14:
            c_d, c_m, c_t = dark, dark, mid
        elif dz > 0.24:
            c_d, c_m, c_t = mid, bright if i % 2 == 0 else mid, bright
        else:
            c_d, c_m, c_t = dark, mid, bright if i % 3 == 0 else mid
        _ovate_rosette(b, rng, pt_root, ang + rng.uniform(-0.40, 0.40), pitch, scale,
                       c_d, c_m, c_t, leaves=3)


def _bauhinia_raceme(b, rng, center, rad, h, near=True, density=1.0):
    """柔雅宫粉紫荆繁茂花云：
    温润翠绿托叶与淡藕粉/柔樱粉/珍珠粉白圆瓣花团温柔交织，杜绝碎屑刺眼感。
    """
    cx, cy, cz = center
    petal_deep = _mat('Canopy.Petal', 'Canopy.Blush')
    a0 = rng.uniform(0.0, 2.0 * pi)

    # 1. 腹心柔和花托（保远景柔和粉白云感）
    n_core = max(3, int(round((4 if near else 3) * density)))
    for i in range(n_core):
        ang = a0 + i * 2.39996 + rng.uniform(-0.22, 0.22)
        dz = (i / max(1, n_core - 1)) - 0.36
        fwd, side, up = _dir_basis(ang, rng.uniform(-0.12, 0.32) + dz * 0.22, rng.uniform(-0.36, 0.36))
        length = max(0.60, rad * rng.uniform(0.58, 0.68))
        width = max(0.56, rad * rng.uniform(0.56, 0.66))
        root = (cx - fwd[0] * length * 0.50, cy - fwd[1] * length * 0.50, cz + h * dz * 0.34)
        _kite_blade(b, root, fwd, side, up, length, width, h * 0.10,
                    petal_deep if dz < 0.08 else 'Canopy.Blush')

    # 2. 中外层圆润柔瓣花团（柔雅粉白渐层 + 穿插少量嫩翠羊蹄叶）
    n_ros = max(7, int(round((14 if near else 10) * density)))
    for i in range(n_ros):
        ang = a0 + 0.7 + i * 2.39996 + rng.uniform(-0.25, 0.25)
        u, v = cos(ang), sin(ang)
        dz = rng.uniform(-0.44, 0.88)
        rr = rad * sqrt(max(0.16, 1.0 - 0.56 * dz * dz)) * rng.uniform(0.14, 0.90)
        root = (cx + rr * u, cy + rr * v, cz + h * dz * 0.76)
        pitch = rng.uniform(-0.20, 0.52) + dz * 0.24
        scale = rng.uniform(0.18, 0.26)
        if i % 5 == 0 and dz < 0.25:
            c_d, c_m, c_t = 'Canopy.Deep', 'Canopy.Green', 'Canopy.Tips'
        elif dz < -0.06:
            c_d, c_m, c_t = petal_deep, 'Canopy.Blush', 'Canopy.Blush'
        elif dz > 0.24:
            c_d, c_m, c_t = 'Canopy.Blush', 'Canopy.Snow', 'Canopy.Snow'
        else:
            c_d, c_m, c_t = petal_deep, 'Canopy.Blush', 'Canopy.Snow'
        _ovate_rosette(b, rng, root, ang + rng.uniform(-0.42, 0.42), pitch, scale,
                       c_d, c_m, c_t, leaves=3)

    # 3. 枝梢柔和圆润五瓣紫荆花朵点缀（弧弯光滑小瓣，零尖刺）
    n_blossom = max(3, int(round((5 if near else 3) * density)))
    for k in range(n_blossom):
        t = a0 + 2.39996 * k + rng.uniform(-0.2, 0.2)
        e = rng.uniform(-0.20, 0.86)
        rr = rad * sqrt(max(0.16, 1.0 - 0.62 * e * e)) * rng.uniform(0.56, 0.96)
        X, Y, Z = cx + rr * cos(t), cy + rr * sin(t), cz + h * e * 0.78
        m_pet = ('Canopy.Snow', 'Canopy.Blush', petal_deep)[k % 3]
        for l in range(5):
            a_pet = t + 1.256637 * l
            fwd, side, up = _dir_basis(a_pet, rng.uniform(0.10, 0.42), rng.uniform(-0.22, 0.22))
            _soft_ovate(b, (X, Y, Z), fwd, side, up, rng.uniform(0.075, 0.105),
                        rng.uniform(0.056, 0.080), 0.016, m_pet)


def white_trunk(b, y, high=2.53, near=True):
    """自然微弯有机树干，带稳固板根与自然涂白边界。
    在 z = 1.50~1.78m 严格收束在中心 ±0.04m、半径 <= 0.105m 内，零穿模穿过树池与护树撑套环。
    """
    n = 10 if near else 7
    bark_dark = _mat('Tree.BarkDark', 'Tree.Bark')
    lime_pts = [
        (0.0, 0.0, -0.24),
        (0.014, y * 0.15, 0.18),
        (0.024, y * 0.34, 0.66),
        (0.018, y * 0.46, 1.14),
    ]
    branch_chain(b, lime_pts, 0.185 if near else 0.158, 0.104, 'Tree.Lime', n,
                 cap_start=False, cap_end=False, wave=0.042 if near else 0.026)

    d = (-0.024, y, high)
    bark_pts = [
        (0.018, y * 0.45, 1.09),
        (0.006, y * 0.62, 1.62),
        (-0.012, y * 0.84, 1.62 + (high - 1.62) * 0.56),
        d,
    ]
    branch_chain(b, bark_pts, 0.104, 0.086, 'Tree.Bark', n, cap_start=False, cap_end=False)

    if near:
        for j in range(5):
            t = j * 1.2566 + 0.28
            ct, st = cos(t), sin(t)
            root_pts = [
                (0.255 * ct, 0.255 * st, -0.09),
                (0.165 * ct, 0.165 * st, 0.09),
                (0.072 * ct, 0.072 * st, 0.36),
            ]
            branch_chain(b, root_pts, 0.046, 0.024, 'Tree.Lime', 5, cap_start=False, cap_end=True)
    else:
        for j in range(3):
            t = j * 2.0944 + 0.4
            ct, st = cos(t), sin(t)
            branch_chain(b, [(0.215 * ct, 0.215 * st, -0.07), (0.072 * ct, 0.072 * st, 0.28)],
                         0.040, 0.020, 'Tree.Lime', 4, cap_start=False, cap_end=True)

    if near:
        for j in range(3):
            a = 1.9 * j + 0.5
            z0 = 1.40 + 0.34 * j
            branch_chain(
                b,
                [(0.078 * cos(a), y * 0.6 + 0.078 * sin(a), z0),
                 (0.082 * cos(a + 0.14), y * 0.66 + 0.082 * sin(a + 0.14), z0 + 0.22)],
                0.015, 0.010, bark_dark, 4, cap_start=False, cap_end=True,
            )
    return d


@lru_cache(None)
def canopy(seed, kind='shade'):
    """写实岭南舒展大乔木模板（V4 丰盈圆润曲面叶 + 优雅舒展伞冠）：
    - 'shade':  广场/庭院常绿大乔木（丰盈舒展岭南香樟/小叶榕气韵，冠幅 ~5.6m）
    - 'row':    沿街行道树（丰盈连贯林荫伞冠，告别稀疏牙签树）
    - 'flower': 宫粉紫荆（温润翠叶承托柔和粉白春云花序）
    """
    bloom = (kind == 'flower')
    near = (kind != 'row')
    rng = Random(seed * 733 + 1913 + (98 if bloom else 0))
    b = Mesh()
    bark = 'Tree.Bark'
    bark_dark = _mat('Tree.BarkDark', 'Tree.Bark')

    trunk_h = 2.38 if bloom else 2.52
    top = white_trunk(b, 0.056 + 0.036 * cos(seed * 1.3), high=trunk_h, near=near)

    seam_start = (top[0] + 0.004, top[1] - 0.004, top[2] - 0.08)
    lean_x = 0.17 * cos(seed * 2.1 + 0.4)
    lean_y = 0.16 * sin(seed * 1.9 + 0.7)
    mid_leader = (top[0] + lean_x * 0.52, top[1] + lean_y * 0.52, trunk_h + 0.96)
    apex = (top[0] + lean_x, top[1] + lean_y, 4.35 if bloom else 4.62 + 0.16 * (seed % 3 - 1))
    branch_chain(b, [seam_start, top, mid_leader, apex], 0.086, 0.032, bark, 7 if near else 5)

    deep = 'Canopy.Deep'
    mid_c = 'Canopy.Green' if seed % 3 != 1 else 'Canopy.Sage'
    alt_c = 'Canopy.Sage' if seed % 3 == 0 else 'Canopy.Green'
    tips = 'Canopy.Tips'

    n_limbs = 8 if near else 7
    if bloom:
        n_limbs = 7

    for i in range(n_limbs):
        f = i / max(1, n_limbs - 1)
        ang = seed * 1.7 + i * 2.39996 + rng.uniform(-0.18, 0.18)
        u, v = cos(ang), sin(ang)
        fork_t = 0.08 + 0.86 * f
        base = (
            top[0] + (apex[0] - top[0]) * fork_t,
            top[1] + (apex[1] - top[1]) * fork_t,
            top[2] + (apex[2] - top[2]) * fork_t,
        )
        # 优雅舒展的岭南大树冠幅（较 V3 舒展 ~24%，呈现自然伞形荫蔽）
        reach = (2.18 - 0.72 * f * f) * rng.uniform(0.88, 1.08)
        if bloom:
            reach *= 0.94
        p1 = (base[0] + u * reach * 0.42, base[1] + v * reach * 0.42,
              base[2] + 0.46 + 0.24 * f + rng.uniform(-0.08, 0.10))
        p2 = (base[0] + u * reach * 0.78, base[1] + v * reach * 0.78,
              base[2] + 0.82 + 0.44 * f + rng.uniform(-0.10, 0.14))
        tip = (base[0] + u * reach, base[1] + v * reach,
               base[2] + 0.94 + 0.58 * f + rng.uniform(-0.14, 0.20))

        r_base = 0.062 * (1.0 - 0.34 * f)
        r_tip = 0.017 * (1.0 - 0.20 * f)
        branch_chain(b, [base, p1, p2, tip], r_base, r_tip, bark if i % 2 == 0 else bark_dark,
                     6 if near else 4)

        # 中枝承托云团：让树冠由内而外连贯饱满、掩映枝干不光秃
        inner_p = mix(p1, p2, 0.44)
        inner_p = (inner_p[0], inner_p[1], inner_p[2] + 0.16)
        if bloom:
            _foliage_pad(b, rng, inner_p, 0.92, 0.90, 0.64, deep, mid_c, alt_c, near=False, density=0.92)
            if i % 2 == 0:
                _bauhinia_raceme(b, rng, (inner_p[0], inner_p[1], inner_p[2] + 0.16), 0.84, 0.58, near=False, density=0.78)
        else:
            _foliage_pad(b, rng, inner_p, 0.96, 0.94, 0.66, deep, mid_c, alt_c, near=near, density=0.86 if i % 2 == 0 else 0.72)

        n_sub = 3 if (near and f < 0.74) else 2
        for j in range(n_sub):
            side_sign = -1 if (i + j) % 2 else 1
            sub_ang = ang + side_sign * (0.56 + 0.38 * j) + rng.uniform(-0.16, 0.16)
            su, sv = cos(sub_ang), sin(sub_ang)
            s_origin = mix(p1, p2, 0.32 + 0.46 * (j / max(1, n_sub - 1)))
            s_len = rng.uniform(0.58, 0.94) * (1.04 - 0.22 * f)
            s_mid = (s_origin[0] + su * s_len * 0.52, s_origin[1] + sv * s_len * 0.52,
                     s_origin[2] + rng.uniform(0.14, 0.30))
            s_end = (s_origin[0] + su * s_len, s_origin[1] + sv * s_len,
                     s_origin[2] + rng.uniform(0.18, 0.44))
            branch_chain(b, [s_origin, s_mid, s_end], r_base * 0.48, 0.008, bark_dark, 4)

            pad_r = (0.98 if near else 1.02) * rng.uniform(0.90, 1.10) * (1.04 - 0.12 * f)
            pad_h = pad_r * rng.uniform(0.62, 0.80)
            is_flower = bloom and ((i + j) % 3 != 0 or f > 0.30)
            if is_flower:
                _foliage_pad(b, rng, (s_end[0], s_end[1], s_end[2] - 0.16),
                             pad_r * 0.92, pad_r * 0.90, pad_h * 0.78,
                             deep, mid_c, alt_c, near=False, density=0.82)
                _bauhinia_raceme(b, rng, (s_end[0], s_end[1], s_end[2] + 0.10),
                                 pad_r * 1.02, pad_h * 0.98, near=near, density=1.02)
            else:
                c_dark = deep if (f < 0.62 or j == 1) else alt_c
                c_mid = mid_c if (i + j) % 2 == 0 else alt_c
                c_top = tips if (f > 0.24 or j == 0) else mid_c
                _foliage_pad(b, rng, s_end, pad_r, pad_r * rng.uniform(0.92, 1.08), pad_h,
                             c_dark, c_mid, c_top, near=near, density=1.10 if near else 1.18)

        main_r = (1.08 if near else 1.12) * rng.uniform(0.92, 1.08) * (1.04 - 0.12 * f)
        main_h = main_r * rng.uniform(0.60, 0.78)
        if bloom:
            _foliage_pad(b, rng, (tip[0], tip[1], tip[2] - 0.16),
                         main_r * 0.94, main_r * 0.92, main_h * 0.80,
                         deep, mid_c, alt_c, near=False, density=0.86)
            _bauhinia_raceme(b, rng, (tip[0], tip[1], tip[2] + 0.12),
                             main_r * 1.04, main_h * 0.98, near=near, density=1.08)
        else:
            _foliage_pad(b, rng, tip, main_r, main_r * rng.uniform(0.92, 1.08), main_h,
                         deep if f < 0.54 else alt_c, mid_c, tips,
                         near=near, density=1.22 if near else 1.28)

    # 内冠中腰承托云
    mid_core = (mid_leader[0], mid_leader[1], mid_leader[2] + 0.58)
    if bloom:
        _foliage_pad(b, rng, (mid_core[0], mid_core[1], mid_core[2] - 0.14),
                     1.12, 1.10, 0.72, deep, mid_c, alt_c, near=False, density=0.92)
        _bauhinia_raceme(b, rng, (mid_core[0], mid_core[1], mid_core[2] + 0.18),
                         1.14, 0.82, near=near, density=1.02)
    else:
        _foliage_pad(b, rng, mid_core, 1.26, 1.22, 0.82, deep, mid_c, alt_c,
                     near=near, density=1.20 if near else 1.26)

    # 顶冠饱满柔云顶
    crown_top = (apex[0] + rng.uniform(-0.12, 0.12), apex[1] + rng.uniform(-0.12, 0.12),
                 apex[2] + (0.90 if not bloom else 0.82))
    branch_chain(b, [apex, crown_top], 0.032, 0.009, bark_dark, 4)
    if bloom:
        _foliage_pad(b, rng, (crown_top[0], crown_top[1], crown_top[2] - 0.16),
                     1.02, 1.00, 0.68, deep, mid_c, alt_c, near=False, density=0.88)
        _bauhinia_raceme(b, rng, (crown_top[0], crown_top[1], crown_top[2] + 0.16),
                         1.22, 0.90, near=near, density=1.14)
    else:
        _foliage_pad(b, rng, crown_top, 1.32, 1.26, 0.88, mid_c, alt_c, tips,
                     near=near, density=1.28 if near else 1.34)
        side_crown = (crown_top[0] + 0.74 * cos(seed * 2.5), crown_top[1] + 0.74 * sin(seed * 2.5),
                      crown_top[2] - 0.24)
        _foliage_pad(b, rng, side_crown, 1.04, 1.00, 0.72, deep, mid_c, tips,
                     near=near, density=1.08 if near else 1.15)

    return b.data({'shade': '行道树 · 分枝 ', 'flower': '紫荆 · 粉白花序 ', 'row': '行道树 · 林带 '}[kind] + str(seed))


def _willow_whip(b, rng, origin, phi, reach, length, segs, leaf_mats, wind_x=0.22, leaves_per_seg=2):
    """单根垂柳纤细垂枝：柔美柳茎 + 弧弯光滑披针形柳叶。"""
    dx, dy = cos(phi), sin(phi)
    sway_phase = rng.uniform(0.0, 2.0 * pi)
    sway_amp = rng.uniform(0.05, 0.13)
    n_seg = max(4, min(segs, max(4, int(length / 0.52))))

    def pos_at(t):
        arm = reach * (1.0 - (1.0 - t) ** 3.8)
        x = origin[0] + dx * arm + wind_x * (t ** 1.65) + sway_amp * sin(5.0 * t + sway_phase)
        y = origin[1] + dy * arm + sway_amp * 0.85 * cos(4.4 * t + sway_phase)
        z = origin[2] + 0.46 * sin(t * pi * 0.85) - length * (t ** 1.26)
        return (x, y, z)

    prev = pos_at(0.0)
    base_mat, mid_mat, tip_mat = leaf_mats

    for k in range(1, n_seg + 1):
        t = k / n_seg
        q = pos_at(t)
        w0 = 0.013 * (1.15 - 0.45 * t)
        w1 = 0.013 * (1.15 - 0.45 * min(1.0, t + 1.0 / n_seg))
        ang_twist = phi + 0.85 * k
        tx, ty = -sin(ang_twist), cos(ang_twist)
        seg_mat = base_mat if t < 0.34 else (mid_mat if t < 0.72 else tip_mat)

        pL0 = (prev[0] - tx * w0, prev[1] - ty * w0, prev[2])
        pR0 = (prev[0] + tx * w0, prev[1] + ty * w0, prev[2])
        pL1 = (q[0] - tx * w1, q[1] - ty * w1, q[2])
        pR1 = (q[0] + tx * w1, q[1] + ty * w1, q[2])
        v0 = len(b.v)
        b.v.extend((pL0, pR0, pR1, pL1))
        b.face((v0, v0 + 2, v0 + 1), seg_mat, True)
        b.face((v0, v0 + 3, v0 + 2), seg_mat, True)

        n_leaves = max(3, leaves_per_seg + 2)
        for s_idx in range(n_leaves):
            frac = (s_idx + 0.20) / n_leaves
            root = mix(prev, q, frac)
            # 沿垂枝左右交替生出细长柔垂的 6 顶点披针形真柳叶（彻底告别绿菱形风筝片！）
            side_flip = 1.0 if (k + s_idx) % 2 == 0 else -1.0
            leaf_yaw = phi + side_flip * rng.uniform(0.65, 1.35) + rng.uniform(-0.25, 0.25)
            lx, ly = cos(leaf_yaw), sin(leaf_yaw)
            px, py = -ly, lx
            l_len = rng.uniform(0.15, 0.23) * (1.04 - 0.16 * t)
            l_wid = l_len * rng.uniform(0.095, 0.135)
            out_r = l_len * rng.uniform(0.32, 0.52)
            drop = l_len * rng.uniform(0.78, 0.96)
            # 弧弯细长柳叶：叶柄 -> 1/3 柔和微拱 -> 2/3 柔垂收细 -> 纤细叶尖
            p1L = (root[0] + lx * out_r * 0.34 - px * l_wid,
                   root[1] + ly * out_r * 0.34 - py * l_wid,
                   root[2] - drop * 0.24)
            p1R = (root[0] + lx * out_r * 0.34 + px * l_wid,
                   root[1] + ly * out_r * 0.34 + py * l_wid,
                   root[2] - drop * 0.26)
            p2L = (root[0] + lx * out_r * 0.72 - px * (l_wid * 0.58),
                   root[1] + ly * out_r * 0.72 - py * (l_wid * 0.58),
                   root[2] - drop * 0.66)
            p2R = (root[0] + lx * out_r * 0.72 + px * (l_wid * 0.58),
                   root[1] + ly * out_r * 0.72 + py * (l_wid * 0.58),
                   root[2] - drop * 0.68)
            tip_pt = (root[0] + lx * out_r * 0.92, root[1] + ly * out_r * 0.92, root[2] - drop)
            l_mat = tip_mat if (t > 0.54 or (s_idx % 2 == 1 and k % 2 == 0)) else (mid_mat if s_idx != 0 else base_mat)
            idx = len(b.v)
            b.v.extend((root, p1L, p1R, p2L, p2R, tip_pt))
            b.face((idx, idx + 1, idx + 2), l_mat, True)
            b.face((idx + 1, idx + 3, idx + 4, idx + 2), l_mat, True)
            b.face((idx + 3, idx + 5, idx + 4), l_mat, True)
        prev = q


def _willow_crown_plume(b, rng, center, rx, h, w_dark, w_mid, w_tip, count=18):
    """垂柳顶部丰盈蓬松羽状软冠（光滑圆润拱垂柳叶群 + 居中暗影叶托）。"""
    cx, cy, cz = center
    a0 = rng.uniform(0.0, 2.0 * pi)
    for i in range(4):
        ang = a0 + i * 1.57 + rng.uniform(-0.2, 0.2)
        fwd, side, up = _dir_basis(ang, rng.uniform(-0.18, 0.24), rng.uniform(-0.32, 0.32))
        length = max(0.62, rx * 0.72)
        width = max(0.56, rx * 0.58)
        root = (cx - fwd[0] * length * 0.48, cy - fwd[1] * length * 0.48, cz + (i - 1.5) * 0.12)
        _kite_blade(b, root, fwd, side, up, length, width, 0.10, w_dark if i < 2 else w_mid)

    for i in range(count):
        ang = a0 + i * 2.39996 + rng.uniform(-0.24, 0.24)
        u, v = cos(ang), sin(ang)
        dz = rng.uniform(-0.38, 0.88)
        rr = rx * rng.uniform(0.12, 0.90) * sqrt(max(0.16, 1.0 - 0.54 * dz * dz))
        root = (cx + rr * u, cy + rr * v, cz + h * dz * 0.76)
        for s_side in (-0.54, 0.0, 0.54):
            pitch = rng.uniform(-0.56, 0.24) + dz * 0.22
            fwd, side, up = _dir_basis(ang + s_side + rng.uniform(-0.22, 0.22), pitch, rng.uniform(-0.50, 0.50))
            l_len = rng.uniform(0.24, 0.36)
            l_wid = l_len * rng.uniform(0.30, 0.40)
            mat = w_tip if (dz > 0.24 or (i % 3 == 0 and s_side >= 0)) else (w_mid if dz > -0.12 else w_dark)
            _soft_ovate(b, root, fwd, side, up, l_len, l_wid, l_len * 0.16, mat)


@lru_cache(None)
def bank_willow(seed):
    """水岸垂柳（用于 streets.py 沿渠与湖岸种植）：沧桑微倾老干 + 丰盈上冠 + 飘逸垂柳帘。"""
    rng = Random(416 + seed * 137)
    b = Mesh()
    bark = 'Tree.Bark'
    bark_dark = _mat('Tree.BarkDark', 'Tree.Bark')
    w_dark = _mat('Leaf.WillowDark', 'Canopy.Deep')
    w_mid = _mat('Leaf.WillowMid', 'Canopy.Green')
    w_tip = _mat('Leaf.WillowTip', 'Canopy.Tips')

    top = white_trunk(b, 0.15 + 0.05 * cos(seed), high=2.22, near=False)
    top_crown = (top[0] + 0.18 * cos(seed), top[1] + 0.16 * sin(seed), 3.74)
    branch_chain(b, [(top[0], top[1], top[2] - 0.06), top, top_crown], 0.086, 0.038, bark, 5)
    _willow_crown_plume(b, rng, (top_crown[0], top_crown[1], top_crown[2] + 0.76), 1.30, 0.86, w_dark, w_mid, w_tip, 20)

    n_limbs = 9
    for i in range(n_limbs):
        a = seed * 1.1 + i * 2.39996 + rng.uniform(-0.18, 0.18)
        u, v = cos(a), sin(a)
        f = i / (n_limbs - 1)
        r = (2.48 - 0.66 * f * f) * rng.uniform(0.86, 1.12)
        base = mix(top, top_crown, 0.15 + 0.75 * f)
        mid = (base[0] + u * r * 0.48, base[1] + v * r * 0.48, base[2] + 0.98 + 0.45 * f + rng.uniform(-0.14, 0.18))
        tip = (base[0] + u * r, base[1] + v * r, base[2] + 1.66 + 0.62 * f + rng.uniform(-0.20, 0.34))
        branch_chain(b, [base, mid, tip], 0.080 * (1.0 - 0.24 * f), 0.017, bark if i % 2 == 0 else bark_dark, 5)

        if i % 2 == 0:
            _willow_crown_plume(b, rng, (mid[0], mid[1], mid[2] + 0.28), 0.88, 0.62, w_dark, w_mid, w_tip, 9)
        _willow_crown_plume(b, rng, (tip[0], tip[1], tip[2] + 0.12), 1.06, 0.70, w_dark, w_mid, w_tip, 14)

        whips_here = 10 if i < 6 else 7
        for j in range(whips_here):
            frac = 0.42 + 0.58 * (j / max(1, whips_here - 1))
            origin = mix(mid, tip, frac)
            phi = a + rng.uniform(-1.35, 1.35)
            reach = rng.uniform(0.42, 1.30)
            max_drop = max(1.85, origin[2] - 0.35)
            length = rng.uniform(max_drop * 0.64, max_drop) if j % 2 == 0 else rng.uniform(1.60, max_drop * 0.80)
            mats = (w_dark, w_mid, w_tip) if j % 3 != 0 else ('Canopy.Deep', w_dark, w_mid)
            _willow_whip(b, rng, origin, phi, reach, length, segs=6, leaf_mats=mats,
                         wind_x=0.26, leaves_per_seg=2 if j % 2 == 0 else 1)

    return b.data('环湖垂柳 · 斜梢 ' + str(seed))


def frond(b, root, a, reach, rise, drop, width, n, mat):
    # 中脉为抛物线，两侧小叶顺着叶尖倾斜，外缘略下垂。
    x,y,z=root
    u,v=cos(a),sin(a)
    def stem(t):
        return x+reach*u*t,y+reach*v*t,z+rise*t-drop*t*t
    branch_chain(b,[stem(i/6) for i in range(7)],reach*.009,reach*.002,'Leaf.Olive',4)
    for j in range(n):
        t=.14+.84*j/n
        w=width*sin(t*pi)**.56
        for side in (-1,1):
            axis=_dir_basis(a+side*(1.24-.46*t),-.12-.48*t,side*.36)
            _kite_blade(b,stem(t),*axis,w,1.5*reach/n,.15*w,mat)


@lru_cache(None)
def palm(cycad=False):
    # 精选06/28 篮球场高冠棕榈，D004、B299/323 毛石花池短干苏铁。
    b=Mesh()
    h,r=(1.38,.21) if cycad else (5.65,.186)
    b.cyl(0,0,h/2-.08,r*1.16,h+.16,'Tree.BarkDark' if cycad else 'Tree.Bark',12,r*.84)
    for i in range(1,19):
        b.cyl(0,0,i*h/19,r*(1.24-.016*i),.054,'Tree.BarkDark',10,r*.9)
    b.cyl(0,0,h-.15,r*1.38,.56,'Tree.BarkDark' if cycad else 'Canopy.Green',10,r)
    for i in range(27):
        t=i/26
        reach=(1.55 if cycad else 3.24)*(1-.72*t**3+.065*sin(i*3))
        rise=(1.32+1.05*t) if cycad else (2.1+2.15*t)
        drop=(1.6-1.0*t) if cycad else (4.19-2.78*t)
        frond(b,(0,0,h-.21+.35*t),i*2.4,reach,rise,drop,.24 if cycad else .58,
              23 if cycad else 20,('Canopy.Deep','Canopy.Green','Canopy.Sage')[i%3])
    return b.data('苏铁' if cycad else '临湖棕榈')


@lru_cache(None)
def court_tree(seed, yellow):
    # D014、049–059 黄花风铃木疏花细枝，东侧 D015、054 为绿羽叶乔木。
    b=Mesh()
    rng=Random(114+seed)
    bark='Tree.Bark'
    b.cyl(0,0,.58,.105,1.36,'Tree.Lime' if yellow and seed==1 else bark,8,.083)
    top=(.09,0,2.44)
    branch_chain(b,[(0,0,1.21),top,(0,.14,4.12)],.084,.035,bark)
    for i in range(10):
        a=2.4*i+seed
        base=mix(top,(0,.14,4.12),i/10)
        reach=rng.uniform(1.15,1.81)*(1-.06*i)*(1 if yellow else 1.36)
        tip=(cos(a)*reach,sin(a)*reach,base[2]+rng.uniform(1.13,1.94))
        fork=mix(base,tip,.58)
        branch_chain(b,[base,fork,tip],.044,.013,bark,5)
        for j in range(4):
            yaw=a+1.37*j
            end=tip if not j else mix(fork,tip,j/4)
            if j:
                p=(end[0]+.54*cos(yaw),end[1]+.54*sin(yaw),end[2]+rng.uniform(.23,.81))
                b.tube(end,p,.018,bark,5,.007)
                end=p
            if yellow:
                cluster(b,rng,end,.36,.29,'Canopy.Green','Canopy.Tips',False)
                if (i+j+seed)%4:
                    cluster(b,rng,(*end[:2],end[2]+.12),.218,.19,'Canopy.Trumpet','Canopy.Lemon',False)
            else:
                for k in range(5):
                    frond(b,end,yaw+k*1.257,.86,.35+.12*k,.83,.21,10,
                          'Canopy.Tips' if k==4 else 'Canopy.Green')
    return b.data(('黄花风铃木' if yellow else '羽叶乔木')+str(seed))
