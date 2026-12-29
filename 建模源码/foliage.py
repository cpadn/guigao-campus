"""花坛、树池、荷花亭近景、庭院修剪桂树与水岸垂柳（V4 丰盈柔润精修版）。
全叶片切换为 6 顶点光滑曲面卵叶；树池增配自然微丘腐殖土与低矮柔和麦冬边草；
花灌木与花簇采用舒缓自然的园林色调，彻底消除尖刺感与塑料感。
"""
from math import cos, sin, pi, sqrt
from random import Random
from functools import lru_cache
from kit import Mesh, place, mix, rect
from botany import (
    canopy, palm, court_tree,
    branch_chain,
    _kite_blade,
    _soft_ovate,
    _ovate_rosette,
    _dir_basis,
    _willow_whip,
    _willow_crown_plume,
    _mat,
)
import navdata as nav


def tuft(b, rng, p, rad, height, colors, detail=22, n=8):
    """写实透光柔和卵叶丛（零实心多面体核、零浮空碎片，兼容全部外部调用）。"""
    x, y, z = p
    c0 = colors[0]
    c1 = colors[min(1, len(colors) - 1)]
    c2 = colors[min(2, len(colors) - 1)]
    phase = rng.uniform(0.0, 2.0 * pi)

    n_core = max(3, min(4, int(round(detail * 0.16)) + 2))
    n_ros = max(3, min(10, int(round(detail * 0.38))))

    for i in range(n_core):
        ang = phase + i * 2.39996 + rng.uniform(-0.24, 0.24)
        elev = -0.24 + 0.58 * (i / max(1, n_core - 1))
        fwd, side, up = _dir_basis(ang, rng.uniform(-0.14, 0.38) + elev * 0.22, rng.uniform(-0.42, 0.42))
        length = rad * rng.uniform(0.66, 0.86)
        width = rad * rng.uniform(0.58, 0.76)
        root = (x - fwd[0] * length * 0.40, y - fwd[1] * length * 0.40, z + height * elev * 0.40)
        _soft_ovate(b, root, fwd, side, up, length, width, height * 0.13, c0 if elev < 0.08 else c1)

    for j in range(n_ros):
        ang = phase + 0.9 + j * 2.39996 + rng.uniform(-0.24, 0.24)
        u, v = cos(ang), sin(ang)
        dz = rng.uniform(-0.44, 0.84)
        rr = rad * sqrt(max(0.14, 1.0 - 0.68 * dz * dz)) * rng.uniform(0.20, 0.84)
        root = (x + rr * u, y + rr * v, z + height * dz * 0.72)
        pitch = rng.uniform(-0.20, 0.50) + dz * 0.26
        sc = rad * rng.uniform(0.38, 0.52)
        _ovate_rosette(b, rng, root, ang + rng.uniform(-0.36, 0.36), pitch, sc,
                       c0, c1 if dz > -0.14 else c0, c2 if dz > 0.16 else c1, leaves=3)


def shade_tree(seed=1):
    return canopy(seed)


