"""14 / 15 西北运动区。U26/27 定位，6703、5740、9063、补充视频 f01–05 定外观与内场。

局部原点是跑道中心，+y 沿直道向北。赛道、足球场按实际米建造，平面反消 S。
其余用八道底图米，体育馆 66 + 38 + 66 m。依南翼玻璃后的深青帘推定南球北泳。
未实测柱距、内场尺寸、背面、入场口与看台级数。场馆与看台相接处共用地坪标高。
图 02、09 约束屏上竖栏与双梯位置，二层高度、梯级数和馆内衔接按原有外包络估算。
"""
from functools import lru_cache
from math import pi, sin, cos, atan2, sqrt, ceil, dist, radians
from plan import TRACK, TRACK_ROT, S, LANES, STRAIGHT, INNER, LANE, RADIUS
from kit import Mesh, place, group, material, rect, pt, ring, mix, lettering
from details import pane
import navdata as nav

C, D = cos(TRACK_ROT), sin(TRACK_ROT)
HALF = STRAIGHT / 2
H, R = HALF / S, RADIUS / S
FRONT = R + 1.82
WEST = 49.25
Z, GRASS = .038, .057
LINE = 'Athletics.Chalk'
RED, GREEN = 'Athletics.Red', 'Athletics.Green'
GOLD, ORANGE = 'Athletics.Gold', 'Athletics.Orange'
RAIL = 'Athletics.Umber'
STEP = .15
ARC_N = 256
GALLERY = Z+14*STEP
GLASS, TUBE = 'Glass.Athletics', 'Light.Athletics'
LINING, STEEL = 'Athletics.Lining', 'Metal.Aluminium'
HALL_X, HALL_Y = -76., 52.
SILL = .56  # 外沿至玻璃框外表面的进深，室内面层不穿出实墙
FLOOR_HALF = 18.-SILL
BAY = 5.54  # 11 跨，覆盖两道端墙内侧净空
# 图 18：台边 |y|=15，内山墙 |y|=19。第七级侧接舞台，第十四级到看台标高。
STAIR_W, RIG = 4., 14.30
STAGE_W = 2*(HALL_Y-33-STAIR_W)
WING = (STAGE_W+STAIR_W)/2
STAGE = Z+7*STEP
SIDE_X = -WEST-7*.30-.75
BALCONY = GALLERY+42*STEP  # 图 09 大屏上方的二层
# 两馆内端自东数第二跨。通廊从馆门平接，越过两条西侧地面通道。
LINK_X, LINK_HALF = HALL_X+4.125, 1.8
LINK_Z, PORTAL, SLOPE_END = GALLERY+.45, HALL_Y-30.8, 15.2
LINK_H, SLAB = 5.96, .16
POOL_X, POOL_Y = 10.5, 25.  # 池内壁半宽、半长


def xy(x, y):
    return TRACK[0]+C*x-D*y, TRACK[1]+D*x+C*y


def metric(x, y):
    return xy(x/S, y/S)


# 每隔一跨悬挂四组双管灯，预留给统一的昼暮照明。坐标与 _camera 一样未乘 S。
HALL_LIGHTS = [(*xy(HALL_X+x, s*HALL_Y+j*BAY), 10.68)
               for s in (-1, 1) for j in range(-5, 6, 2) for x in (-12, -4, 4, 12)]


def _place(data, name, x=0, y=0, z=0, a=0, scale=(1, 1, 1)):
    return place(data, name, *xy(x, y), z, TRACK_ROT+a, scale)


def _link(b, name, fixed=False):
    _place(b.data(name), name, scale=(1/S, 1/S, 1) if fixed else (1, 1, 1))


def _block(name, x, y, w, d, lo=-.1, hi=3):
    nav.block(name, *xy(x, y), w, d, lo, hi, TRACK_ROT)


def _deck(b, name, poly, h, mat, kind='platform', bottom=None, fixed=False):
    if bottom is None:
        b.flat(poly, h, mat)
    else:
        b.prism(poly, bottom, h, mat)
    coord = metric if fixed else xy
    nav.deck(name, kind, [coord(*p) for p in poly], h)


def _palette():
    for spec in [
        ('Track', 'b54139', .87, 0, 67), ('TrackDark', 'b93f37', .87, 0, 67),
        ('Sector', 'c95143', .84, 0, 57), ('Apron', 'af4436', .86, 0, 41),
        ('Chalk', 'fffdf1', .69), ('Turf', '346941', .92, 0, 37),
        ('Stripe', '7d9c54', .93, 0, 38), ('Inlay', '325f3d', .9, 0, 33),
        ('Net', 'f1eee1', .78), ('Red', 'b54a39', .76, 0, 32),
        ('RedEdge', 'd57258', .71), ('GreenEdge', '397958', .71),
        ('Green', '185338', .74, 0, 34), ('Gold', 'ffcc38', .69, 0, 38),
        ('GoldEdge', 'ffe174', .64), ('Orange', 'd77937', .72, 0, 31),
        ('Chair', '943728', .41, .12), ('Clay', '9b6350', .61, .09, 56),
        ('Sun', 'a76c57', .62, .09, 56), ('Fold', '844f42', .59, .14),
        ('Joint', 'c18c72', .52, .21), ('Roof', '9e978c', .48, .43, 36),
        ('Canopy', 'f4f3ed', .43, .23), ('LED', '080b14', .51, .08),
        ('Lining', 'eeeae1', .62), ('Curtain', '254753', .87),
        ('Oak', 'ddb075', .235), ('Maple', 'e3ba84', .244), ('Beech', 'd7a66c', .229),
        ('Aqua', '69add8', .26), ('Tile', '9acfe4', .218), ('Lane', '214969', .32),
        ('Umber', '49312c', .45, .45), ('Sign', '114993', .56),
        ('Ashlar', '59636a', .9, 0, 15), ('AshlarDark', '4d595f', .9, 0, 14),
        ('Mortar', '333c40', .94), ('Sand', 'c7ab80', .96, 0, 85),
        ('Clerestory', '222b32', .28, .18), ('Gable', 'e5dfca', .78, 0, 36),
        ('Grout', '507f9e', .61), ('Deck', 'e6e3d9', .317),
    ]:
        material('Athletics.' + spec[0], *spec[1:])
    # 单层玻璃同时在 GLB 与 Cycles 透光，泳池独立于湖面反射及夜景亮窗。
    for key, color, rough, alpha in ((GLASS, 'a9cbd4', .116, .135),
                                     ('Athletics.Skylight', 'd8e5e9', .23, .285),
                                     ('Athletics.Water', '48a7c0', .093, .275)):
        m = material(key, color, rough, .085)
        m.diffuse_color = (*m.diffuse_color[:3], alpha)
        m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'BLENDED'
        m.use_backface_culling = False
    lamp = material(TUBE, 'f3f7fc', .34, .05, 0, ('fff7e6', .82))
    nt = lamp.node_tree
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.target = 'CYCLES'
    out.location = (520, -470)
    light = nt.nodes.new('ShaderNodeEmission')
    light.location = (220, -470)
    light.inputs[0].default_value = (.96, .978, 1., 1.)
    light.inputs[1].default_value = 30.
    nt.links.new(light.outputs[0], out.inputs[0])


def _oval(r, n=ARC_N):
    return [(s*r*cos(pi*i/n), s*(HALF+r*sin(pi*i/n)))
            for s in (1, -1) for i in range(n+1)]


def _band(b, p, q, z, mat, loop=True):
    for i in range(0 if loop else 1, len(p)):
        b.flat([p[i-1], q[i-1], q[i], p[i]], z, mat)


def _stroke(b, p, q, w, z, mat=LINE):
    x, y = p
    u, v = q
    b.flat(rect((x+u)*.5, (y+v)*.5, dist(p, q), w, atan2(v-y, u-x)), z, mat)


def _arc(b, x, y, r, a, t, w, z, mat=LINE, n=48):
    ang = [a+(t-a)*j/n for j in range(n+1)]
    edge = lambda d: [(x+d*cos(u), y+d*sin(u)) for u in ang]
    _band(b, edge(r-w/2), edge(r+w/2), z, mat, False)


# 无外部字体，白漆号码的上方为逆时针奔跑方向。
def _number(b, n, x, y, a):
    strokes = (((-1, 1), (1, 1)), ((-1, 1), (-1, 0)), ((-1, -1), (1, -1)),
               ((1, 0), (1, -1)), ((-1, 0), (-1, -1)), ((-1, 0), (1, 0)),
               ((1, 1), (1, 0)))
    ids = ('', '63', '06542', '06532', '1563', '01532', '015432', '063', '0123456')
    def point(u, v):
        u = .239*u if n != 1 else 0
        return (x+u*cos(a)-.456*v*sin(a), y+u*sin(a)+.456*v*cos(a))
    for k in ids[n]:
        p, q = strokes[int(k)]
        _stroke(b, point(*p), point(*q), .087, Z+.016)
    if n == 1:
        _stroke(b, point(0, 1), (x-.19*cos(a)+.29*sin(a), y-.19*sin(a)-.29*cos(a)), .087, Z+.016)


def _starts(b):
    # 第一分道离内突沿 0.30，余道离线 0.20。南端 400 m，北端 200 m。
    for side in (-1, 1):
        a0 = pi if side == -1 else 0.
        def loc(r, a):
            return r*cos(a), side*HALF+r*sin(a)
        for i in range(LANES):
            inner = INNER+i*LANE
            mid = inner+LANE/2
            measurement = inner+(.20 if i else .30)
            lead = (2 if side == -1 else 1)*pi*(measurement-INNER-.30)
            angle = a0+lead/measurement
            _stroke(b, loc(inner, angle), loc(inner+LANE, angle), .055, Z+.013)
            # 第一道号码留在切点前的直道，余道沿切线排字。
            if i:
                xx, yy = loc(mid, angle-.89/mid)
            else:
                xx, yy = side*mid, side*(HALF-.89)
            _number(b, i+1, xx, yy, angle)
            for delta, mat in ((19., 'Gold.Star'), (29., 'Metal.Blue')):
                u = angle+delta/measurement
                b.flat([loc(mid-.21, u), loc(mid, u+.46/mid), loc(mid+.21, u)], Z+.012, mat)
        _stroke(b, (side*INNER, side*HALF), (side*RADIUS, side*HALF), .05, Z+.013)
    # 1500 m 集合起跑的渐开线，圆弧切点到外道逐渐前伸。
    r = INNER+.30
    phase = (100-STRAIGHT)/r
    tmax = sqrt((RADIUS/r)**2-1)
    def start(rad):
        out = []
        for j in range(53):
            t = tmax*j/52
            a = phase+t
            out.append((rad*(cos(a)+t*sin(a)), HALF+rad*(sin(a)-t*cos(a))))
        return out
    _band(b, start(r-.025), start(r+.025), Z+.014, LINE, False)
    for length in (100, 110):
        v = length-HALF
        b.flat(rect(-INNER-LANES*LANE/2, v, LANES*LANE, .05), Z+.012, LINE)
    for i in range(LANES):
        x = -INNER-(i+.5)*LANE
        _number(b, i+1, x, 100-HALF+.96, pi)
        for j in range(10):
            y = 110-HALF-13.72-j*9.14
            b.flat(rect(x-.445, y, .235, .06), Z+.015, 'Metal.Blue')
            b.flat(rect(x+.445, 100-HALF-13-j*8.5, .235, .06), Z+.015, 'Gold.Star')


def _track():
    b, edge, paint = Mesh(), Mesh(), Mesh()
    apron = _oval(FRONT*S)
    core = _oval(INNER)
    # 赛道、半圆内场、缓冲带共用同一标高，三角扇无窄长多边形封盖。
    for i, a in enumerate(core):
        b.flat([(0, 0), core[i-1], a], Z, 'Athletics.Sector')
    outdoor = _oval(RADIUS)
    _band(b, outdoor, apron, Z, 'Athletics.Apron')
    for i, p in enumerate(apron):
        q = apron[(i+1) % len(apron)]
        b.patch([pt(p, -.015), pt(q, -.015), pt(q, Z), pt(p, Z)], 'Paving.Edge')
    nav.surface('田径场 · 跑道与两端D区', 'track',
                [[pt(TRACK, Z), pt(metric(*apron[i-1]), Z), pt(metric(*p), Z)] for i, p in enumerate(apron)])
    for i in range(LANES):
        r = INNER+i*LANE
        _band(b, _oval(r), _oval(r+LANE), Z, 'Athletics.TrackDark' if i % 2 else 'Athletics.Track')
        if i:
            _band(paint, _oval(r-.05), _oval(r), Z+.011, LINE)
    # 独立单材质环带，外切点恰在 RADIUS。禁止将直道延长线、刻度等并入验尺件。
    _band(edge, _oval(RADIUS-.05), outdoor, Z+.011, LINE)
    _link(edge, '跑道 · 外缘', True)
    _band(paint, _oval(INNER-.066), core, Z+.012, LINE)
    _band(paint, _oval(RADIUS+.68), _oval(RADIUS+.89), Z+.008, 'Stone.Pearl')
    _band(paint, _oval(RADIUS+.757), _oval(RADIUS+.796), Z+.010, 'Stone.Slate')
    # 西直道接冲刺延伸区。仅在切点外铺设以免与正直道重叠。
    for side, end in ((1, 72.45), (-1, 62.2)):
        v = side*(HALF+end)/2
        ext = rect(-(INNER+RADIUS)/2, v, RADIUS-INNER+.48, end-HALF)
        _deck(b, '短跑延伸区'+('北' if side == 1 else '南'), ext, Z+.004,
              'Athletics.Track', 'track', fixed=True)
        for i in range(LANES+1):
            x = -INNER-i*LANE+.025
            paint.flat(rect(x, v, .05, end-HALF), Z+.009, LINE)
        paint.flat(rect(-(INNER+RADIUS)/2, side*end, RADIUS-INNER+.48, .06), Z+.01, LINE)
    # D38、无人机南端：沿底线的沙坑在草坪东南角外，面层与端区齐平。
    b.flat(rect(25.4, -56.5, 8.4, 4.3), Z+.003, 'Stone.Slate')
    b.flat(rect(25.4, -56.5, 8.22, 4.12), Z+.006, 'Athletics.Sand')
    for x in (14.7, 17.6):
        b.flat(rect(x, -56.5, .2, 1.22), Z+.005, LINE)
    _starts(paint)
    _link(b, '田径场 · 弹性面层与内场', True)
    _link(paint, '跑道 · 分道白线与错列起点', True)