@lru_cache(None)
def topiary(seed=0):
    """汇德楼庭院独干修剪球形桂树（柔润圆卵曲面桂叶，远看端庄圆润、近看细腻透气）。"""
    b = Mesh()
    rng = Random(906 + seed * 97)
    bark = _mat('Tree.Bark', 'Wood.Shadow')
    bark_dark = _mat('Tree.BarkDark', 'Wood.Shadow')
    c_deep = _mat('Canopy.Deep', 'Leaf.Forest')
    c_mid = _mat('Canopy.Green', 'Leaf.Moss')
    c_sage = _mat('Canopy.Sage', 'Leaf.Olive')
    c_tip = _mat('Canopy.Tips', 'Leaf.Olive')

    trunk_pts = [
        (0.0, 0.0, -0.08),
        (0.015 * cos(seed), 0.012 * sin(seed), 0.54),
        (0.028 * cos(seed + 0.5), -0.014, 1.18),
        (0.016, 0.006, 1.66),
    ]
    branch_chain(b, trunk_pts, 0.108, 0.058, bark_dark, 8)

    for j in range(6):
        a = j * 1.0472 + 0.34 * seed
        u, v = cos(a), sin(a)
        branch_chain(
            b,
            [(0.016, 0.004, 1.16 + 0.07 * j),
             (0.32 * u, 0.32 * v, 1.66 + 0.05 * j),
             (0.64 * u, 0.64 * v, 2.18 + 0.08 * (j % 3 - 1))],
            0.044, 0.014, bark, 5,
        )
        if j < 5:
            ra = j * 1.2566 + 0.25 * seed
            ru, rv = cos(ra), sin(ra)
            branch_chain(
                b,
                [(0.06 * ru, 0.06 * rv, 0.22),
                 (0.19 * ru, 0.19 * rv, 0.04),
                 (0.32 * ru, 0.32 * rv, -0.05)],
                0.036, 0.016, bark_dark, 4,
            )

    cz = 2.26
    # 内膛暗影托叶（保远景饱满不透白）
    for i in range(56):
        dz = ((i + 0.5) / 28.0) - 1.0
        r_shell = 0.64 * sqrt(max(0.05, 1.0 - dz * dz))
        a = i * 2.39996 + seed * 1.1
        u, v = cos(a), sin(a)
        pitch = dz * 0.60 + rng.uniform(-0.26, 0.26)
        fwd, side, up = _dir_basis(a + rng.uniform(-0.40, 0.40), pitch, rng.uniform(-0.50, 0.50))
        length = 0.62
        root = (r_shell * u * 0.46 - fwd[0] * 0.28, r_shell * v * 0.46 - fwd[1] * 0.28, cz + 0.56 * dz)
        mat = c_deep if dz < 0.22 else (c_mid if i % 2 == 0 else c_sage)
        _kite_blade(b, root, fwd, side, up, length, 0.56, 0.06, mat)

    # 中层丰盈曲面卵叶簇
    n_mid = 66
    for j in range(n_mid):
        dz = (j + 0.5) / (n_mid * 0.5) - 1.0
        horiz = sqrt(max(0.03, 1.0 - dz * dz))
        a = j * 2.39996 + seed * 0.6 + 0.4
        u, v = cos(a), sin(a)
        wobble = rng.uniform(0.72, 0.88)
        root = (wobble * horiz * u, wobble * horiz * v, cz + wobble * 0.96 * dz)
        pitch = dz * 0.74 + rng.uniform(-0.32, 0.32)
        c_m = c_mid if j % 3 != 0 else c_sage
        c_t = c_mid if dz < 0.22 else c_tip
        _ovate_rosette(b, rng, root, a + rng.uniform(-0.44, 0.44), pitch, rng.uniform(0.19, 0.25),
                       c_deep, c_m, c_t, leaves=3)

    # 外层柔密圆润桂叶表皮
    n_outer = 122
    for j in range(n_outer):
        dz = (j + 0.5) / (n_outer * 0.5) - 1.0
        horiz = sqrt(max(0.02, 1.0 - dz * dz))
        a = j * 2.39996 + seed * 0.9
        u, v = cos(a), sin(a)
        wobble = rng.uniform(0.90, 1.03)
        root = (0.98 * wobble * horiz * u, 0.98 * wobble * horiz * v, cz + 0.94 * wobble * dz)
        pitch = dz * 0.80 + rng.uniform(-0.34, 0.34)
        if dz < -0.24:
            c_d, c_m, c_t = c_deep, c_deep, c_mid
        elif dz < 0.20:
            c_d, c_m, c_t = c_deep, c_mid if j % 3 != 0 else c_sage, c_sage if j % 2 == 0 else c_mid
        else:
            c_d, c_m, c_t = c_mid, c_tip if j % 3 == 0 else c_mid, c_tip
        _ovate_rosette(b, rng, root, a + rng.uniform(-0.50, 0.50), pitch, rng.uniform(0.15, 0.22),
                       c_d, c_m, c_t, leaves=3)

    return b.data('球形桂树 · 修剪冠 ' + str(seed))