@lru_cache(None)
def _goal():
    """7.32 × 2.44 净口。网绳拱垂，侧网与后网共用张紧边。"""
    b = Mesh()
    for x in (-3.71, 3.71):
        b.tube((x, 0, 0), (x, 0, 2.49), .05, 'Metal.White', 14)
        b.cyl(x, 0, .044, .09, .088, 'Metal.Zinc', 12)
        for p, q in [((x, 0, 2.47), (x, .92, 2.47)), ((x, .92, 2.47), (x, 2.14, .052)),
                     ((x, 2.14, .052), (x, 0, .052)), ((x, 0, 1.76), (x, .72, 2.46))]:
            b.tube(p, q, .022, 'Metal.White', 7)
    for y, z, r in [(0, 2.49, .05), (.92, 2.47, .022), (2.14, .052, .029)]:
        b.tube((-3.76, y, z), (3.76, y, z), r, 'Metal.White', 14 if not y else 7)
    def thread(p, q):
        b.tube(p, q, .0068, 'Athletics.Net', 4, smooth=False)
    def net(t, x):
        return (x, .92+1.22*t+.092*sin(pi*t), 2.47-2.418*t-.11*(1-t)*cos(x*pi/7.42))
    for i in range(45):
        x = 7.42*(i/44-.5)
        thread((x, 0, 2.47), net(0, x))
        for k in range(4):
            thread(net(k/4, x), net((k+1)/4, x))
    for k in range(1, 17):
        t = k/16
        for j in range(6):
            thread(net(t, 7.42*(j/6-.5)), net(t, 7.42*((j+1)/6-.5)))
        for x in (-3.71, 3.71):
            thread((x, 0, net(t, x)[2]), net(t, x))
    for i in range(1, 6):
        y = .92*i/6
        for q in range(6):
            def roof(j):
                x = 7.42*(j/6-.5)
                return (x, y, 2.47-.11*i/6*cos(x*pi/7.42))
            thread(roof(q), roof(q+1))
    for s in (-1, 1):
        x = 3.71*s
        for i in range(1, 13):
            y = 2.14*i/13
            thread((x, y, .052), (x, y, 2.47-2.418*max(0, (y-.92)/1.22)))
    return b.data('足球 · 张网球门')


def _goal_boundary(side, label):
    # 斜网逐层逼近，头顶先接触到后网；两柱间的正面保持敞开。
    def net_plane(t):
        return 50.92+1.22*t+.092*sin(pi*t)
    for x in (-3.71, 3.71):
        nav.disk(label+'球门柱', *metric(x, 50*side), .053/S, 0, GRASS+2.54/S)
        nav.barrier(label+'侧网', [metric(x, side*y) for y in (50, 52.14)], .029/S, 0, GRASS+2.47/S)
    for i in range(12):
        t, u = i/12, (i+1)/12
        y, end = net_plane(t), net_plane(u)
        _block(label+'球门斜网', 0, side*(y+end)/(2*S), 7.42/S, (end-y+.016)/S,
               GRASS+(2.36-2.308*u)/S, GRASS+(2.47-2.418*t)/S)
    _block(label+'球门顶网', 0, side*50.46/S, 7.43/S, 1.02/S, GRASS+2.36/S, GRASS+2.54/S)


def _pitch_drain(b):
    # A43 的浅色场边，分节盖板和窄缝环绕人造草皮，均在内缘以内。
    inner, outer = rect(0, 0, 66, 105), rect(0, 0, 67.08, 106.08)
    z = GRASS-.004
    _band(b, inner, outer, z, 'Stone.Pearl')
    _band(b, rect(0, 0, 66.72, 105.72), rect(0, 0, 66.8, 105.8), z+.003, 'Stone.Slate')
    panels = []
    for i in range(4):
        a, c = inner[i-1], inner[i]
        p, q = outer[i-1], outer[i]
        panels.append([(*metric(*u), z) for u in (a, c, q, p)])
        b.patch([pt(p, Z), pt(q, Z), pt(q, z), pt(p, z)], 'Stone.Granite')
        count = round(dist(a, c)/1.5)
        for j in range(count):
            _stroke(b, mix(a, c, j/count), mix(p, q, j/count), .022, z+.002, 'Paving.Joint')
    nav.surface('足球场排水盖板', 'pitch', panels)


def _pitch():
    b = Mesh()
    _pitch_drain(b)
    # U26 中轴亮度周期约 7.8 m。草皮含缓冲带，白边取 100 × 64 m。
    for i in range(27):
        b.flat(rect(0, (i-13)*105/27, 66, 105/27), GRASS,
               'Athletics.Turf' if i % 2 == 0 else 'Athletics.Stripe')
    nav.deck('足球场 · 双色草坪', 'pitch', [metric(*p) for p in rect(0, 0, 66, 105)], GRASS)
    h = GRASS+.008
    for x in (-32, 32):
        b.flat(rect(x, 0, .115, 100.115), h, LINE)
    for y in (-50, 0, 50):
        b.flat(rect(0, y, 64, .115), h, LINE)
    b.flat(ring(0, 0, .21, 24), h+.002, LINE)
    _arc(b, 0, 0, 9.15, 0, 2*pi, .115, h, n=112)
    for side, label in [(-1, '南'), (1, '北')]:
        for depth, width in [(5.5, 18.32), (16.5, 40.32)]:
            for x in (-width/2, width/2):
                b.flat(rect(x, side*(50-depth/2), .115, depth), h, LINE)
            b.flat(rect(0, side*(50-depth), width+.115, .115), h, LINE)
        b.flat(ring(0, side*39, .153, 20), h, LINE)
        t = atan2(sqrt(9.15**2-5.5**2), 5.5)
        _arc(b, 0, side*39, 9.15, -side*pi/2-t, -side*pi/2+t, .115, h)
        for s in (-1, 1):
            a = atan2(-side, -s)
            _arc(b, s*32, side*50, 1, a-pi/4, a+pi/4, .115, h, n=18)
            x, y = s*32.11, side*50.11
            b.cyl(x, y, GRASS+.78, .019, 1.56, 'Metal.White', 7)
            p = [(x, y, 1.62), (x, y, 1.32), (x+.38, y+.12, 1.41)]
            b.patch(p, 'Gold.Star')
            b.patch(p[::-1], 'Gold.Star')
            nav.disk('足球角旗', *metric(x, y), .023/S, 0, 1.63)
        _place(_goal(), label+'场球门', 0, 50*side/S, GRASS,
               0 if side == 1 else pi, (1/S, 1/S, 1/S))
        _goal_boundary(side, label)
    # A15、A43：南 D 区两块三角嵌草，正中留红色径向通道。
    for s in (-1, 1):
        poly = [(s*2.6, -59.4), (s*25.1, -59.4), (s*5.4, -73.6)]
        _deck(b, '南D区嵌草'+('东' if s > 0 else '西'), poly, GRASS,
              'Athletics.Inlay', 'pitch', fixed=True)
        for i in range(3):
            _stroke(b, poly[i-1], poly[i], .22, h, 'Stone.Marble')
    _arc(b, 0, HALF+20, 1.0675, 0, 2*pi, .08, Z+.009, n=44)
    _link(b, '足球场 · 条纹草坪与比赛白标', True)


def _face(b, p, q, low, high, mat, outside):
    """按外侧参考点确定竖面法向，曲线、两侧直道共用。"""
    if (q[1]-p[1])*(outside[0]-p[0]) < (q[0]-p[0])*(outside[1]-p[1]):
        p, q = q, p
    b.patch([pt(p, low), pt(q, low), pt(q, high), pt(p, high)], mat)


def _stone(b, p, q, h, end, outside):
    """D38/39 错缝青灰文化石。墙段朝外，入口斜边逐皮收头。"""
    if (q[1]-p[1])*(outside[0]-p[0]) < (q[0]-p[0])*(outside[1]-p[1]):
        p, q, h, end = q, p, end, h
    length = dist(p, q)
    nx, ny = (q[1]-p[1])/length, (p[0]-q[0])/length
    base = [pt(p,-.025), pt(q,-.025), pt(q,end), pt(p,h)]
    b.patch(base, 'Athletics.Mortar')
    b.patch([(x-.032*nx,y-.032*ny,z) for x,y,z in reversed(base)], 'Athletics.AshlarDark')
    n = max(1, round(length/.45))
    for j in range(ceil(max(h,end)/.215)):
        low = j*.215
        for i in range(n+j%2):
            a = max(0, (i-.5*(j%2))/n)+.005/length
            c = min(1, (i+1-.5*(j%2))/n)-.005/length
            u, v = [min(low+.204, h+(end-h)*t) for t in (a,c)]
            if min(u,v) <= low+.01:
                continue
            x, y = mix(p,q,a), mix(p,q,c)
            face = [pt(x,low), pt(y,low), pt(y,v), pt(x,u)]
            relief = .016+.004*((i+2*j)%3)
            front = [(r+nx*relief,s+ny*relief,z) for r,s,z in face]
            mat = 'Athletics.AshlarDark' if (2*i+j)%5 < 2 else 'Athletics.Ashlar'
            b.loft(face, front, mat, False)
            b.patch(front, mat)


def _square_rail(b, p, q, z, end, height, first=True):
    # 入口与主席台宽梯均为深咖方管，竖杆在斜扶手下保持竖直。
    foot = .19 if end != z and height > 1 else .09
    for h, w in ((foot,.028), (height-.14,.028), (height,.052)):
        b.beam(pt(p,z+h), pt(q,end+h), w, w, RAIL)
    n = ceil(dist(p,q)/.148)
    for i in range(0 if first else 1,n+1):
        post = i%9 == 0 or i == n
        w = .046 if post else .022
        lo,hi = (0,height) if post else (foot,height-.14)
        b.box(*mix(p,q,i/n), z+(end-z)*i/n+(lo+hi)/2, w,w,hi-lo, RAIL)


def _rail(b, path, floor, height=1.04, dense=False):
    for j, point in enumerate(path):
        x, y = point
        b.box(x, y, floor+height/2, .052, .052, height, STEEL)
        b.box(x, y, floor+.035, .115, .115, .07, 'Metal.Zinc')
        if not j:
            continue
        p, q = path[j-1], point
        for rise, width in ((.12, .036), (height*.81, .042), (height, .068)):
            b.beam(pt(p, floor+rise), pt(q, floor+rise), width, width, STEEL)
        if dense:
            n = max(2, ceil(dist(p, q)/.153))
            for k in range(1, n):
                x, y = mix(p, q, k/n)
                # 细杆用三棱空心截面，环场近两千根杆无需单独封盖。
                tri = ring(x, y, .013, 3)
                b.loft([pt(t, floor+.12) for t in tri],
                       [pt(t, floor+height*.81) for t in tri], STEEL, False)


def _line(p, q, spacing=1.75):
    count = ceil(dist(p, q)/spacing)
    return [mix(p, q, i/count) for i in range(count+1)]


def _guard(b, label, p, q, h, dense=False):
    _rail(b, _line(p, q), h, dense=dense)
    nav.barrier(label, [xy(*p), xy(*q)], .053, -.1, h+1.08)


def _bend(s, d=0):
    return lambda t, v: ((FRONT+d+v)*cos(t/FRONT), s*H+(FRONT+d+v)*sin(t/FRONT))


def _east(t, v):
    return FRONT+v, t


def _west(t, v):
    return -WEST-v, t


def _west_exit(s):
    # 两端短墙向场外退一步，避开 y=±74 的末跨上阶口。
    x, y = _bend(s)(radians(138*s)*FRONT, 0)
    return x, y+1.3*s


def _stand(b, label, point, start, stop, count, rows, depth, color, aisle,
           rear=.62, sides=(True, True), base=Z, aisle_width=1.84):
    """同一放样生成坐阶、每排两级的登阶通道、后平台与通行三角面。"""
    surfaces = []
    span = (stop-start)/count
    back = rows*depth
    rise = .179 if rear else STEP
    top = base+rows*2*rise
    intervals = []
    arc = point not in (_east, _west)
    for k in range(count):
        mid = start+span*(k+.5)
        a, c = mid-aisle_width/2, mid+aisle_width/2
        for u, v, is_step in ((mid-span/2, a, False), (a, c, True), (c, mid+span/2, False)):
            div = max(1, ceil((v-u)/(1.64 if arc else 4.2)))
            for j in range(div):
                intervals.append((u+j*(v-u)/div, u+(j+1)*(v-u)/div, is_step))
        # 两色相接处封住半级高差，座区通道无需穿过挡板。
        for x, delta in ((a, 1), (c, -1)):
            for j in range(rows):
                u = j*depth
                _face(b, point(x, u), point(x, u+depth/2), base+(2*j+1)*rise,
                      base+(2*j+2)*rise, color, point(x+delta, u))
    def floor(corners, h, tint):
        b.flat(corners, h, tint)
        surfaces.append([(*xy(*p), h) for p in corners])
    for a, c, is_step in intervals:
        steps = rows*2 if is_step else rows
        tint = aisle if is_step else color
        if rear:
            floor([point(a, -.82), point(c, -.82), point(c, 0), point(a, 0)], Z+.005, 'Paving.Edge')
        for j in range(steps):
            u, v = j*back/steps, (j+1)*back/steps
            low, high = base+(top-base)*j/steps, base+(top-base)*(j+1)/steps
            p, q = point(a, u), point(c, u)
            floor([p, q, point(c, v), point(a, v)], high, tint)
            _face(b, p, q, low if j else -.02, high, tint, point(a, u-.3))
            if is_step:
                b.flat([point(a, u+.018), point(c, u+.018), point(c, u+.044), point(a, u+.044)],
                       high+.003, aisle+'Edge' if aisle in (RED, GREEN) else 'Athletics.GoldEdge')
            else:
                # 排沿倒口与竖向伸缩缝，蓝灰色背墙藏在坐阶后面。
                edge = tint+'Edge' if tint in (RED, GREEN, GOLD) else tint
                b.beam(pt(p, high-.017), pt(q, high-.017), .026, .037, edge)
                if j == steps-1 or j % 2 == 0:
                    b.flat([point(a, u), point(a+.015, u), point(a+.015, v), point(a, v)],
                           high+.002, 'Paving.Joint' if tint != GREEN else 'Athletics.GreenEdge')
        if rear:
            d = back+rear
            floor([point(a, back), point(c, back), point(c, d), point(a, d)], top, color)
            p, q = point(a, d), point(c, d)
            _stone(b, p, q, top+.17, top+.17, point(a,d+1))
            b.beam(pt(p,top+.185), pt(q,top+.185), .12,.046, 'Athletics.AshlarDark')
    if rear:
        rail = [point(t, back+rear) for t, _, _ in intervals]+[point(stop, back+rear)]
        for p,q in zip(rail,rail[1:]):
            _square_rail(b, p,q,top+.208,top+.208,.93,p==rail[0])
        nav.barrier(label+'后栏', [xy(*p) for p in rail], .11, -.12, top+1.13)
    for close, s, sign in zip(sides, (start, stop), (-1, 1)):
        if not close:
            continue
        if rear:
            p, m, q = (point(s,t) for t in (0,back,back+rear))
            for a,c,low,high in ((p,m,base+.38,top+.185), (m,q,top+.185,top+.185)):
                _stone(b, a,c,low,high,point(s+sign,0))
                b.beam(pt(a,low), pt(c,high), .105,.046,'Athletics.AshlarDark')
                _square_rail(b, a,c,low,high,.93,a==p)
            nav.barrier(label+'端栏', [xy(*p), xy(*q)], .062, -.1, top+1.1)
            continue
        for j in range(rows):
            u, v = j*depth, (j+1)*depth
            p, q = point(s, u), point(s, v)
            high = base+(2*j+2)*rise
            _face(b, p, q, -.025, high, 'Stone.Slate', point(s+sign, u))
            b.beam(pt(p, high+.018), pt(q, high+.018), .108, .09, 'Stone.Pearl')
        p, q = point(s, 0), point(s, back+rear)
        for j in range(rows+1):
            pos = point(s, depth*j)
            z = base+2*j*rise
            b.box(*pos, z+.525, .052, .052, 1.05, 'Metal.Frame')
        for h in (.62, 1.06):
            b.beam(pt(p, base+h), pt(point(s, back), top+h), .049, .056, 'Metal.Zinc')
        nav.barrier(label+'端栏', [xy(*p), xy(*q)], .062, -.1, top+1.1)
    nav.surface(label, 'stand', surfaces)


def _wall(b, name, line):
    for p, q in zip(line, line[1:]):
        b.beam(pt(p,.53), pt(q,.53), .15,1.105,'Athletics.Mortar')
        d = .076/dist(p,q)
        for side in (-1,1):
            dx,dy = side*d*(q[1]-p[1]),side*d*(p[0]-q[0])
            _stone(b,(p[0]+dx,p[1]+dy),(q[0]+dx,q[1]+dy),1.08,1.08,(p[0]+2*dx,p[1]+2*dy))
        b.beam(pt(p,1.09), pt(q,1.09), .225,.08,'Athletics.AshlarDark')
        _square_rail(b,p,q,1.13,1.13,.64,p==line[0])
    nav.barrier(name, [xy(*p) for p in line], .12, -.12, 1.82)


def _entry(b, name, p, q, h=Z, clear=8.5, inset=True):
    if inset:
        a,c = p,q
        p,q = mix(a,c,.155/dist(a,c)), mix(c,a,.155/dist(a,c))
    nav.opening(name, xy(*p), xy(*q), h, clear)


def _gate_sign(p, q, z, letter):
    # D027、039，从场外看位于入口左侧的外墙上。局部 -Y 朝场外。
    angle = atan2(q[1]-p[1], q[0]-p[0])
    x,y = mix(q,p,.46/dist(p,q))
    b = Mesh()
    blue = 'Athletics.Sign'
    b.box(0,-.05,z,.46,.03,1.10,blue)
    b.box(0,-.068,z-.17,.38,.008,.184,LINE)
    b.box(0,-.069,z+.178,.242,.008,.016,LINE)
    for a in (-1,1):
        b.box(.113*a,-.069,z+.114,.016,.008,.13,LINE)
        u = -.051*a
        b.box(u,-.069,z+.067,.015,.008,.094,LINE)
        for k in (-1,1):
            b.beam((u,-.069,z+.067+a*.048),(u+k*.039,-.069,z+.067+a*.009),.009,.019,LINE)
    _place(b.data('田径场蓝牌'),'田径场出入口',x,y,a=angle)
    def label(text,u,v,w,h,mat=LINE):
        xx,yy = xy(x+u*cos(angle)+.076*sin(angle),y+u*sin(angle)-.076*cos(angle))
        lettering(text,xx,yy,z+v,w,h,.005,mat,'simhei.ttf',1.06,TRACK_ROT+angle)
    label('贵港市高级中学',0,.455,.36,.046)
    label('田径场',0,.301,.36,.104)
    label(letter,-.04,-.17,.142,.14,blue)
    for j,ch in enumerate('出入口'):
        label(ch,.134,-.115-j*.055,.052,.049,blue)


def _ring():
    b = Mesh()
    # D003、028、040、041：仅东直道红坐阶配绿梯道，弯道沿用原色。
    for sign, label in [(-1, '南'), (1, '北')]:
        lo, hi = (-H, -3) if sign == -1 else (3, H)
        _stand(b, '东看台'+label+'段', _east, lo, hi, 2, 6, .56, RED, GREEN,
               sides=(sign > 0, sign < 0))
    sectors = [
        ('东南转角', -1, -23, 0, 1, 6, .56, (True, False)),
        ('东北转角', 1, 0, 23, 1, 6, .56, (False, True)),
        ('北弯东区', 1, 29, 87, 3, 7, .56, (True, True)),
        ('北弯西区', 1, 93, 138, 2, 7, .56, (True, True)),
        ('南弯西区', -1, -138, -113, 1, 6, .60, (True, True)),
        ('南弯中区', -1, -112.5, -94, 1, 3, .59, (True, True)),
        ('南弯东区', -1, -86, -62, 1, 3, .59, (True, False)),
        ('东南门西段', -1, -62, -45.5, 1, 3, .59, (False, True)),
        ('东南门东段', -1, -38.5, -23, 1, 6, .56, (True, False)),
    ]
    for label, sign, a, c, count, rows, pitch, sides in sectors:
        _stand(b, label, _bend(sign), radians(a)*FRONT, radians(c)*FRONT, count, rows,
               pitch, GREEN, RED, .52 if rows == 3 else .62, sides)
    # 相邻球场边界 x=-99，东门只铺至本场人行线。
    _deck(b, '田径场东入口铺面', rect((FRONT+52.95)/2, 0, 52.95-FRONT, 5.92),
          Z, 'Paving.Light', bottom=-.01)
    _entry(b, '田径场东门', (FRONT+1.0, -3), (FRONT+1.0, 3))
    for label, sign, a, c, reach in [
            ('东北口', 1, 23, 29, 5.25), ('北门', 1, 87, 93, 5.02),
            ('南门', -1, -94, -86, 2.62), ('东南门', -1, -45.5, -38.5, 2.10)]:
        at = _bend(sign)
        u, v = radians(a)*FRONT, radians(c)*FRONT
        if label in ('东北口','东南门'):
            depth = 3.98 if sign > 0 else 2.29
            _gate_sign(at(u-1,depth),at(u,depth),1.09 if sign > 0 else .69,'C' if sign > 0 else 'A')
        if label == '东南门':
            # D038 入口横向排水口，在跑道外缘的盖板带上。
            t = (u+v)/2
            angle = t/FRONT+pi/2
            x,y = at(t,.78/S-1.82)
            b.flat(rect(x,y,2.2,.31,angle),Z+.013,'Athletics.Mortar')
            for j in range(-14,15):
                b.flat(rect(x+j*.074*cos(angle),y+j*.074*sin(angle),.021,.31,angle),
                       Z+.016,'Metal.Frame')
        d = 1.04
        _entry(b, '田径场'+label, at(u, d), at(v, d), Z+.002)
        _deck(b, '田径场'+label+'铺面', [at(u, -.1), at(v, -.1), at(v, reach), at(u, reach)],
              Z+.002, 'Paving.Light', bottom=-.02)
    for s, name in ((-1, '西南'), (1, '西北')):
        x, y = _west_exit(s)
        _wall(b, name+'短墙', _line((-WEST, y), (-44.4, y)))
        _wall(b, name+'收口墙', _line((-38.6, y), (x, y-1.3*s)))
        _entry(b, '田径场'+name+'口', (-44.4, y), (-38.6, y))
    _link(b, '环形看台 · 东直道红阶绿梯、弯道绿阶红梯及入场口')


# 每齿两块竖直斜板。南端高窗以上保留锯齿压顶。
PILLARS = (-16.5, -8.25, 0, 8.25, 16.5)
GLASS_H, DOOR_H, JAMB = 4.62, 2.48, .94
EAVE = GALLERY + GLASS_H + .24


def _folds(b, count, end=False, south=False):
    """局部 -Y 为外。脊封边、水平分仓、竖向板缝沿折线铺设。"""
    width = 3*count
    for i in range(count):
        a = -width/2+3*i
        low = EAVE if end or abs(a+1.5) < 15 else .16
        if south:
            low = 13.36
        profile = ((a, .355, 14.98), (a+1.5, .032, 15.78), (a+3, .355, 14.98))
        for k in (0, 1):
            p, q = profile[k:k+2]
            tint = 'Athletics.Sun' if k else 'Athletics.Clay'
            b.patch([pt(p, low), pt(q, low), q, p], tint)
            # 屋面以上的女儿墙内表面，斜压顶封口及窗洞顶面。
            rear_p, rear_q = (p[0], .62, p[2]), (q[0], .62, q[2])
            b.patch([p, q, rear_q, rear_p], 'Athletics.Fold')
            b.patch([pt(q, 14.84), pt(p, 14.84), rear_p, rear_q], 'Athletics.Clay')
            b.patch([pt(q, low), pt(p, low), pt(rear_p, low), pt(rear_q, low)], 'Athletics.Fold')
            b.beam(p, q, .078, .053, 'Athletics.Fold')
            for z in (3.81, 6.97, 9.22, 11.85, 14.27):
                if z > low:
                    b.beam(pt(p, z), pt(q, z), .027, .038, 'Athletics.Fold')
            for j in range(3):
                x, y, h = mix(p, q, j/3)
                b.box(x, y-.006, (h+low)/2, .034 if not j else .014, .028, h-low,
                      'Athletics.Fold' if j == 0 and not k else 'Athletics.Joint')
        if not end and a in (-18., 15.):
            u = -15 if a < 0 else 15
            b.box(u, .498, EAVE/2, .065, .323, EAVE, 'Athletics.Fold')
    b.box(0,.573,(14.9+EAVE)/2,width-.02,.094,14.9-EAVE,'Athletics.Clay')
    b.box(0, .634, 13.79, width-.96, .055, 2.13, 'Athletics.Fold')