@lru_cache(None)
def willow(seed=1):
    """荷花亭与龙湖主岸写实垂柳（柔弧拱枝 + 蓬松羽冠 + 飘逸柔垂柳帘）。"""
    rng = Random(550 + seed * 193)
    b = Mesh()
    bark = _mat('Tree.Bark', 'Wood.Shadow')
    bark_dark = _mat('Tree.BarkDark', 'Wood.Shadow')
    w_dark = _mat('Leaf.WillowDark', 'Leaf.Forest')
    w_mid = _mat('Leaf.WillowMid', 'Leaf.Moss')
    w_tip = _mat('Leaf.WillowTip', 'Leaf.Olive')

    s_dir = 1.0 if seed % 2 == 0 else -1.0
    spine = [
        (0.0, 0.0, -0.26),
        (0.05 * s_dir, 0.04, 0.92),
        (-0.07 * s_dir, 0.02, 1.94),
        (0.11 * s_dir, -0.08, 2.98),
        (0.26 * s_dir, 0.12, 4.12),
        (0.19 * s_dir, 0.08, 5.18),
    ]
    branch_chain(b, spine, 0.256, 0.080, bark_dark, 10)

    for j in range(6):
        a = j * pi / 3.0 + 0.25 * seed
        u, v = cos(a), sin(a)
        branch_chain(
            b,
            [(0.11 * u, 0.11 * v, 0.44),
             (0.29 * u, 0.29 * v, 0.08),
             (0.52 * u, 0.52 * v, -0.16)],
            0.095, 0.028, bark_dark, 5,
        )

    for i in range(6):
        a = i * 1.047 + 0.3
        ridge_pts = []
        for j, p in enumerate(spine[:4]):
            r = 0.242 - 0.036 * j
            t = a + 0.12 * sin(j * 1.6 + i)
            ridge_pts.append((p[0] + r * cos(t), p[1] + r * sin(t), p[2]))
        branch_chain(b, ridge_pts, 0.020, 0.011, bark if i % 2 else bark_dark, 4)

    _willow_crown_plume(b, rng, (spine[-1][0], spine[-1][1], spine[-1][2] + 0.60),
                        1.42, 0.92, w_dark, w_mid, w_tip, 24)

    n_limbs = 10
    for i in range(n_limbs):
        a = i * 2.39996 + seed * 1.15 + rng.uniform(-0.16, 0.16)
        u, v = cos(a), sin(a)
        f = i / (n_limbs - 1)
        r = rng.uniform(1.78, 2.92) if i < 7 else rng.uniform(0.84, 1.56)
        base = spine[2 + min(3, i // 3)]
        mid = (base[0] + u * r * 0.48, base[1] + v * r * 0.48, base[2] + 1.08 + rng.uniform(-0.14, 0.18))
        tip = (base[0] + u * r, base[1] + v * r, 4.74 + 0.16 * i + rng.uniform(-0.34, 0.40))
        branch_chain(b, [base, mid, tip], 0.096 * (1.0 - 0.24 * f), 0.018,
                     bark_dark if i % 2 == 0 else bark, 6)

        if i % 2 == 0:
            _willow_crown_plume(b, rng, (mid[0], mid[1], mid[2] + 0.34),
                                0.96, 0.66, w_dark, w_mid, w_tip, 10)

        if i < 7:
            side_a = a + (0.58 if i % 2 == 0 else -0.58)
            sub_end = (mid[0] + cos(side_a) * 1.14, mid[1] + sin(side_a) * 1.14, mid[2] + 0.56)
            branch_chain(b, [mid, sub_end], 0.044, 0.012, bark, 4)
            _willow_crown_plume(b, rng, (sub_end[0], sub_end[1], sub_end[2] + 0.12),
                                0.96, 0.62, w_dark, w_mid, w_tip, 11)
        else:
            sub_end = tip

        _willow_crown_plume(b, rng, (tip[0], tip[1], tip[2] + 0.14),
                            1.14, 0.74, w_dark, w_mid, w_tip, 16)

        n_whips = 12 if i < 7 else 8
        for k in range(n_whips):
            if k < 3 and i < 7:
                origin = mix(mid, sub_end, 0.38 + 0.28 * k)
            else:
                frac = 0.40 + 0.60 * ((k - (3 if i < 7 else 0)) / max(1, n_whips - (3 if i < 7 else 0)))
                origin = mix(mid, tip, min(1.0, frac))
            phi = a + rng.uniform(-1.42, 1.42)
            reach = rng.uniform(0.42, 1.24)
            max_drop = max(1.92, origin[2] - 0.34)
            length = rng.uniform(max_drop * 0.60, max_drop) if (k % 2 == 0) else rng.uniform(1.70, max_drop * 0.80)
            if k % 3 == 0:
                mats = ('Leaf.Forest', w_dark, w_mid)
            elif k % 3 == 1:
                mats = (w_dark, w_mid, w_tip)
            else:
                mats = (w_mid, w_tip, 'Leaf.Fresh' if k % 6 == 2 else w_tip)
            _willow_whip(b, rng, origin, phi, reach, length, segs=6, leaf_mats=mats,
                         wind_x=0.22, leaves_per_seg=2 if k % 2 == 0 else 1)

    return b.data('垂柳 · 长短枝 ' + str(seed))


@lru_cache(None)
def bush(color='Leaf.Olive', flowers=False):
    """写实柔润多色阶花灌木/红叶石楠/绿篱（圆润曲面叶 + 柔雅花簇，视觉舒适自然）。"""
    b = Mesh()
    rng = Random(81 + (17 if flowers else 0) + (len(color) * 13))
    bark_dark = _mat('Tree.BarkDark', 'Wood.Shadow')
    if color == 'Leaf.Wine':
        photinia = _mat('Leaf.Photinia', 'Red.Grille')
        shades = (_mat('Canopy.Deep', 'Leaf.Forest'), 'Leaf.Wine', photinia)
    elif color == 'Leaf.Moss':
        shades = (_mat('Canopy.Deep', 'Leaf.Forest'), 'Leaf.Moss', _mat('Canopy.Green', 'Leaf.Olive'))
    elif color == 'Leaf.Forest':
        shades = ('Leaf.Forest', _mat('Canopy.Deep', 'Leaf.Forest'), _mat('Canopy.Sage', 'Leaf.Moss'))
    else:
        shades = (_mat('Canopy.Deep', 'Leaf.Forest'), _mat('Canopy.Green', color), _mat('Canopy.Tips', color))

    for i in range(8):
        a = i * 2.39996 + 0.3
        u, v = cos(a), sin(a)
        r_tip = rng.uniform(0.30, 0.46)
        z_tip = rng.uniform(0.30, 0.48)
        branch_chain(
            b,
            [(0.04 * u, 0.04 * v, -0.02),
             (0.55 * r_tip * u, 0.55 * r_tip * v, z_tip * 0.56),
             (r_tip * u, r_tip * v, z_tip)],
            0.015, 0.005, bark_dark, 4,
        )

    for i in range(5):
        a = i * 1.2566 + 0.25
        cx, cy = 0.25 * cos(a), 0.25 * sin(a)
        tuft(b, rng, (cx, cy, 0.28 + 0.03 * (i % 2)), 0.40, 0.34, shades, detail=14, n=6)

    tuft(b, rng, (0.0, 0.0, 0.38), 0.38, 0.30, shades, detail=15, n=6)

    for i in range(74):
        t = 2.39996 * i + 0.4
        r = rng.uniform(0.06, 0.58)
        u, v = cos(t), sin(t)
        dome = max(0.0, 1.0 - (r / 0.64) ** 2)
        z0 = 0.14 + 0.46 * sqrt(dome) + rng.uniform(-0.04, 0.05)
        root = (r * u, r * v, z0)
        pitch = rng.uniform(0.06, 0.70) - 0.38 * (r / 0.60)
        c_d, c_m, c_t = shades[0], shades[1], shades[2]
        _ovate_rosette(b, rng, root, t + rng.uniform(-0.46, 0.46), pitch, rng.uniform(0.13, 0.19),
                       c_d if z0 < 0.34 else c_m, c_m, c_t if z0 > 0.30 else c_m, leaves=3)

    if flowers:
        # 柔雅粉白/淡樱/柔和玫粉园林花朵（告别刺眼大红大紫）
        flower_mats = (_mat('Canopy.Snow', 'Lotus.Pearl'), _mat('Canopy.Blush', 'Lotus.Blossom'),
                       _mat('Canopy.Petal', 'Lotus.Rose'))
        for j in range(12):
            a = 2.39996 * j + 0.2
            r = rng.uniform(0.08, 0.50)
            x, y = r * cos(a), r * sin(a)
            dome = max(0.0, 1.0 - (r / 0.58) ** 2)
            z = 0.26 + 0.42 * sqrt(dome) + rng.uniform(-0.02, 0.04)
            m = flower_mats[j % 3]
            for k in range(5):
                ka = k * 1.256637 + a
                fwd, side, up = _dir_basis(ka, 0.28, 0.0)
                _soft_ovate(b, (x, y, z), fwd, side, up, 0.072, 0.052, 0.015, m)

    return b.data('灌丛 · ' + color + (' 花' if flowers else ''))


@lru_cache(None)
def tree_bed():
    """广场树池：花岗岩围边 + 铸铁篦子 + 腐殖土微丘 + 沿边柔和麦冬地被细草。"""
    b = Mesh()
    rng = Random(2026)
    soil = _mat('Tree.Soil', 'Wood.Shadow')
    c_deep = _mat('Canopy.Deep', 'Leaf.Forest')
    c_mid = _mat('Canopy.Green', 'Leaf.Moss')
    c_tip = _mat('Canopy.Tips', 'Leaf.Olive')

    b.box(0, 0, .038, 2.18, 2.18, .084, 'Stone.Slate')
    b.box(0, 0, .085, 1.98, 1.98, .038, soil)
    # 中心自然微隆腐殖土护根丘
    b.ball(0, 0, .062, .42, soil, n=12, k=5, scale=(1.0, 1.0, 0.16))
    for i in range(4):
        a = i * pi * .5
        u, v = cos(a), sin(a)
        b.box(1.01 * u, 1.01 * v, .131, .164, 1.88, .14, 'Stone.Pearl', a)
        for t in range(-4, 5):
            b.box(.588 * u - .094 * t * v, .588 * v + .094 * t * u, .128, .649, .042, .035, 'Metal.Iron', a)
        b.box(u * .28, v * .28, .136, .065, .59, .037, 'Metal.Black', a)
    # 树池四角点缀极低矮舒缓的细叶麦冬软草（高度仅 ~0.16m，不挡人行，细节极其舒服）
    for cx, cy in ((-0.74, -0.74), (0.74, -0.74), (0.74, 0.74), (-0.74, 0.74)):
        for k in range(7):
            ang = k * 2.39996 + rng.uniform(-0.3, 0.3)
            fwd, side, up = _dir_basis(ang, rng.uniform(0.28, 0.72), rng.uniform(-0.25, 0.25))
            _soft_ovate(b, (cx + rng.uniform(-0.08, 0.08), cy + rng.uniform(-0.08, 0.08), 0.105),
                        fwd, side, up, rng.uniform(0.14, 0.22), rng.uniform(0.055, 0.082),
                        0.036, c_deep if k < 2 else (c_mid if k < 5 else c_tip))
    for i in range(3):
        a = i * 2 * pi / 3
        b.tube((.89 * cos(a), .89 * sin(a), .127), (.119 * cos(a), .119 * sin(a), 1.793), .039, 'Wood.Rose', 7)
    b.cyl(0, 0, 1.696, .183, .09, 'Metal.Iron', 9)
    return b.data('树池 · 石围边与铸铁篦子')


def street_tree(x, y, seed, kind):
    # 两轮行道树布置共用同一分区，保留原树位、间距和随机序列。
    if -141 < x < -132 and 229 < y < 299:
        return palm(), '临湖棕榈'
    if (51 < x < 56 and 376 < y < 453) or (58 < x < 117 and 369 < y < 377):
        return court_tree(seed % 2, True), '黄花风铃木'
    if 120.7 < x < 122.4 and 382 < y < 453:
        return court_tree(seed % 2, False), '羽叶乔木'
    return canopy(seed, kind), '春紫荆' if kind == 'flower' else '沿街乔木'


def tree(x, y, z=0, scale=1, seed=1, basin=True, droop=False, bloom=False):
    if basin:
        place(tree_bed(), '广场树池', x, y, z)
    data = willow(seed % 2) if droop else canopy(seed % 2, 'flower') if bloom else shade_tree(seed % 3)
    place(data, '垂柳' if droop else '紫荆' if bloom else '行道树', x, y, z, seed * 2.39,
          (scale, scale, scale * (1 + (seed % 7 - 3) * .034)))
    nav.disk('垂柳' if droop else '树池' if basin else '乔木', x, y, .65 if basin else .24 * scale, z - .28, z + 3.08 * scale)


@lru_cache(None)
def flowering_spray():
    """亭周近景的分枝柔雅花灌木：自然拱枝 + 圆润光滑折叶 + 粉白/淡玫柔和花簇。"""
    b = Mesh()
    rng = Random(171)
    bark = _mat('Tree.Bark', 'Wood.Rose')
    c_deep = _mat('Canopy.Deep', 'Leaf.Forest')
    c_mid = _mat('Canopy.Green', 'Leaf.Moss')
    c_tip = _mat('Canopy.Tips', 'Leaf.Olive')
    fl_mats = (_mat('Canopy.Blush', 'Lotus.Blossom'), _mat('Canopy.Petal', 'Lotus.Rose'),
               _mat('Canopy.Snow', 'Lotus.Pearl'))

    for stem in range(16):
        phi = stem * 2.39996 + 0.2
        u, v = cos(phi), sin(phi)
        r = rng.uniform(0.24, 0.74)
        z = rng.uniform(0.54, 1.12) - r * 0.14
        base = (u * r * 0.24, v * r * 0.24, -0.03)
        mid = (u * r * 0.70, v * r * 0.70, z * 0.62)
        end = (u * r, v * r, z)
        branch_chain(b, [base, mid, end], 0.017, 0.006, bark, 4)

        for j in range(9):
            t = rng.uniform(0.14, 1.0)
            q = mix(mid, end, t) if j < 6 else mix(base, mid, 0.42 + 0.54 * t)
            a = j * 2.39996 + phi
            pitch = rng.uniform(-0.16, 0.48)
            _ovate_rosette(b, rng, q, a, pitch, rng.uniform(0.12, 0.18), c_deep, c_mid, c_tip, leaves=3)

        if stem % 2 != 0:
            continue
        fl_mat = fl_mats[(stem // 2) % 3]
        for j in range(5):
            a = j * 1.256637 + phi
            fwd, side, up = _dir_basis(a, 0.26, 0.0)
            _soft_ovate(b, end, fwd, side, up, 0.088, 0.062, 0.018, fl_mat)

    return b.data('亭周 · 杜鹃状花灌木')


@lru_cache(None)
def rush():
    """草岸自然弧弯芦苇/芒草丛（三段光滑柔弧收尖叶带）。"""
    b = Mesh()
    rng = Random(81)
    mats = (_mat('Canopy.Deep', 'Grass.Shade'), 'Leaf.Moss', _mat('Canopy.Green', 'Leaf.Olive'),
            _mat('Canopy.Tips', 'Leaf.Olive'))
    for i in range(68):
        phi = i * 2.39996 + rng.uniform(-0.3, 0.3)
        x = rng.uniform(-0.74, 0.74)
        y = rng.uniform(-0.24, 0.24)
        h = rng.uniform(0.20, 0.54)
        bend = rng.uniform(0.18, 0.38) * (h / 0.38)
        u, v = cos(phi), sin(phi)
        px, py = -v, u
        w0 = rng.uniform(0.016, 0.025)
        w1 = w0 * 0.56
        p0L = (x - px * w0, y - py * w0, -0.05)
        p0R = (x + px * w0, y + py * w0, -0.05)
        p1L = (x + u * bend * 0.36 - px * w1, y + v * bend * 0.36 - py * w1, h * 0.58)
        p1R = (x + u * bend * 0.36 + px * w1, y + v * bend * 0.36 + py * w1, h * 0.58)
        tip = (x + u * bend, y + v * bend, h * rng.uniform(0.84, 1.0))
        mat = mats[i % len(mats)]
        k = len(b.v)
        b.v.extend((p0L, p0R, p1R, p1L, tip))
        b.face((k, k + 1, k + 2, k + 3), mat, True)
        b.face((k + 3, k + 2, k + 4), mat, True)
    return b.data('草岸 · 芦苇丛')