def _glazing(b, center, depth, width, n, opening=False):
    """f02、04 的深灰细窗格。中扇侧滑到固定扇内，门洞下段留空。"""
    z, high = GALLERY, GALLERY+GLASS_H
    left, right = center-width/2, center+width/2
    cuts = [left+i*width/n for i in range(n+1)]
    if opening:
        cuts[n//2-1], cuts[n//2+1] = -JAMB, JAMB
    for i, x in enumerate(cuts):
        base = z+DOOR_H if opening and i == n//2 else z
        b.box(x, depth, (high+base)/2, .073 if i in (0,n) else .052,
              .112, high-base, 'Metal.Frame')
        if i == n:
            continue
        u = cuts[i+1]
        clear = opening and abs((x+u)/2) < JAMB
        low = z+DOOR_H if clear else z
        b.patch([(x,depth,low), (u,depth,low), (u,depth,high), (x,depth,high)], GLASS)
        if not clear:
            for dz, thick in ((.05,.096), (1.06,.048)):
                b.box((x+u)/2, depth-.004, z+dz, u-x, .128, thick, 'Metal.Frame')
    for dz, thick in ((DOOR_H,.092), (3.56,.053), (GLASS_H-.04,.08)):
        b.box(center, depth-.003, z+dz, width, .12, thick, 'Metal.Frame')
    if opening:
        b.box(0, depth-.073, z+DOOR_H+.037, 4.01, .224, .128, 'Metal.Iron')
        for s in (-1, 1):
            x = s*(JAMB+.065)
            b.box(x, depth+.09, z+1.236, .067, .083, 2.45, STEEL)
            b.cyl(x, depth-.152, z+1.19, .022, .78, STEEL, 8)
            for dz in (.87,1.51):
                b.tube((x,depth,z+dz), (x,depth-.151,z+dz), .02, STEEL, 6)
            for dz in (.1, 2.395):
                b.box(1.473*s, depth+.09, z+dz, .984, .078, .067, STEEL)


def _doors(b, x, y, z, w, h):
    """双扇门连亮窗，门边、踢脚和两组弯把手。"""
    pane(b, x, y, z, w, h, 2, 'Glass.Recess', transom=.71, th=.077)
    b.box(x, y-.055, z+.16, w, .136, .225, 'Metal.Frame')
    b.box(x, y-.056, z+h*.37, w, .112, .048, 'Metal.Aluminium')
    for s in (-1, 1):
        xx = x+s*.122
        b.cyl(xx, y-.198, z+1.13, .021, .764, 'Metal.Aluminium', 7)
        for dz in (.82, 1.46):
            b.tube((xx, y-.09, z+dz), (xx, y-.199, z+dz), .02, 'Metal.Zinc', 6)


@lru_cache(None)
def _endwall(link=0, south=False):
    """外廊与原四个开口平齐，玻璃坐落在室内台基上，窗后无封闭挡板。"""
    b = Mesh()
    _folds(b, 12, True, south)
    if south:
        # D010、035：赭色顶边和两侧包角内，米白墙的暗高窗由柱间墙分为四跨。
        wall = 'Athletics.Gable'
        for side in (-1,1):
            b.box(side*16.56,.395,12.30,.12,.30,1.28,wall)
            b.box(17.31*side,.29,(EAVE+13.36)/2,1.38,.52,13.36-EAVE,'Athletics.Clay')
        b.box(0,.28,EAVE+.30,33.24,.50,.60,'Athletics.Sun')
        for bottom,top in ((EAVE+.60,11.66),(12.94,13.36)):
            b.box(0,.395,(bottom+top)/2,33.24,.30,top-bottom,wall)
        for i in range(4):
            x = -12.375+i*8.25
            b.box(x,.439,12.30,7.57,.15,1.28,'Athletics.Clerestory')
            for s in (-1,1):
                b.box(x+s*3.955,.395,12.30,.34,.30,1.28,wall)
            for j in range(-3,4):
                b.box(x+j*.946,.353,12.30,.035,.04,1.28,'Metal.Frame')
            b.box(x,.186,9.53,.47,.16,.66,'Athletics.Clerestory')
            b.box(x,.148,9.91,.63,.27,.10,wall)
    for w,v,d in ((34.5,1.274,1.394),(33.8,2.19,.44)):
        b.box(0,v,(13.48+EAVE)/2,w,d,13.48-EAVE,LINING)
    b.box(0, 1.335, EAVE-.12, 33.85, 2.15, .24, 'Stone.Slate')
    b.box(0, 2.193, GALLERY/2, 33.5, .236, GALLERY, 'Stone.Slate')
    for s in (-1, 1):
        b.box(17.23*s, 1.59, EAVE/2, 1.37, 1.38, EAVE, 'Athletics.Clay')
        b.box(17.26*s, .471, EAVE/2, 1.36, .899, EAVE, 'Athletics.Clay')
        b.box(17.26*s, .023, .18, 1.38, .073, .36, 'Stone.Slate')
        b.box(17.265*s, .014, 3.662, .05, .059, 6.616, 'Athletics.Joint')
    for x in PILLARS:
        b.box(x, .476, .247, .748, .748, .494, 'Stone.Basalt')
        b.box(x, .476, (EAVE+.43)/2, .61, .61, EAVE-.43, 'Athletics.Clay')
        b.box(x, .151, (EAVE+.465)/2, .375, .041, EAVE-.465, 'Athletics.Sun')
        b.box(x, 2.20, (13.41+GALLERY)/2, .546, .665, 13.41-GALLERY, LINING)
        b.box(x, 2.21, GALLERY/2, .54, .35, GALLERY, 'Stone.Granite')
    for i in range(4):
        x = -12.375+i*8.25
        if link and x == link*(LINK_X-HALL_X):
            # 门内外不留固定下窗或横档，玻璃移门全部收到两侧。
            for side in (-1, 1):
                _glazing(b, x+side*2.7175, 2.20, 2.315, 3)
                u = x+side*1.56
                b.box(u, 2.20, GALLERY+1.38, .08, .22, 2.76, 'Metal.Frame')
                b.box(u+side*.76, 2.32, GALLERY+1.354, 1.51, .058, 2.7, GLASS)
                b.cyl(u+side*.13, 2.411, GALLERY+1.14, .023, .72, 'Steel.Brushed', 8)
                for dz in (.8,1.48):
                    b.tube((u+side*.13,2.35,GALLERY+dz), (u+side*.13,2.41,GALLERY+dz),
                           .018,'Steel.Brushed',6)
            b.box(x, 2.20, GALLERY+2.8, 3.2, .27, .16, 'Metal.Frame')
            b.box(x, 2.20, (EAVE+GALLERY+2.88)/2, 3.12,.13,EAVE-GALLERY-2.88, GLASS)
            b.box(x, 2.35, GALLERY+2.79, 2.16,.037,.045, 'Light.Cornice')
        else:
            _glazing(b, x, 2.20, 7.75, 8)
        b.box(x, 1.38, EAVE-.264, 3.52, .087, .053, 'Light.Cornice')
    return b.data('体育馆 · 南山墙高窗' if south else '体育馆 · 赭褐折板与玻璃柱廊'+('内通门' if link else ''))


@lru_cache(None)
def _longwall(rear=False):
    b = Mesh()
    _folds(b, 22)
    # 两端实墙收口，约 30 m 通透窗带。内白墙、柱、墙顶的蓝灰通风百叶仅朝馆内。
    for s in (-1, 1):
        b.box(24*s, .52, EAVE/2, 18, .326, EAVE, 'Athletics.Clay')
        b.box(24*s, .191, .11, 18, .335, .246, 'Stone.Basalt')
        b.box(s*22.87, .829, (EAVE+GALLERY)/2, 15.84, .38, EAVE-GALLERY, LINING)
        b.box(32.728*s, .238, 7.607, .524, .422, 14.694, 'Athletics.Clay')
        b.box(s*15., .553, (EAVE+GALLERY)/2, .456, .533, EAVE-GALLERY, LINING)
        b.box(s*15., .266, (EAVE+GALLERY)/2, .102, .11, EAVE-GALLERY, 'Athletics.Fold')
    b.box(0, .819, (13.49+EAVE)/2, 61.76, .431, 13.49-EAVE, LINING)
    b.box(0, .745, EAVE-.123, 29.972, .623, .246, LINING)
    b.box(0, .52, (GALLERY-.008)/2, 30, .518, GALLERY-.008, 'Stone.Slate')
    b.box(0, .205, GALLERY-.079, 30, .392, .146, 'Stone.Granite')
    b.box(0, .334, EAVE-.097, 30.05, .193, .192, 'Metal.Frame')
    for x in range(-12, 13, 6):
        _glazing(b, x, .645, 5.52, 6, x == 0)
    for x in range(-27, 28, 6):
        if abs(x) < 15:
            b.box(x, .679, (EAVE+GALLERY)/2, .505, .48, EAVE-GALLERY, LINING)
        b.box(x, 1.022, (12.87+GALLERY)/2, .573, .447, 12.87-GALLERY, LINING)
        b.box(x, 1.209, GALLERY+1.1, .594, .102, 2.2, 'Athletics.Deck')
        b.box(x, 1.15, 10.962, .752, .742, .376, LINING)
        b.box(x, 1.293, GALLERY+2.496, .159, .12, .374, 'Metal.Frame')
    if not rear:
        b.box(0, 1.054, 11.913, 61.06, .043, 1.24, 'Sign.Navy')
        for j in range(10):
            b.box(0, 1.098, 11.37+j*.12, 61.06, .05, .044, 'Metal.Frame')
    length = 5.8 if rear else 8.1
    b.box(0, -.392, 5.81, length, 1.826, .113, 'Metal.Frame')
    b.box(0, -1.307, 5.774, length, .076, .131, STEEL)
    b.box(0, -.835, 5.738, length*.69, .094, .046, 'Light.Cornice')
    for x in (-.43*length, .43*length):
        b.tube((x,-1.223,5.89), (x,.28,6.923), .027, 'Metal.Zinc', 8)
    return b.data('体育馆 · 尖齿折板'+('外侧' if rear else '临场'))


@lru_cache(None)
def _roof():
    """外围天沟与承托梁。十一跨折面和四角锥钢网架各实例化十一遍。"""
    b = Mesh()
    for s in (-1, 1):
        b.box(17.08*s, 0, 13.413, .858, 64.83, .164, 'Metal.Frame')
        b.box(16.782*s, 0, 12.861, .241, 61.587, .412, STEEL)
        b.box(16.696*s, 0, 11.228, .227, 61.587, .226, STEEL)
        b.box(0, 31.41*s, 13.426, 34.52, 2.213, .124, 'Athletics.Roof')
        b.box(0, 30.425*s, 11.228, 33.74, .24, .226, STEEL)
        b.box(0, 30.427*s, 12.877, 33.74, .24, .351, STEEL)
        for j in range(11):
            y = (j-5)*BAY
            b.box(16.999*s, y, 13.978, .366, .124, 1.044, 'Athletics.Fold')
            b.beam((16.935*s,y,14.396),(17.68*s,y,14.925),.114,.123,'Athletics.Fold')
    return b.data('体育馆 · 十一跨折板屋架')


@lru_cache(None)
def _space_bay():
    """六米模板按 BAY 缩放，两排倒四角锥共弦杆，屋脊两侧留采光带。"""
    b = Mesh()
    for s in (-1, 1):
        def roof(t):
            return s*t, 14.41-.298*t
        for start, end, mat in ((0, .268, 'Athletics.Roof'), (.268, .76, GLASS), (.76, 3, 'Athletics.Roof')):
            y, z = roof(start)
            v, h = roof(end)
            face = [(-16.85,y,z),(16.85,y,z),(16.85,v,h),(-16.85,v,h)]
            face = face if s == 1 else face[::-1]
            if mat == GLASS:
                b.patch(face, mat)
            else:
                b.loft([(x,u,k-.069) for x,u,k in face], face, mat)
        for t in (.262, .76, 1.878, 2.896):
            y, z = roof(t)
            b.box(0, y, z-.077, 33.772, .097, .159, 'Metal.Zinc')
        for i in range(-12, 13):
            x = i*1.395
            b.beam((x,0,14.417),(x,3*s,13.527), .057,.054,STEEL)
            if i % 2 == 0:
                b.beam((x,0,14.257),(x,2.90*s,13.416), .129,.134,STEEL)
                b.box(x, s*2.90, 13.183, .114, .116, .502, STEEL)
        b.box(0, 1.5*s, 11.23, 33.411, .101, .102, STEEL)
    b.box(0, 0, 14.429, 33.82, .094, .086, STEEL)
    # 6 m 网架重复段。上弦杆及球节点只由相邻两段中的一段负责。
    for y in (-3., 0.):
        b.box(0, y, 12.969, 33.52, .133, .142, STEEL)
    for i in range(13):
        x = (i-6)*2.79
        b.box(x, 0, 12.975, .14, 6, .144, STEEL)
        b.box(x, 0, 13.573, .147, .15, 1.196, STEEL)
        if i == 12:
            continue
        u = x+1.395
        b.box(u, 0, 11.23, .092, 6, .098, STEEL)
        for v in (-1.5, 1.5):
            p = (u, v, 11.23)
            b.ball(*p, .147, 'Metal.Zinc', 7, 4)
            for dx in (-1.395, 1.395):
                for dy in (-1.5, 1.5):
                    b.tube(p, (u+dx, v+dy, 12.974), .049, STEEL, 6)
    return b.data('体育馆 · 四角锥空间桁架与屋脊采光带')


@lru_cache(None)
def _lights():
    b = Mesh()
    for x in (-12, -4, 4, 12):
        for s in (-1, 1):
            b.cyl(x, s*.934, 10.991, .017, .506, 'Metal.Zinc', 6)
            b.tube((x+s*.073,-1.108,10.68), (x+s*.073,1.108,10.68), .044, TUBE, 8)
        b.box(x, 0, 10.766, .324, 2.328, .104, 'Metal.White')
        b.box(x, 0, 11.229, .063, 3.09, .062, 'Metal.Zinc')
    return b.data('体育馆 · 四组悬吊双管灯')


@lru_cache(None)
def _gallery_rail():
    b = Mesh()
    _rail(b, [(1.5*i, 0) for i in range(5)], 0, 1.025, True)
    return b.data('西看台 · 镀锌栏节')


@lru_cache(None)
def _yellow_risers():
    """6703 黄色座区前沿有短竖槽和下翻唇。重复一块十米宽的半跨。"""
    b = Mesh()
    for j in range(7):
        x, h = -WEST-.75*j, Z+2*STEP*(j+1)
        b.box(x+.019,5,h-.025,.042,9.985,.044,'Athletics.GoldEdge')
        for i in range(18):
            y = (i+.5)*10/18
            # 阴缝靠实体阶面闭合，两道折边共用底边，避免每道缝另加两个盒子。
            _face(b,(x+.005,y-.029),(x+.005,y+.022),h-.20,h-.048,ORANGE,(x+1,y))
            _face(b,(x+.005,y+.022),(x+.039,y+.028),h-.18,h-.046,GOLD,(x+1,y))
            _face(b,(x+.039,y+.028),(x,y+.047),h-.18,h-.046,GOLD,(x+1,y))
            b.flat(rect(x-.162,y,.317,.015),h+.0028,'Athletics.GoldEdge')
    return b.data('西看台 · 明黄分节阶沿')


def _gallery(b, label, lo, hi):
    count, rear = 3, -58.
    _stand(b, label+'坐阶', _west, lo, hi, count, 7, .75, GOLD, ORANGE, 0, aisle_width=2)
    for i in range(count):
        for offset in (0,12):
            _place(_yellow_risers(), label+'金黄阶沿', 0,lo+22*i+offset)
    _deck(b, label+'平台', rect((-54.5+rear)/2, (lo+hi)/2, -54.5-rear, hi-lo),
          GALLERY, 'Stone.Pearl', bottom=-.015)
    for t in (lo, hi):
        _guard(b, label+'侧栏', (-54.5, t), (rear, t), GALLERY)
    y0 = lo
    span = (hi-lo)/count
    for i in range(count+1):
        mid = lo+span*(i+.5)
        y1 = hi if i == count else mid-1.11
        n = ceil((y1-y0)/7.5)
        length = (y1-y0)/n
        for j in range(n):
            _place(_gallery_rail(), label+'栏', -54.59, y0+j*length, GALLERY,
                   pi/2, (length/6, 1, 1))
        nav.barrier(label+'前栏', [xy(-54.59, t) for t in (y0, y1)], .049, GALLERY-.04, GALLERY+1.078)
        if i < count:
            _entry(b, label+'登台口'+str(i+1), (-54.59, mid-.99), (-54.59, mid+.99),
                   GALLERY, 7.5, False)
        y0 = mid+1.11
    for i in range(1, ceil((hi-lo)/2.75)):
        y = lo+2.75*i
        b.flat(rect((rear-54.5)/2, y, -54.5-rear, .016), GALLERY+.002, 'Paving.Joint')


def _west_stair(b, label, y):
    """后门平台与西廊相接。两侧栏与踏面共用坡脚，最上一级接齐馆内地坪。"""
    _deck(b, label+'后门坪', rect(-99.55, y, 6.50, 7.12), Z, 'Stone.Granite', bottom=-.024)
    _deck(b, label+'后门平台', rect(-95.15, y, 2.3, 3.50), GALLERY, 'Stone.Pearl', bottom=Z)
    faces = []
    end, run = -96.3, .33
    start = end-14*run
    for i in range(14):
        u, h = start+run*i, Z+(i+1)*STEP
        p = rect(u+run/2, y, run, 3.5)
        b.prism(p, Z, h, 'Stone.Pearl')
        b.flat(rect(u+.047, y, .052, 3.45), h+.002, 'Stone.Slate')
        faces.append([(*xy(*q), h) for q in p])
    nav.surface(label+'西门十四级', 'stand', faces)
    for s in (-1, 1):
        v = y+s*1.732
        for i in (0, 4, 8, 12, 14):
            x = start+run*i
            b.cyl(x, v, Z+i*STEP+.51, .033, 1.02, STEEL, 7)
        for z in (.66, 1.018):
            b.tube((start, v, Z+z), (end, v, GALLERY+z), .037, STEEL, 8)
        _rail(b, [(end, v), (-94., v)], GALLERY, 1.018, True)
        nav.barrier(label+'西门梯栏', [xy(start,v), xy(-94.,v)], .066, -.02, GALLERY+1.05)
    _entry(b, label+'西梯口', (end,y-1.64), (end,y+1.64), GALLERY, 7.5, False)


@lru_cache(None)
def _wood():
    """一段错缝漆木地板，横向近看有细板边，远看保持连贯反光。"""
    b = Mesh()
    tones = ('Athletics.Maple', 'Athletics.Oak', 'Athletics.Beech', 'Athletics.Oak')
    length = 61.6/6
    for j in range(54):
        x = (j+.5)*8.5/54
        t = 0.
        for i in range(5):
            u = min(length, (i+.21+((j*17)%13)/18)*length/4)
            tint = tones[(j*37+i*11+j//7+i*j)%4]
            b.flat(rect(x, (u+t)/2, 8.5/54-.0023, u-t-.0023), .003, tint)
            t = u
    return b.data('南馆 · 错缝漆木地板')


@lru_cache(None)
def _hoop():
    """室内移动式篮架。端线是局部 Y=0，篮心向场内退 1.575 m。"""
    b = Mesh()
    b.box(0, 1.18, .205, 1.24, 1.81, .34, 'Sign.Navy')
    b.box(0, 1.18, .396, 1.23, 1.795, .062, 'Metal.Frame')
    b.box(0, .645, 1.482, .235, .213, 2.25, 'Metal.White')
    b.box(0, .584, 1.26, .354, .332, 1.70, 'Door.Vermilion')
    b.beam((0,.638,2.482), (0,-.505,3.017), .194, .186, 'Metal.White')
    b.box(0,-.845,3.018, .185, .77, .186, 'Metal.White')
    for s in (-1, 1):
        b.cyl(s*.492, 1.883, .067, .067, .134, 'Metal.Black', 8)
        b.tube((s*.39,1.862,.417),(s*.078,.731,2.347), .039, 'Red.Grille', 7)
        b.tube((0,.103,2.847),(s*.764,-1.175,3.825), .021, STEEL, 7)
        b.box(.88*s, -1.21, 3.437, .045, .062, 1.071, 'Metal.White')
        b.box(.274*s, -1.25, 3.267, .041, .022, .451, 'Metal.White')
    b.patch([(-.88,-1.21,2.91),(.88,-1.21,2.91),(.88,-1.21,3.962),(-.88,-1.21,3.962)], GLASS)
    for h in (2.917, 3.948):
        b.box(0, -1.21, h, 1.805, .06, .051, 'Metal.White')
    for h in (3.062, 3.466):
        b.box(0, -1.25, h, .514, .022, .04, 'Metal.White')
    b.box(0, -1.296, 3.012, .19, .135, .09, 'Door.Vermilion')
    rim = ring(0, -1.575, .235, 24)
    for i, p in enumerate(rim):
        b.tube(pt(rim[i-1],3.04), pt(p,3.04), .012, 'Door.Vermilion', 6)
        if i % 2:
            continue
        for s in (-1, 1):
            q = rim[(i+s*3)%24]
            q = mix(q, (0,-1.575), .464)
            b.tube(pt(p,3.025), pt(q,2.628), .004, 'Athletics.Net', 4)
    return b.data('南馆 · 室内红垫移动篮架')


@lru_cache(None)
def _badminton():
    b = Mesh()
    for s in (-1, 1):
        for u in (2.59, 3.05):
            b.flat(rect(s*u, 0, .04, 13.4), .008, LINE)
        for v in (1.98, 5.94, 6.70):
            b.flat(rect(0, s*v, 6.14, .04), .009, LINE)
        b.flat(rect(0, s*4.34, .04, 4.72), .008, LINE)
        b.cyl(3.11*s, 0, .783, .029, 1.55, GOLD, 8)
        b.box(3.34*s, 0, .105, .445, .317, .19, 'Sign.Navy')
        b.tube((s*3.537,0,.183), (s*3.108,0,.578), .017, GOLD, 6)
        for i in (-1, 1):
            b.tube((3.532*s,.155*i,.081),(3.532*s,.195*i,.081),.075,'Metal.Black',8)
    # 垂网黑丝和白包边按 1.55 m 端点、1.524 m 网中线放样。
    def high(x):
        return 1.524+.026*(x/3.11)**2
    for j in range(8):
        a, c = 6.22*(j/8-.5), 6.22*((j+1)/8-.5)
        b.beam((a,0,high(a)),(c,0,high(c)),.027,.048,LINE)
        for i in range(12):
            z = .75-i*.061
            b.beam((a,0,high(a)-z), (c,0,high(c)-z), .004, .005, 'Metal.Black')
        for i in range(11):
            x = a+i*(c-a)/11
            b.box(x,0,high(x)-.385,.004,.004,.75,'Metal.Black')
    return b.data('南馆 · 羽毛球白线与便携网')


@lru_cache(None)
def _curtain(w):
    b = Mesh()
    def edge(t, k):
        u = k/24-.5
        return (u*w*(1-.235*sin(pi*t)), .084*sin(k*pi/2)+.058*cos(pi*t),
                .057+(GLASS_H-.077)*t+.035*(1-t)*cos(k))
    for i in range(24):
        for j in range(4):
            t, v = j/4, (j+1)/4
            b.patch([edge(t,i),edge(t,i+1),edge(v,i+1),edge(v,i)], 'Athletics.Curtain')
    return b.data('南馆 · 深青褶帘')


def _flag_wall(b):
    # f03 端墙国旗，局部 -Y 朝馆内。按 30 × 20 格定位五颗星。
    u, y, z = .101, 30.448, 6.837
    b.box(0, y, z, 30*u, .043, 20*u, 'Red.Silk')
    for x, h, r in ((5,5,3), (10,2,1), (12,4,1), (12,7,1), (10,9,1)):
        a = pi/2 if r == 3 else atan2(h-5, 5-x)
        points = [((x-15)*u, y-.024, z+(10-h)*u)]
        for j in range(10):
            radius = u*r*(.382 if j%2 else 1.)
            points.append((points[0][0]+radius*cos(a+j*pi/5), y-.024,
                           points[0][2]+radius*sin(a+j*pi/5)))
        for j in range(1, 11):
            b.patch([points[0],points[j],points[1+j%10]], 'Gold.Star')


@lru_cache(None)
def _bench():
    b = Mesh()
    b.box(0,0,.322, .19,3.518,.093,'Metal.Zinc')
    for s in (-1,1):
        b.box(0,s*1.25,.186,.091,.081,.36,'Metal.Frame')
        b.box(0,s*1.25,.046,.586,.093,.078,'Metal.Zinc')
    for j in range(6):
        y = (j-2.5)*.591
        b.box(0,y,.408,.456,.515,.106,'Sign.Navy')
        b.beam((-.202,y,.41),(-.297,y,.847),.515,.092,'Sign.Navy')
        b.box(-.291,y,.856,.074,.502,.045,STEEL)
    return b.data('南馆 · 六联候场座')


def _gym(b, y):
    _deck(b, '南馆综合球场', rect(HALL_X, y, 2*FLOOR_HALF, 61.6), GALLERY, 'Athletics.Oak')
    b.box(HALL_X, y, GALLERY/2, 34.54, 61.4, GALLERY-.017, 'Stone.Slate')
    for i in range(4):
        for j in range(6):
            _place(_wood(), '南馆 · 运动木地板', HALL_X-17+8.5*i, y-30.8+j*61.6/6, GALLERY)
    court = Mesh()
    # 28 × 15 篮球主场，三分线、罚球区、合理冲撞区和边线标记。
    _band(court, rect(0,0,15,28), rect(0,0,15.1,28.1), .009, LINE)
    _arc(court,0,0,1.78,0,2*pi,.05,.009,n=80)
    court.flat(rect(0,0,15.36,.05), .01, LINE)
    angle = atan2(sqrt(6.725**2-6.575**2), 6.575)
    side_length = 1.575+6.725*sin(angle)
    for s in (-1, 1):
        start = pi if s == 1 else 0.
        _arc(court,0,s*12.425,6.725,start+angle,start+pi-angle,.05,.009,n=96)
        _arc(court,0,s*12.425,1.275,start,start+pi,.05,.009)
        _arc(court,0,s*8.225,1.775,start,start+pi,.05,.009)
        court.flat(rect(0,s*8.225,4.9,.05), .009, LINE)
        for k in (-1,1):
            court.flat(rect(k*6.575,s*(14-side_length/2),.05,side_length), .009, LINE)
            court.flat(rect(k*2.425,s*11.1,.05,5.8), .009, LINE)
            for t in (1.75, 2.65, 3.95, 4.85):
                court.flat(rect(k*2.49,s*(14-t),.11,.05),.009,LINE)
            _place(_badminton(), '南馆 · 羽毛球场', HALL_X+7.4*k, y+s*22.34, GALLERY)
            _block('南馆羽毛球网', HALL_X+7.4*k, y+s*22.34, 6.25, .068,
                   GALLERY+.754, GALLERY+1.56)
            for side in (-1, 1):
                _block('南馆羽球网架', HALL_X+7.4*k+side*3.34, y+s*22.34, .539, .39,
                       GALLERY, GALLERY+.582)
                nav.disk('南馆羽球网柱', *xy(HALL_X+7.4*k+side*3.11,y+s*22.34),
                         .032, GALLERY, GALLERY+1.56)
        _place(_hoop(), '南馆 · 篮球架', HALL_X, y+s*14, GALLERY, 0 if s > 0 else pi)
        _block('南馆篮架配重', HALL_X, y+s*15.18, 1.24, 1.81, GALLERY, GALLERY+.43)
        _block('南馆篮架护垫', HALL_X, y+s*14.588, .36, .341, GALLERY+.42, GALLERY+2.58)
        _block('南馆篮架斜撑', HALL_X, y+s*15.292, .865, 1.203, GALLERY+.41, GALLERY+2.42)
        _block('南馆篮板及篮圈', HALL_X, y+s*12.5, 1.82, .692, GALLERY+2.618, GALLERY+3.982)
        # 两长墙分幅束帘，门口留净宽。候场椅面向内场。
        for t in (-12, -6, 0, 6, 12):
            for k in (-1, 1):
                v = y+t+k*2.295
                x = HALL_X+s*16.613
                _place(_curtain(.83), '南馆 · 长边窗帘', x, v, GALLERY, s*pi/2)
                _block('南馆长边褶帘', x, v, .302, .83, GALLERY, GALLERY+GLASS_H)
            if t and not (s==1 and t==12):
                _place(_bench(), '南馆 · 候场席', HALL_X+s*15.94, y+t, GALLERY, pi if s>0 else 0)
                _block('南馆候场席', HALL_X+s*15.94, y+t, .618, 3.525, GALLERY, GALLERY+.89)
        for t in (-12.375, -4.125, 4.125, 12.375):
            for k in (-1, 1):
                w = 2.97 if s == 1 and t == -4.125 else 1.12
                x, v = HALL_X+t+k*(3.819-w/2), y+s*30.23
                _place(_curtain(w), '南馆 · 端墙帘幕', x, v, GALLERY, 0 if s>0 else pi)
                _block('南馆端墙褶帘', x, v, w, .298, GALLERY, GALLERY+GLASS_H)
    _flag_wall(court)
    _place(court.data('南馆 · 篮球标线与国旗墙'), '南馆 · 篮球标线与国旗墙', HALL_X, y, GALLERY)


@lru_cache(None)
def _ladder():
    """按 f04–05 两弧形扶手垂入池壁，局部 +X 是干区。"""
    b = Mesh()
    for s in (-1, 1):
        v = s*.354
        b.cyl(.514,v,.027,.082,.054,STEEL,12)
        path = [(.514,v,0), (.514,v,.48)]
        path += [(.17+.344*cos(pi*j/12),v,.48+.28*sin(pi*j/12)) for j in range(1,13)]
        path += [(-.174,v,-1.521), (-.002,v,-1.521)]
        for p,q in zip(path,path[1:]):
            b.tube(p,q,.027,STEEL,8)
    for j in range(5):
        z = -.226-j*.296
        b.box(-.169,0,z,.116,.718,.053,STEEL)
        b.box(-.168,0,z+.032,.089,.646,.015,'Metal.Frame')
    return b.data('北馆 · 不锈钢下水梯')


@lru_cache(None)
def _grate():
    b = Mesh()
    b.box(0,0,.002,.191,2.0,.004,'Stone.Slate')
    for j in range(50):
        b.flat(rect(0,-.98+j*.04,.186,.029),.008,LINING)
    for u in (-.089,-.028,.028,.089):
        b.flat(rect(u,0,.009,2),.009,LINING)
    return b.data('北馆 · 溢水沟格栅')


def _pool(b, y):
    """四块实体岸台围出空池，无贯穿水下的通行面。池底在原地形之上。"""
    w, d = POOL_X, POOL_Y
    depth, grout = 1.92, 'Athletics.Grout'
    pool = Mesh()
    for s in (-1, 1):
        side = '西' if s < 0 else '东'
        end = '南' if s < 0 else '北'
        _deck(b, '北馆'+side+'池岸', rect(HALL_X+s*(FLOOR_HALF+w)/2, y, FLOOR_HALF-w, 61.6),
              GALLERY, 'Athletics.Deck')
        b.box(HALL_X+s*(17.27+w)/2, y, GALLERY/2, 17.27-w, 61.4, GALLERY-.017, 'Stone.Slate')
        _deck(b, '北馆'+end+'池岸', rect(HALL_X, y+s*(30.8+d)/2, 2*w, 30.8-d),
              GALLERY, 'Athletics.Deck', bottom=-.02)
        # 白色池岸大砖，蓝边与排水沟。白缝与池壁小砖在转角对齐。
        for j in range(1, 10):
            pool.flat(rect(s*(w+.75*j),0,.005,61.6),.001,'Stone.Pearl')
        for j in range(1, 8):
            pool.flat(rect(0,s*(d+.75*j),2*w,.005),.001,'Stone.Pearl')
        for j in range(-40,41):
            pool.flat(rect(s*(FLOOR_HALF+w)/2,j*.75,FLOOR_HALF-w,.006),.0015,'Stone.Pearl')
        for j in range(-14,15):
            pool.flat(rect(j*.75,s*(d+30.8)/2,.006,30.8-d),.0015,'Stone.Pearl')
        pool.flat(rect(s*(w+.161),0,.322,2*d),.003,'Athletics.Aqua')
        pool.flat(rect(0,s*(d+.161),2*w+.644,.322),.003,'Athletics.Aqua')
        for j in range(25):
            _place(_grate(), '北馆 · 纵沟', HALL_X+s*(w+.426), y-24+j*2, GALLERY+.002)
        for j in range(11):
            _place(_grate(), '北馆 · 横沟', HALL_X-10+j*2, y+s*(d+.426), GALLERY+.002, pi/2)
        for t in (-22., 0., 22.):
            _place(_ladder(), '北馆 · 下水梯', HALL_X+s*w, y+t, GALLERY, pi if s<0 else 0)
            _block('北馆下水梯',HALL_X+s*(w+.181),y+t,.835,.809,GALLERY-depth,GALLERY+.816)
        for x in (-8.45, 8.45):
            _guard(b, '北馆窗前栏', (HALL_X+s*16.369, y+x-6.22),
                   (HALL_X+s*16.369, y+x+6.22), GALLERY, True)
        # 釉面瓷砖、深蓝泳道端标和回水口沿四壁布置。
        x, v = s*(w-.006), s*(d-.006)
        _face(pool, (x,-d), (x,d), -depth, 0, 'Athletics.Aqua', (0,0))
        _face(pool, (-w,v), (w,v), -depth, 0, 'Athletics.Aqua', (0,0))
        for j in range(1,16):
            z = -j*depth/16
            _face(pool,(x-.003*s,-d),(x-.003*s,d),z-.003,z+.003,grout,(0,0))
            _face(pool,(-w,v-.003*s),(w,v-.003*s),z-.003,z+.003,grout,(0,0))
        for j in range(-99,100):
            t = j*.25
            _face(pool,(x-.004*s,t-.003),(x-.004*s,t+.003),-depth,0,grout,(0,0))
            pool.flat(rect(s*(w+.162),t,.326,.005),.005,'Stone.Marble')
        for j in range(-41,42):
            t = j*.25
            _face(pool,(t-.003,v-.004*s),(t+.003,v-.004*s),-depth,0,grout,(0,0))
            pool.flat(rect(t,s*(d+.162),.005,.326),.005,'Stone.Marble')
        for j in range(-4,5):
            pool.tube((x-s*.003,j*5.5,-1.61),(x-s*.034,j*5.5,-1.61),.055,LINING,10)
    pool.flat(rect(0,0,2*w,2*d),-depth,'Athletics.Tile')
    for j in range(-33,34):
        pool.flat(rect(j*.31,0,.006,2*d),-depth+.003,grout)
    for j in range(-82,83):
        pool.flat(rect(0,j*.30,2*w,.006),-depth+.004,grout)
    for j in range(8):
        x = (j-3.5)*2.5
        pool.flat(rect(x,0,.232,46),-depth+.008,'Athletics.Lane')
        for s in (-1, 1):
            pool.flat(rect(x,s*23,.993,.231),-depth+.009,'Athletics.Lane')
            pool.box(x,s*(d-.018),-depth/2,.218,.011,depth-.024,'Athletics.Lane')
            pool.box(x,s*(d-.024),-.936,.823,.011,.214,'Athletics.Lane')
    _place(pool.data('北馆 · 蓝釉池壁与八道池底'), '北馆 · 蓝砖泳池', HALL_X, y, GALLERY)
    # f04 为空池，按漫游要求保留可透见砖缝与 T 标的独立水面和整池阻挡。
    water = Mesh()
    water.flat(rect(0,0,2*w-.012,2*d-.012),-.21,'Athletics.Water')
    _place(water.data('北馆 · 透明池水'), '北馆 · 泳池水面', HALL_X, y, GALLERY)
    _block('北馆泳池水面', HALL_X, y, 2*w, 2*d, -.1, GALLERY+2.8)


def _hall(b, sign):
    y = sign*HALL_Y
    label = '南馆' if sign < 0 else '北馆'
    _place(_roof(), label+' · 折板屋架', HALL_X, y)
    for j in range(-5, 6):
        _place(_space_bay(), label+' · 网架采光跨', HALL_X, y+j*BAY, scale=(1,BAY/6,1))
        if j % 2:
            _place(_lights(), label+' · 双管悬灯', HALL_X, y+j*BAY)
    _gallery(b, label+'西看台', y-33, y+33)
    _west_stair(b, label, y)
    # 开窗带两端、立柱、玻璃门头和侧移门扇按实际截面阻挡。东、西门净宽均约 1.8 m。
    for side, direction in ((1, '东'), (-1, '西')):
        x = HALL_X+side*18
        name = label+direction
        _place(_longwall(side < 0), name+' · 尖齿折板墙', x, y, a=side*pi/2)
        g = x-side*.645
        # 窗下台基在东侧通廊、后门平台补实门槛，西外墙其余区段仅保留窗台压顶。
        _deck(b, name+'门前石带', rect(x-side*SILL/2, y, SILL, 30 if side > 0 else 3.5),
              GALLERY, 'Stone.Pearl')
        _block(name+'窗下台基', x-side*.394, y, .776, 30, -.1, GALLERY-.008)
        for s in (-1, 1):
            outline = [xy(x-side*(.355 if i%2 == 0 else .032), y+s*(15+i*1.5))
                       for i in range(13)]
            outline += [xy(x-side*1.04, y+s*t) for t in (33, 15)]
            nav.poly(name+'折墙', outline, -.1, 15.78)
            _block(name+'落地玻璃', g, y+s*(15+JAMB)/2, .19, 15-JAMB, -.1, EAVE)
            _block(name+'门拉手', x-.626*side, y+s*(JAMB+.065), .34, .139,
                   GALLERY+.69, GALLERY+1.65)
        for t in range(-27, 28, 6):
            _block(name+'钢网架柱', x-.855*side, y+t, .839, .594, -.1, 12.87)
        _block(name+'通长窗楣', g, y, .8, 30, EAVE-.25, 15.78)
        _block(name+'门头', g, y, .42, JAMB*2, GALLERY+DOOR_H-.046, EAVE)
        _entry(b, name+'玻璃门', (g,y-.907), (g,y+.907), GALLERY, DOOR_H-.046, False)
    for k, direction in [(-1, '南'), (1, '北')]:
        wall = y+k*33
        name = label+direction+'廊'
        inner = k == -sign
        south = sign == k == -1
        _place(_endwall(sign if inner else 0, south), name+(' · 浅墙高窗' if south else ' · 赭褐折板玻璃柱廊'),
               HALL_X, wall, a=pi if k == 1 else 0)
        _deck(b, name+'地面', rect(HALL_X, wall-1.1*k, 32.95, 2.2), Z, 'Paving.Ground', bottom=-.02)
        if inner:
            # 台基与窗分开，保留底层柱廊的止步面。上层通行只在门框间放开。
            v = sign*PORTAL
            _block(name+'窗下台基', HALL_X, v, 33.58, .32, hi=GALLERY-.025)
            for a,c in ((HALL_X-16.79,LINK_X-1.52),(LINK_X+1.52,HALL_X+16.79)):
                _block(name+'门侧玻璃', (a+c)/2,v,c-a,.39,GALLERY-.025,EAVE)
            _block(name+'通道门头', LINK_X,v,3.04,.27,GALLERY+2.72,EAVE)
            _entry(b, label+'室内通道门',(LINK_X-1.52,v),(LINK_X+1.52,v),GALLERY,2.72,False)
        else:
            _block(name+'窗与台基', HALL_X, wall-2.2*k, 33.58, .32, hi=EAVE)
        _block(name+'上部折墙',HALL_X,wall-1.176*k,35.916,2.336,EAVE-.245,15.78)
        for s in (-1, 1):
            _block(name+'端墙', HALL_X+17.237*s, wall-1.1*k, 1.526, 2.2, hi=EAVE)
        for x in PILLARS:
            _block(name+'柱础', x+HALL_X, wall-.476*k, .748, .748, hi=EAVE)
            _block(name+'窗柱', x+HALL_X, wall-2.2*k, .546, .665, hi=13.41)
        for i in range(4):
            x = HALL_X-12.375+i*8.25
            b.flat(rect(x, wall-.11*k, 7.485, .164), Z+.005, 'Stone.Slate')
            for j in (-1, 1):
                b.flat(rect(x+j*1.39, wall-k*1.11, .019, 2.095), Z+.004, 'Paving.Joint')
            p, q = (x-3.746, wall-.476*k), (x+3.746, wall-.476*k)
            clear = EAVE-.31
            if inner and x == LINK_X:
                # 柱间托梁下缘作为首层净空，漫游端的门楣厚度不穿上层缓坡。
                clear = _link_level(abs(p[1]))-SLAB-Z-.080
                b.box(x,p[1],Z+clear+.04,7.50,.18,.080,'Metal.Frame')
                _block(name+'连廊托梁',x,p[1],7.50,.18,Z+clear,Z+clear+.080)
            if inner and i == 3:
                # 最东跨靠满宽梯，柱廊仍可从西侧进入。
                continue
            if inner and x == LINK_X:
                q = (LINK_X+LINK_HALF-.1, q[1])
            _entry(b, name+str(i+1)+'跨', p, q, Z, clear, False)
    if sign < 0:
        _gym(b, y)
    else:
        _pool(b, y)


def _forecourt():
    from foliage import shade_tree
    b = Mesh()
    # 西边的短跑区与门前铺地。各分块只在跑道垫层下压接，避免切入外部道路。
    _deck(b, '西看台前沿', rect((-WEST-R)/2, 0, WEST-R, 2*H),
          Z-.008, 'Athletics.Apron', 'track', -.025)
    _deck(b, '体育馆西廊', rect(-95.15, 0, 2.30, 170), Z, 'Paving.Ground', bottom=-.02)
    _deck(b, '主席台西门厅', rect(-92.5, 0, 3, 28), Z, 'Stone.Pearl', bottom=-.02)
    for s, name in ((-1, '南'), (1, '北')):
        x, y = _west_exit(s)
        d = abs(y)-H
        _deck(b, '短跑区'+name+'收口', rect((x-WEST)/2, s*(H+d/2), WEST+x, d),
              Z-.008, 'Athletics.Apron', 'track', -.02)
        w = WEST+x
        _deck(b, '场外'+name+'侧门坪', rect(-WEST+w*.5, (y+s*86.85)/2, w, 86.85-abs(y)),
              Z, 'Paving.Ground', bottom=-.025)
        _deck(b, name+'馆外廊前坪', rect(-72.775, 85.925*s, 47.05, 1.85),
              Z, 'Paving.Ground', bottom=-.025)
        # 西侧门厅至室内通道下方止，东半幅已由梯体占满。
        end = LINK_X+LINK_HALF
        mid = (end-94)/2
        _deck(b, '主席台'+name+'通道', rect(mid,16.5*s,end+94,5),
              Z, 'Stone.Pearl', bottom=-.025)
        for j in range(15):
            xx = -93.68+3.02*j
            if xx < end:
                b.flat(rect(xx, 16.5*s, .021, 5), Z+.003, 'Paving.Joint')
            b.flat(rect(xx, 85.943*s, .023, 1.787), Z+.003, 'Paving.Joint')
        for j in (-1, 1):
            b.flat(rect(mid,16.5*s+j*2.11,end+94,.185), Z+.004, 'Stone.Slate')
        _entry(b,'主席台'+name+'西口',(-92.8,s*14.09),(-92.8,s*18.91),Z,9.68,False)
        # U02、A40 端墙前的支撑小乔木；只做本组团的树池。
        for i in range(5):
            x0, y0 = -92.0+i*8., s*86.21
            b.box(x0, y0, .098, 1.238, 1.044, .18, 'Stone.Granite')
            b.box(x0, y0, .194, 1.002, .804, .032, 'Grass.Shade')
            _place(shade_tree(1), name+'馆庭树', x0, y0, .195, i*2.39, (.72, .72, .82+.05*(i % 3)))
            for j in range(3):
                a = j*2*pi/3
                b.tube((x0+.465*cos(a), y0+.351*sin(a), .209),
                       (x0+.1*cos(a), y0+.1*sin(a), 1.65), .032, 'Wood.Cedar', 6)
            _block(name+'馆树池', x0, y0, 1.238, 1.044, hi=2.06)
    _link(b, '场馆 · 外廊与集散铺地')


@lru_cache(None)
def _truss():
    """主席台悬臂变截面钢桁架，根部在播音室和后柱上。"""
    b = Mesh()
    stations = [-91., -85., -79., -73., -67., -64., -61., -58., -55., -52., -49.]
    def top(x):
        return 12.49+(x+91)*.022
    def bottom(x):
        return top(x)-max(.38, 2.30-abs(x+64)*.117)
    for i, x in enumerate(stations):
        a, c = bottom(x), top(x)
        b.box(x, 0, (a+c)/2, .129, .173, c-a, 'Metal.Zinc')
        if i:
            p = stations[i-1]
            for z in (bottom, top):
                b.beam((p, 0, z(p)), (x, 0, z(x)), .264, .204, 'Athletics.Canopy')
            b.beam((p, 0, top(p) if i % 2 else bottom(p)), (x, 0, a if i % 2 else c), .11, .133, 'Metal.Zinc')
    # 前柱改由两端边桁架承托，净空让给屏顶贯通通廊。
    b.box(-89.65,0,10.164,.432,.383,4.58,'Stone.Slate')
    for x in (-52.91, -51.61):
        b.box(x, 0, (12.12+bottom(x))/2, .049, .054, bottom(x)-12.12, STEEL)
    b.box(-52.26, 0, 12.046, 2.03, .288, .182, 'Metal.Frame')
    b.box(-52.26, 0, 11.939, 1.84, .244, .049, 'Light.Cornice')
    return b.data('主席台 · 悬臂桁架')


@lru_cache(None)
def _chairs():
    """一排四席，曲面压模椅背和下翻座沿。前方 +X。"""
    b = Mesh()
    for i in range(4):
        y = (i-1.5)*.61
        b.box(-.04, y, .068, .265, .316, .09, 'Metal.Frame')
        b.box(-.04, y, .25, .082, .106, .408, 'Metal.Zinc')
        profile = [(.25, .389), (.243, .456), (.144, .479), (-.14, .453),
                   (-.205, .535), (-.234, .883), (-.279, .924), (-.305, .902),
                   (-.273, .452), (-.196, .405), (.126, .413)]
        def border(sign):
            return [(x, y+sign*(.248-.04*max(0, z-.51)), z) for x, z in profile]
        b.loft(border(1), border(-1), 'Athletics.Chair')
        b.box(-.26, y, .81, .035, .151, .045, 'Metal.White')
    return b.data('主席台 · 赤红四联座')


@lru_cache(None)
def _press_front():
    b = Mesh()
    for j in range(7):
        x = -12+j*4
        pane(b, x, .465, 3.801, 3.752, 3.232, 3, 'Glass.Curtain' if j in (2, 3, 4) else 'Glass.Span',
             transom=.753, th=.077, split=False)
        b.box(x, .117, 3.716, 3.922, .293, .146, 'Metal.Aluminium')
        b.box(x, .176, 7.146, 3.856, .395, .207, 'Athletics.Canopy')
        for k in range(4):
            b.box(x, .04, 7.284+.122*k, 3.856, .153, .065, 'Metal.Zinc')
    for j in range(8):
        x = -13.862+j*27.724/7
        b.box(x, .285, 5.619, .269, .578, 4.426, 'Stone.Slate')
        b.box(x, .043, 5.626, .113, .213, 4.43, 'Metal.Aluminium')
    return b.data('主席台 · 播音室窗墙')


@lru_cache(None)
def _press_back():
    b = Mesh()
    for i in range(5):
        x = (i-2)*5.46
        b.box(x, .372, .201, 5.45, .524, .41, 'Stone.Slate')
        if i == 2:
            _doors(b, x, .357, Z+.01, 3.17, 3.75)
            for s in (-1, 1):
                b.box(x+2.156*s, .331, 1.925, 1.102, .516, 3.793, 'Wall.Light')
        else:
            pane(b, x, .357, .42, 5.208, 3.392, 5, 'Glass.Span', split=True)
        b.box(x, .337, 4.226, 5.438, .654, .842, 'Wall.Light')
        pane(b, x, .352, 4.686, 5.203, 2.519, 5, 'Glass.Window')
        b.box(x, .397, 7.582, 5.45, .721, .766, 'Wall.Honey')
    for j in range(6):
        x = (j-2.5)*5.46
        b.box(x, .261, 4.02, .252, .488, 8.05, 'Stone.Granite')
        b.box(x, .052, 4.04, .169, .104, 7.92, 'Metal.Aluminium')
    b.box(0, -.619, 4.186, 7.75, 1.631, .136, 'Athletics.Canopy')
    b.box(0, -.894, 4.089, 5.813, .11, .068, 'Light.Cornice')
    return b.data('主席台 · 西入口门廊')


@lru_cache(None)
def _press_side(n):
    b = Mesh()
    b.box(0, .316, 4.013, 3*n, .612, 8.026, 'Wall.Light')
    b.box(0, .142, .284, 3*n, .271, .577, 'Stone.Slate')
    b.box(0, .134, 4.133, 3*n, .274, .346, 'Wall.Honey')
    for i in range(n):
        x = (i-(n-1)/2)*3
        for z in (1.025, 4.756):
            pane(b, x, -.064, z, 2.602, 2.45, 3, 'Glass.Span', th=.064)
            b.box(x, -.147, z+2.504, 2.824, .365, .117, 'Stone.Pearl')
            for s in (-1, 1):
                b.box(x+1.383*s, -.107, z+1.223, .154, .272, 2.647, 'Wall.Honey')
        b.box(x, -.15, 7.875, 2.356, .134, .086, 'Light.Cornice')
    return b.data('主席台 · 两翼窗格')


def _link_level(t):
    return LINK_Z-(LINK_Z-GALLERY)*max(0,t-SLOPE_END)/(PORTAL-SLOPE_END)


def _passage(b):
    """两端门、廊板和门下净空取自同一组折点。首层西侧可入柱廊。"""
    west,east = LINK_X-LINK_HALF, LINK_X+LINK_HALF
    def slab(name, points):
        lower = [(x,y,z-SLAB) for x,y,z in points]
        b.loft(lower,points,'Tile.Ivory')
        nav.upper_surface(name,'corridor',[[(*xy(x,y),z) for x,y,z in points]])
        # 底板按坡度分段登记，顶部略退以免圆柱贴着斜面被自身阻挡。
        for j in range(6):
            edge = [mix(a,c,t) for t in (j/6,(j+1)/6)
                    for a,c in ((points[0],points[3]),(points[1],points[2]))]
            nav.poly(name+'底板',[xy(*edge[i][:2]) for i in (0,1,3,2)],
                     min(p[2] for p in edge)-SLAB, min(p[2] for p in edge)-.04)
    # 室内主廊挑空，东西墙分开建模。上下层在同一投影独立通行。
    b.prism(rect(LINK_X,0,2*LINK_HALF,SLOPE_END*2),LINK_Z-SLAB,LINK_Z,'Tile.Ivory')
    nav.upper_deck('两馆室内通道','corridor',
                   [xy(*p) for p in rect(LINK_X,0,2*LINK_HALF,SLOPE_END*2)],LINK_Z)
    _block('两馆室内通道底板',LINK_X,0,2*LINK_HALF,SLOPE_END*2,LINK_Z-SLAB,LINK_Z-.04)
    _block('主席台廊下台基',LINK_X,0,2*LINK_HALF,28,-.1,LINK_Z-SLAB)
    b.box(LINK_X,0,(LINK_Z-SLAB)/2,2*LINK_HALF,28,LINK_Z-SLAB,'Stone.Slate')
    b.box(LINK_X,0,LINK_H+.09,2*LINK_HALF,PORTAL*2,.18,LINING)
    _block('两馆室内通道顶板',LINK_X,0,2*LINK_HALF,PORTAL*2,LINK_H,6.14)
    for x,span,side in ((west,28,1),(east,28,-1)):
        b.box(x+side*.02,0,4.27,.04,span,3.4,LINING)
        b.box(x+side*.039,0,LINK_Z+.088,.05,span,.176,'Stone.Slate')
        for j in range(-int(span/4)+1,int(span/4)):
            b.box(x+side*.045,j*2,4.26,.012,.014,3.32,'Paving.Joint')
        for dz in (.83,1.025):
            b.tube((x+side*.09,-span/2,LINK_Z+dz),(x+side*.09,span/2,LINK_Z+dz),
                   .029,'Steel.Brushed',8)
        _block('室内通道扶手墙',x+side*.06,0,.12,span,LINK_Z,LINK_H)
    for j in range(-6,7):
        b.box(LINK_X,j*3.2,LINK_H-.039,1.75,.23,.078,'Metal.Frame')
        b.box(LINK_X,j*3.2,LINK_H-.086,1.68,.178,.019,'Light.Room')
    for s,label in ((-1,'南'),(1,'北')):
        a,c = sorted((s*SLOPE_END,s*PORTAL))
        slab(label+'馆门前缓坡',[(x,t,_link_level(abs(t))) for x,t in
                              ((west,a),(east,a),(east,c),(west,c))])
        # 过街跨两侧通透，下方从运动场可看见室内。框与玻璃均停在馆门处。
        for x in (west,east):
            v = s*(PORTAL+14)/2
            _block(label+'馆连廊玻璃侧墙',x,v,.19,PORTAL-14,GALLERY-.04,LINK_H)
            for j in range(5):
                y = s*(14+j*1.8)
                floor = _link_level(abs(y))
                b.box(x,y,(floor+LINK_H)/2,.127,.094,LINK_H-floor,'Metal.Frame')
                if j:
                    last = s*(14+(j-1)*1.8)
                    z = _link_level(abs(last))
                    b.patch([(x,last,z),(x,y,floor),(x,y,LINK_H),(x,last,LINK_H)],GLASS)
                    for h,d in ((.025,.18),(1.04,.065),(2.76,.042)):
                        b.beam((x,last,z+h),(x,y,floor+h),.124,d,STEEL)
    # 通道必须带起层；同投影下为主席台南北地面通道。
    through = [xy(*p) for p in ((HALL_X,-HALL_Y),(-62.6,-HALL_Y),(-62.6,-24.8),
               (LINK_X,-24.8),(LINK_X,24.8),(-62.6,24.8),(-62.6,HALL_Y))]
    nav.upper_routes({'南馆至北馆室内通道':through,'北馆至南馆室内通道':through[::-1]},GALLERY)
    nav.teleport('两馆室内通道',(*xy(LINK_X,8.5),LINK_Z),(*xy(LINK_X,25),GALLERY+1.35))


@lru_cache(None)
def _white_fold():
    """实拍十个三角开口，前缘透空，后退 1.15 m 才起白色折板。"""
    b = Mesh()
    def z(x):
        return 12.49+(x+91)*.022+.384
    def p(x, t):
        return (x, t, z(x)+.917*(1-abs(t)/1.894))
    # 后部白色压型板，前四跨换为单层透光板，外沿一跨不铺板。
    stations = (-64.6,-60.86,-57.12,-53.38,-49.64,-48.48)
    for side in (-1, 1):
        e = 1.894*side
        plate = [p(-93.69,0),p(stations[0],0),p(stations[0],e),p(-93.69,e)]
        if side < 0:
            plate.reverse()
        b.loft([(x,y,h-.094) for x,y,h in plate], plate, 'Athletics.Canopy')
        for x in (-93.68,-89.62,-84,-79,-74,-69,*stations):
            b.beam(p(x,0),p(x,e),.106,.122,'Metal.White')
        for x,u in zip(stations, stations[1:-1]):
            panel = [p(x,0),p(u,0),p(u,e),p(x,e)]
            b.patch(panel if side>0 else panel[::-1],'Athletics.Skylight')
        b.beam(p(-93.64,e/2),p(-48.48,e/2),.065,.078,'Metal.White')
    # 四角上弦汇于错半格的球节点，下弦纵横相连，十齿共用同一份几何。
    prev = None
    for x,u in zip(stations,stations[1:]):
        m = (x+u)/2
        node = (m,0,z(m)-(.95 if u < -49 else .47))
        b.ball(*node,.158,'Metal.White',8,5)
        b.tube(node,(m,0,z(m)+.915),.047,'Metal.White',7)
        b.tube((m,-1.894,node[2]),(m,1.894,node[2]),.073,'Metal.White',8)
        for v in (x,u):
            for edge in (-1.894,1.894):
                b.tube(node,p(v,edge),.059,'Metal.White',8)
        if prev:
            b.tube(prev,node,.076,'Metal.White',8)
        prev = node
    for t in (-1.894,0):
        b.beam(p(-93.69,t),p(-48.48,t),.143,.175,'Metal.White')
    for x in (-48.48,-49.64,-93.69):
        b.box(x,0,z(x)-.046,.181,3.798,.183,'Metal.White')
    b.beam((-48.48,-1.894,z(-48.48)-.135),(-60,-1.894,z(-60)-1.077),
           .078,.162,'Metal.Zinc')
    return b.data('主席台 · 白色空间网架与折面采光跨')


def _canopy():
    b = Mesh()
    for i in range(7):
        _place(_truss(), '挑棚钢桁架', 0, (i-3)*4.5)
    for side in (-1,1):
        # 支点收回屏后墙内，避开两跑满宽踏面。
        b.box(-64.6,side*14.7,5.63,.55,.32,11.26,'Metal.White')
        _block('挑棚边柱',-64.6,side*14.7,.55,.32,-.01,11.26)
        b.beam((-64.6,side*14.7,10.83),(-57.96,side*14.7,11.73),.295,.314,STEEL)
    b.box(-64.6,0,10.93,.45,30.0,.45,'Metal.White')
    for j in range(10):
        _place(_white_fold(), '主席台 · 白色波浪挑檐', 0, (j-4.5)*3.788)
    def z(x):
        return 12.49+(x+91)*.022
    for x in (-92.75, -89.65, -84., -79., -74., -69., -64.6, -60., -55., -50.17):
        b.box(x, 0, z(x)+.205, .161, 37.896, .201, 'Metal.Zinc')
    b.box(-60., 0, z(-60)-.693, .183, 37.876, .168, STEEL)
    for i in range(7):
        b.box(-60., (i-3)*4.5, z(-60)-.34, .124, .143, .706, STEEL)
    for y in (-18.87, -14.26, 0., 14.26, 18.87):
        b.beam((-93.64,y,z(-93.64)), (-48.48,y,z(-48.48)), .178,.463, 'Metal.White')
    for x in (-93.645,-48.537):
        b.box(x, 0, z(x)+.009, .204, 37.93, .425, 'Athletics.Canopy')
        b.box(x, 0, z(x)-.213, .219, 37.93, .062, 'Metal.Zinc')
        b.box(x, 0, z(x)-.261, .082, 37.59, .042, 'Light.Cornice')
    _link(b, '主席台 · 横梁与挑檐灯')


@lru_cache(None)
def _rig_tower():
    """主席台临场的四弦管灯光架，方格间设交错斜撑。"""
    b = Mesh()
    corners = rect(0,0,.477,.477)
    b.box(0,0,.061,.75,.75,.122,'Metal.Frame')
    for i,p in enumerate(corners):
        q = corners[i-1]
        b.cyl(*p,4.14,.043,8.27,STEEL,7)
        for j in range(13):
            z = .131+j*.631
            b.beam(pt(p,z),pt(q,z),.04,.04,STEEL)
            b.beam(pt(p,z),pt(q,z+.631),.039,.039,STEEL)
    return b.data('主席台 · 灯架塔柱')


@lru_cache(None)
def _rig_bay():
    b = Mesh()
    for s in (-1, 1):
        x = s*.239
        for z in (0, .591):
            b.tube((x,0,z), (x,2.24,z), .039, STEEL, 7)
            b.beam((-.239,0,z),(.239,0,z),.042,.046,STEEL)
        for j in range(6):
            u,v = j*2.24/6,(j+1)*2.24/6
            b.beam((x,u,.591*(j%2)),(x,v,.591*(1-j%2)),.043,.043,STEEL)
        b.box(x,0,.295,.048,.048,.59,STEEL)
        # 短轭和筒灯沿桁架下弦吊装，镜片朝台口下斜。
        u = 1.12+s*.56
        b.box(.149,u,-.154,.089,.211,.294,'Metal.Black')
        b.tube((.048,u,-.252),(.338,u,-.524),.148,'Metal.Black',9,.171)
        b.tube((.338,u,-.524),(.347,u,-.532),.138,'Light.Cornice',9)
    return b.data('主席台 · 灯架斜腹杆与成对筒灯')


def _stage(b):
    """6703 主屏及左侧双柱小屏均为熄屏，前景演出桁架独立于后面大挑棚。"""
    for side in (-1,1):
        b.box(-58.32,side*RIG,(STAGE+GALLERY)/2,.75,.75,GALLERY-STAGE,'Stone.Granite')
        _place(_rig_tower(), '主席台 · 银色灯架', -58.32, side*RIG, GALLERY)
        _block('主席台灯架底座', -58.32, side*RIG, .75,.75,STAGE,GALLERY+.122)
        _block('主席台灯架柱', -58.32, side*RIG, .57,.57,GALLERY+.122,GALLERY+8.32)
        for i in range(4):
            b.box(-58.32+.042*i,side*(RIG-.776),9.61-i*.395,.479,.628,.371,'Metal.Black')
            b.box(-58.071+.042*i,side*(RIG-.776),9.61-i*.395,.038,.594,.325,'Metal.Iron')
        b.box(-58.32,side*(RIG-.776),9.875,.16,.16,.251,'Metal.Frame')
        b.box(-61.17,side*RIG,10.089,5.66,.21,.18,STEEL)
    bay = 2*RIG/13
    for j in range(13):
        _place(_rig_bay(), '主席台 · 舞台灯光桁架', -58.32, j*bay-RIG, GALLERY+7.73,
               scale=(1,bay/2.24,1))
    screen = Mesh()
    screen.box(-63.952,0,5.58,.208,STAGE_W,5.55,'Metal.Frame')
    screen.box(-63.822,0,5.68,.135,STAGE_W,5.112,'Metal.Iron')
    screen.box(-63.746,0,5.68,.026,STAGE_W,4.98,'Athletics.LED')
    screen.box(-63.91,0,3.04,.361,STAGE_W,.172,'Metal.White')
    _link(screen, '主席台 · 黑底LED主屏')
    _block('主席台LED主屏',-63.91,0,.37,STAGE_W,2.79,8.33)
    side = Mesh()
    for y in (-27.26,-22.74):
        side.box(-57.18,y,GALLERY+1.203,.265,.266,2.406,'Metal.White')
        side.box(-57.18,y,GALLERY+.09,.46,.462,.18,'Metal.Zinc')
        _block('主席台小屏柱脚',-57.18,y,.46,.462,GALLERY,GALLERY+.18)
        _block('主席台小屏立柱',-57.18,y,.265,.266,GALLERY+.18,GALLERY+2.406)
    side.box(-57.18,-25,6.654,.43,7.284,4.732,'Metal.Frame')
    side.box(-56.96,-25,6.654,.127,7.342,4.773,'Metal.Aluminium')
    side.box(-56.882,-25,6.654,.051,7.159,4.578,'Athletics.LED')
    _link(side, '主席台 · 左立柱LED小屏')
    _block('主席台LED小屏',-57.123,-25,.568,7.35,4.26,9.047)


def _flight(b,name,axis,width,base,run,count=14,landing=0,open_side=0):
    """直跑各段用同一放样。axis(纵距,横距) 返回跑道局部坐标。"""
    length,top = count*run,base+count*STEP
    half = width/2
    def outline(u,v,w=half):
        return [axis(u,-w),axis(v,-w),axis(v,w),axis(u,w)]
    faces = []
    for i in range(count):
        u,z = run*i,base+(i+1)*STEP
        p = outline(u,u+run)
        # 最后一跑跨过室内通道顶板，其他各跑实砌落地。
        low = z-.39 if min(x for x,_ in p)<LINK_X+LINK_HALF else -.015
        b.prism(p,low,z,'Stone.Pearl')
        faces.append([(*xy(*q),z) for q in p])
        if base>=GALLERY:
            # 半径 .34 的圆柱会提前扫到上两级，梯底碰撞只占承板的下缘。
            nav.poly(name+'梯板',[xy(*q) for q in p],low,z-.32)
        for d in (.045,.082):
            b.flat(outline(u+d,u+d+.018,half-.11),z+.002,'Stone.Basalt')
        for j in range(1,round(width/.67)):
            v = width*(j/round(width/.67)-.5)
            b.beam(pt(axis(u,v),z+.001),pt(axis(u+run,v),z+.001),.006,.002,'Paving.Joint')
    if landing:
        p = outline(length,length+landing)
        b.prism(p,-.015,top,'Stone.Pearl')
        if base>=GALLERY:
            nav.poly(name+'休息板',[xy(*q) for q in p],-.015,top-.18)
        faces.append([(*xy(*q),top) for q in p])
    (nav.surface if base<GALLERY else nav.upper_surface)(name,'stairs',faces)
    edge = half-.10
    for side in (-1,1):
        v = side*edge
        stops = [*range(0,count,2),count]
        a,c,d = axis(0,v),axis(length,v),axis(length+landing,v)
        _square_rail(b,a,c,base,top,1.066)
        if landing and side != open_side:
            _square_rail(b,c,d,top,top,1.066,False)
        for i,j in zip(stops,stops[1:]):
            nav.barrier(name+'扶手',[xy(*axis(k*run,v)) for k in (i,j)],.064,
                        base+i*STEP-.04,base+j*STEP+1.11)
        if landing and side != open_side:
            nav.barrier(name+'平台栏',[xy(*c),xy(*d)],.064,top-.05,top+1.11)
    for tag,u,z in [('梯脚',-.19,base if base>Z else Z-.008),('梯顶',length+.19,top)]:
        if z == STAGE:  # 中途平台单独登记侧向开口
            continue
        _entry(b,name+tag,axis(u,-edge+.064),axis(u,edge-.064),z,2.55,False)


def _balustrade(b,name,p,q):
    """图 09 的不锈钢竖杆和连续圆扶手，栏杆只拦截二层。"""
    z = BALCONY
    for h,r in ((.09,.022),(1.09,.038)):
        b.tube(pt(p,z+h),pt(q,z+h),r,'Steel.Brushed',9)
    n = ceil(dist(p,q)/.121)
    for i in range(n+1):
        post = i%10==0 or i==n
        b.cyl(*mix(p,q,i/n),z+.545,.026 if post else .014,1.09,'Steel.Brushed',7)
    nav.barrier(name,[xy(*p),xy(*q)],.052,z-.04,z+1.14)


def _upper_gallery(b):
    """图 09 屏顶横廊只接双梯，端部封栏。"""
    def floor(name,x0,x1,y0,y1):
        p = rect((x0+x1)/2,(y0+y1)/2,x1-x0,abs(y1-y0))
        b.prism(p,BALCONY-.218,BALCONY,'Stone.Pearl')
        nav.upper_deck(name,'corridor',[xy(*q) for q in p],BALCONY)
        nav.poly(name+'楼板',[xy(*q) for q in p],BALCONY-.218,BALCONY-.18)
    # 通行主带为整板。用长边贯通两翼，避免旋转和 5 位舍入后在丁字缝漏到下层。
    floor('舞台二层南北通廊',-74,-71.9,-19,19)
    floor('LED正上方二层横廊',-71.9,-63.49,-STAGE_W/2,STAGE_W/2)
    _balustrade(b,'LED正上方不锈钢竖栏',(-63.55,-STAGE_W/2),(-63.55,STAGE_W/2))
    _balustrade(b,'屏顶后栏',(-74,-19),(-74,19))
    for s,label in ((-1,'南'),(1,'北')):
        _balustrade(b,label+'梯井内侧',(-71.9,s*STAGE_W/2),(-63.55,s*STAGE_W/2))
        _balustrade(b,label+'梯顶端栏',(-74,s*18.9),(-71.9,s*18.9))
    crossing = [xy(x,y) for x,y in ((-73,-WING),(-73,-13),(-65,-13),
                                    (-65,13),(-73,13),(-73,WING))]
    nav.upper_routes({'南梯二层经LED上方至北梯二层':crossing,
                      '北梯二层经LED上方至南梯二层':crossing[::-1]},BALCONY)
    nav.teleport('LED上方二层通廊',(*xy(-65,-7),BALCONY),(*xy(-63.6,8),BALCONY+1.30))


def _stage_steps(b):
    # 整板台面直抵屏墙。台唇嵌浅色收边、前脸分缝，保留无栏的表演前沿。
    _deck(b,'主席台表演大舞台',rect(-(64+WEST)/2,0,64-WEST,STAGE_W),
          STAGE,'Stone.Pearl',bottom=-.025)
    _block('舞台台基',-(64+WEST)/2,0,64-WEST,STAGE_W,-.1,STAGE-.025)
    b.box(-WEST,0,STAGE/2,.04,STAGE_W,STAGE-.08,'Stone.Granite')
    b.box(-WEST,0,STAGE-.045,.09,STAGE_W,.09,'Paving.Edge')
    b.flat(rect(-WEST-.13,0,.055,STAGE_W-.02),STAGE+.002,'Athletics.GoldEdge')
    for j in range(-14,15):
        b.box(-WEST+.021,j,STAGE/2,.006,.012,STAGE-.14,'Paving.Joint')
    b.box(-63.9,0,(2.81+STAGE)/2,.21,STAGE_W,2.81-STAGE,'Stone.Granite')
    _block('主屏下墙',-63.9,0,.21,STAGE_W,STAGE,2.81)
    for i,side in enumerate((-1,1)):
        name = '舞台'+('南' if side<0 else '北')+'宽梯'
        y = side*WING
        # 两段各七级，1.50 m 平台内侧开口，外侧栏杆连续。
        _flight(b,name+'下段',lambda u,v:(-WEST-u,y+v),STAIR_W,Z,.30,
                count=7,landing=1.50,open_side=-side)
        _entry(b,'主席台登台口'+str(i+1),(SIDE_X-.75,side*STAGE_W/2),(SIDE_X+.75,side*STAGE_W/2),
               STAGE,7.5,False)
        _flight(b,name+'接看台段',lambda u,v:(SIDE_X-.75-u,y+v),STAIR_W,STAGE,.30,
                count=7,landing=1.35)
        for j in range(3):
            _flight(b,name+'上跑'+str(j+1),lambda u,v:(-56.3-5.7*j-u,y+v),
                    STAIR_W,GALLERY+j*14*STEP,.30,landing=1.5 if j<2 else 0)
        # 第八级起悬挑跨过馆间通道。墙端填实至该级板底，止于通道外侧。
        east = LINK_X+LINK_HALF
        edge = -67.7-7*.30
        soffit = BALCONY-6*STEP-.39
        b.box((east+edge)/2,y,soffit/2,edge-east,STAIR_W,soffit,'Stone.Slate')
        _block('主席台梯下墙',(east+edge)/2,y,edge-east,STAIR_W,-.1,soffit)


def _grandstand(b):
    _stage_steps(b)
    # 后缘保留一列联排座，中央和两侧均与演出面平接。
    for s in (-1,1):
        for i in range(5):
            _place(_chairs(),'主席台联排座',-62.1,s*(2.751+i*2.461),STAGE)
        _block('主席台座椅',-62.126,s*7.673,.571,12.264,STAGE,STAGE+.924)
    # 屏后实体与原播音室西翼之间留出贯通下层的室内走廊。
    west,east = LINK_X-LINK_HALF,LINK_X+LINK_HALF
    for x0,x1,d in ((-90.53,west,27.),(east,-64.,STAGE_W)):
        x = (x0+x1)/2
        b.box(x,0,4.003,x1-x0,d,8.06,'Stone.Slate')
        _block('主席台内厅',x,0,x1-x0,28 if x1==west else d,hi=8.18)
    _block('播音室西墙',-90.765,0,.47,28,hi=8.12)
    for s in (-1,1):
        _place(_press_side(6),'主席台侧窗',(west-91)/2,14*s,a=0 if s<0 else pi,
               scale=((west+91)/18,1,1))
        _block('主席台窗台',(-91+west)/2,14.119*s,west+91,.254,.85,7.38)
    b.box(-82.5,0,8.125,17.,28.,.18,'Stone.Pearl')
    _place(_press_front(),'主席台播音室',-64,0,a=pi/2,scale=(STAGE_W/28,1,1))
    _place(_press_back(),'主席台入口',-91,0,a=-pi/2)
    _upper_gallery(b)
    _passage(b)
    _canopy()
    _stage(b)


def _flag():
    # A44 南馆外旗杆在直道延长区之外。红旗分格起伏，双面共用同一位置。
    b = Mesh()
    x, y = -47.5, -70.83
    b.cyl(0, 0, .121, .374, .243, 'Stone.Granite', 14, .27)
    b.cyl(0, 0, .285, .209, .115, 'Metal.Zinc', 12)
    b.cyl(0, 0, 7.188, .089, 13.74, 'Metal.Aluminium', 12, .045)
    b.ball(0, 0, 14.099, .082, 'Gold.Bronze')
    b.tube((.052, .091, 1.231), (.039, .065, 14.036), .009, 'Metal.Zinc', 5)
    def cloth(i, j):
        u, v = i/12, j/5
        return (-u*.42+.16*sin(u*9+v*.76)*u, .044+1.956*u,
                13.725-1.304*v-.422*u*u+.078*u*sin(7*u+v))
    for i in range(12):
        for j in range(5):
            panel = [cloth(i, j), cloth(i+1, j), cloth(i+1, j+1), cloth(i, j+1)]
            b.patch(panel, 'Red.Silk')
            b.patch(panel[::-1], 'Red.Silk')
    _place(b.data('馆前旗杆'), '南馆前场红旗', x, y, Z-.008)
    nav.disk('田径场旗杆', *xy(x, y), .374, -.01, 14.18)


def build():
    _palette()
    group('14 田径场 · 跑道、足球场与环看台')
    _track()
    _pitch()
    _ring()
    group('15 体育馆 · 南北馆与主席台')
    _forecourt()
    b = Mesh()
    for s in (-1, 1):
        _hall(b, s)
    _grandstand(b)
    _link(b, '西看台 · 明黄坐阶、主席台与两馆铺地')
    _flag()
    nav.teleport('田径场', (*metric(-INNER-.62, -HALF+4.55), Z), (*xy(-7, 25), 1.63))
    nav.teleport('舞台双梯',(*xy(-FRONT+.58,0),Z),(*xy(-63.9,0),6.1))
    nav.teleport('舞台二层平台',(*xy(-73,-WING),BALCONY),(*xy(-65,0),BALCONY+1.15))
    nav.teleport('体育馆主席台', (*xy(-56.85, 0), STAGE), (*xy(0, 0), 1.08))


def _routes():
    paths = {}
    for title, radius, segments in [('田径场第一道400米', INNER+.30, 320),
                                    ('田径场外道环跑', RADIUS-.61, 96),
                                    ('田径场场边环线', RADIUS+.55*S, 96)]:
        line = _oval(radius, segments)
        paths[title] = [metric(*p) for p in line+line[:1]]
    paths['田径场南北门穿越'] = [xy(0, -98), *[metric(*p) for p in [
        (0, -57), (6, -54), (6, -47), (0, -45), (0, 45), (6, 47), (6, 54), (0, 57)]], xy(0, 102)]
    paths['足球场两球门'] = [metric(0, -50.77), metric(0, 50.77)]
    paths['东门至主席台后廊'] = [xy(*p) for p in [
        (53.17,0),(0,0),(-47.58,0),(-47.58,WING),(SIDE_X,WING),
        (SIDE_X,0),(-56.85,0),(-63.05,0)]]
    for s, label in [(-1, '南'), (1, '北')]:
        paths['舞台'+label+'宽梯直达二层'] = [xy(x,s*WING) for x in
                                        (-47.83,-55.6,-73)]+[xy(-73,s*13),xy(-65,s*13)]
        paths['舞台'+label+'宽梯侧接表演台'] = [xy(*p) for p in
            ((-47.83,s*WING),(SIDE_X,s*WING),(SIDE_X,0),(-56.85,0))]
        for j,t in enumerate((30,52,74),1):
            paths[label+'馆西看台黄阶'+str(j)] = [xy(x,s*t) for x in (-47.92,-55.85)]
        paths['主席台'+label+'通道'] = [xy(x, s*16.5) for x in (-96, LINK_X)]
        paths['田径场西'+label+'口'] = [xy(-41.5, s*y) for y in (86.1, 69, 49)]
        paths[label+'馆看台穿行'] = [xy(x, s*y) for x, y in [
            (-47.92, 30), (-56, 30), (-56, 52), (-48.47, 52), (-48.47, 74), (-56.05, 74)]]
        for k, name in ((-1, '南'), (1, '北')):
            t = s*52+k*33
            exit_x = LINK_X if k == -s else -63.625
            paths[label+'馆'+name+'柱廊'] = [xy(x, t+k*y) for x, y in [
                (-88.375, 1.33), (-88.375, -1.39), (exit_x, -1.39), (exit_x, 1.33)]]
        for i, y in enumerate((3+(H-3)/4, 3+(H-3)*.75)):
            paths['东看台'+label+str(i+1)] = [xy(x, s*y) for x in (R-.62, FRONT+3.22)]
        paths['东看台'+label+'段顶层横行'] = [xy(FRONT+3.43,s*t) for t in (4.1,H-.63)]
        y = s*HALL_Y
        paths[label+'馆西门登阶'] = [xy(x,y) for x in (-102.22,-91.)]
        paths[label+'馆东门进场'] = [xy(x,y) for x in (-47.89,-62.75)]
        paths[label+'馆西看台通廊'] = [xy(-55.85, y+t) for t in (-32.21,32.21)]
    west = [(-95.15, -84.6)]
    for y in (-HALL_Y, HALL_Y):
        west.extend([(-95.15,y-2.65),(-101.83,y-2.65),(-101.83,y+2.65),(-95.15,y+2.65)])
    paths['体育馆西廊绕两处梯脚'] = [xy(*p) for p in west+[(-95.15,84.6)]]
    for label, s, a, depth in [
        ('东南门', -1, -42, 6.8), ('东北口', 1, 26, 7.05),
        ('东南转角红梯', -1, -11.5, 3.25), ('东北转角红梯', 1, 11.5, 3.25),
        ('东南门西段红梯', -1, -53.75, 1.81), ('东南门东段红梯', -1, -30.75, 3.41),
        ('北弯西区东梯', 1, 104.25, 3.96), ('北弯东区西梯', 1, 77+1/3, 3.96),
        ('北弯东区东梯', 1, 38+2/3, 3.96),
        ('北弯西区', 1, 126.75, 3.81), ('北弯东区', 1, 58, 3.81),
        ('南弯西区', -1, -125.5, 3.64), ('南弯中区', -1, -103.25, 1.78),
        ('南弯东区', -1, -74, 1.78)]:
        paths['田径场'+label] = [xy(*_bend(s)(radians(a)*FRONT, u)) for u in (-3.11, depth)]
    # 沿曲线逐度采样顶层横道，折线弦不会切下一级。所有径向梯道另有独立样本。
    for label,s,start,end,back in [
            ('北弯东西看台',1,30,86,3.98), ('北弯西段',1,94,137,3.98),
            ('南弯西段',-1,-137,-114,3.66), ('南弯中段',-1,-111,-95,1.79),
            ('南弯东段',-1,-85,-63,1.79)]:
        paths[label+'顶层横行'] = [xy(*_bend(s)(radians(a)*FRONT,back)) for a in range(start,end+1)]
    # 进东门、穿内场、由西门下阶。从北馆侧道绕池，两个短边都要能到达。
    paths['南馆东西门穿越篮球中圈'] = [xy(x,-HALL_Y) for x in (-47.89,HALL_X,-102.18)]
    paths['南馆篮球沿边与两端羽球区'] = [xy(HALL_X+x,-HALL_Y+t) for x,t in [
        (13.4,0),(13.4,-28.05),(2.52,-28.05),(2.52,-11.56),(-9.34,-11.56),
        (-9.34,11.56),(-2.52,11.56),(-2.52,28.05),(13.4,28.05),(13.4,0)]]
    paths['南馆西边线绕网'] = [xy(HALL_X+x,-HALL_Y+t) for x,t in [
        (-13.55,-28),(-13.55,28),(2.24,28),(2.24,18.43),(10.25,18.43)]]
    for sign,label in ((-1,'南'),(1,'北')):
        paths['北馆绕泳池'+label+'端穿馆'] = [xy(x,HALL_Y+sign*t) for x,t in [
            (-47.89,0),(-62.4,0),(-62.4,27.46),(-89.6,27.46),(-89.6,0),(-102.18,0)]]
    paths['北馆贴池岸一周'] = [xy(HALL_X+x,HALL_Y+t) for x,t in [
        (11.91,-26.4),(11.91,26.4),(-11.91,26.4),(-11.91,-26.4),(11.91,-26.4)]]
    return paths


def _camera(eye, target, focal):
    return (*xy(*eye[:2]), eye[2]), (*xy(*target[:2]), target[2]), focal


ROUTES = _routes()
VIEWS = {
    '舞台双梯与网架': _camera((-19.5,-2.5,6.2),(-61.5,0,6.5),23.5),
    '屏顶二层通廊': _camera((-67.8,-8.65,10.02),(-63.54,6.55,9.55),22.),
    '两馆室内通道': _camera((LINK_X-.86,10.27,LINK_Z+1.56),(LINK_X+.46,22.84,3.76),20.5),
    '露天球场与舞台': _camera((79,-235,120),(-49,-95,2.),24.),
    '西北田径场': _camera((112, -179, 64), (-31, 7, 8.6), 30.5),
    '运动区鸟瞰': _camera((85, -153, 173), (-23, 7, 3.), 23.08),
    '东看台与弯道': _camera((2.4, -45, 5.21), (39.7, 41.2, 2.1), 36.),
    '锯齿顶体育馆': _camera((-20, -148, 5.4), (-69.5, -62, 8.3), 36.7),
    '体育馆西外墙': _camera((-120, -83, 7.42),(-93, -54, 7.81),24.45),
    '南馆场侧': _camera((-5.3, -39.8, 2.05), (-58, -52, 6.86), 24.9),
    '西看台挑棚': _camera((-17.65, -27, 4.9), (-60, -1.58, 6.73), 31.),
    '体育馆实拍6703': _camera((34., 43.31, 1.65), (-58, -35.7, 7.98), 32.02),
    '主席台双屏': _camera((-11.85, -5.3, 3.36), (-59.4, -5.30, 6.83), 26.1),
    '南馆透窗': _camera((-56.77,-48.20,3.90),(-76,-39.57,5.60),25.),
    '木地板综合球馆': _camera((-61.44,-63.45,3.87),(-79.05,-45.67,5.64),21.3),
    '木地板国旗墙': _camera((-84.94,-55.,3.75),(-75.,-36.,5.29),24.),
    '北馆透窗': _camera((-56.62,58.13,4.04),(-79,41.46,3.60),23.),
    '蓝砖游泳馆': _camera((-61.38,31.84,4.28),(-79.35,54.13,4.76),20.65),
    '泳池侧窗': _camera((-60.72,42.,4.12),(-85.,49.,3.84),24.),
    '环看台红梯': _camera((28.32,20.6,1.69),(48.63,31.9,1.54),34.8),
    '南弯环看台5740': _camera((-6.,-61.,1.65),(-24.,-81.,2.1),24.6),
    '场内起跑线': _camera((-44.8, -27.3, 2.5), (-36.8, -56, 1.3), 24.5),
    '南球门': _camera((9.3, -59.8, 2.5), (0, -49.82, 1.85), 28.4),
}
