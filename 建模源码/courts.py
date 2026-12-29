"""16 室外球场。八道底图米，kit.place / navdata 在出口统一切换道数。

U26/27 十场中圈约为 X=-247..-172、Y=248/281，A40/41 定配色与篮架细部。
A15/43、U26 跑道东有三组中圈和禁区。十场东侧两片按本轮确认保留露天场地。
8091 f01–03 / U16：湖东北两排四列排球场，红顶绿配重、白包带和中轴低网。
图 13 宿舍南三片羽毛球场，沿用 3822，立柱黄漆配蓝座；东南两片保留原地，归南苑食堂。
东南双打网球线、网高、门位、场边余量、围网高度和排水细部为估计。
"""
from functools import lru_cache
from math import atan2, ceil, cos, dist, pi, sin, sqrt, tau
from random import Random

from kit import Mesh, group, lettering, material, mix, place, pt, rect, ring
from plan import LOTS
import navdata as nav

Z = .048                         # 场坪上表面，标线另起 3 mm
CLAY, GREEN, JADE = 'Courts.Clay', 'Courts.Mint', 'Courts.Jade'
WHITE, POLE, WIRE = 'Courts.Chalk', 'Courts.Enamel', 'Courts.Wire'
PAD, RIM, CORD = 'Courts.Pad', 'Courts.Rim', 'Courts.Cord'
STEEL, ZINC = 'Metal.White', 'Metal.Zinc'
MAIN_X = (-246.8, -228.1, -209.4, -190.7, -172.)
MAIN_Y = (247.8, 281.)
OPEN_X = -150.5
TRACK_X, TRACK_Y = -84.6, (385.5, 418.7, 451.9)
LAKE_X, LAKE_Y = (66.7, 80.9, 95.1, 109.3), (398., 434.)
DORM_X = (153., 169., 185.)
SOUTH_X = (170., 187.5)
VOLLEY_POLE, NET_END, NET_HIGH, SAG = 5.25, 4.85, 2.32, .02
WEIGHT_X, WEIGHT_W, WEIGHT_D, WEIGHT_H = .31, .82, .48, .342


def _materials():
    for spec in [
        (CLAY, 'c55d51', .82, 0, 78), (GREEN, '55aa89', .81, 0, 81),
        ('Courts.Rose', 'c46160', .59, 0, 79), ('Courts.Berry', 'a5525d', .76, 0, 75), (JADE, '74bc99', .46, 0, 81),
        ('Courts.Turf', '47946b', .94, 0, 48), (WHITE, 'fafbf2', .67),
        (POLE, '058759', .34, .31), (PAD, '0e9f92', .58),
        (WIRE, '123f36', .42, .38), (RIM, 'ec3c1d', .32, .28),
        (CORD, '253539', .74), ('Courts.Thread', '24549e', .67),
    ]:
        material(*spec)
    # 单层透明板，避免两道 alpha 累积；不并入 Glass.* 亮窗。
    pane = material('Courts.Clear', '9ddada', .126, .038)
    if getattr(pane, 'node_tree', None):
        pane.diffuse_color = (*pane.diffuse_color[:3], .222)
        pane.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value = .222
        pane.surface_render_method = 'BLENDED'
        pane.use_backface_culling = False


def _wire(b, p, q, r, m):
    """无端盖三棱丝，侧向仍有截面。每股六个三角形。"""
    dx, dy, dz = (v-u for u, v in zip(p, q))
    L = dist(p, q)
    a = atan2(dy, dx)
    u, v = -sin(a)*r, cos(a)*r
    w = (-dz*cos(a)*r/L, -dz*sin(a)*r/L, (dx*cos(a)+dy*sin(a))*r/L)
    tri = [(u, v, 0), *[(-.5*u+t*w[0], -.5*v+t*w[1], t*w[2])
                          for t in (.8660254, -.8660254)]]
    def section(x, y, z):
        return [(x+i, y+j, z+k) for i, j, k in tri]
    b.loft(section(*p), section(*q), m, False, True)


def _band(b, x, y, w, d, z=.003, color=WHITE):
    b.flat(rect(x, y, w, d), z, color)


def _outline(b, w, d, t=.05):
    for side in (-1, 1):
        _band(b, side*(w-t)/2, 0, t, d-2*t)
        _band(b, 0, side*(d-t)/2, w, t)


def _arc(b, x, y, r, a, stop, n, t=.05):
    # 用一条共同顶点带画弧，内外缘同角分段。
    k = len(b.v)
    for i in range(n+1):
        u = a+(stop-a)*i/n
        b.v.extend((x+rho*cos(u), y+rho*sin(u), .003)
                   for rho in (r-t/2, r+t/2))
        if i:
            b.face((k, k+1, k+3, k+2), WHITE)
            k += 2


@lru_cache(None)
def _basket_floor():
    b = Mesh()
    # 28 × 15 净场。直接拼接色块，中圈至方框之间用放射四边形填平。
    for side in (-1, 1):
        _band(b, side*4.975, 0, 5.05, 28, 0, GREEN)
        _band(b, 0, side*5.325, 4.9, 5.75, 0, GREEN)
        _band(b, 0, side*11.1, 4.9, 5.8, 0, CLAY)
    circle = ring(0, 0, 1.775, 80)
    edge = [(2.45*x/max(abs(x), abs(y)), 2.45*y/max(abs(x), abs(y))) for x, y in circle]
    b.flat(circle, 0, CLAY)
    for i in range(len(circle)):
        b.flat([circle[i-1], edge[i-1], edge[i], circle[i]], 0, GREEN)
    _outline(b, 15.1, 28.1)
    _band(b, 0, 0, 15.4, .05, .0034)
    _arc(b, 0, 0, 1.775, 0, tau, 80)
    # 篮心到端线 1.575。三分弧外沿半径 6.75，直线外缘距边线 .90。
    rr, cut = 6.725, 6.575
    angle = atan2(sqrt(rr*rr-cut*cut), cut)
    straight = 1.575+rr*sin(angle)
    for s in (-1, 1):
        cy = -s*12.425
        alpha = 0 if s == 1 else pi
        _arc(b, 0, cy, rr, alpha+angle, alpha+pi-angle, 104)
        _arc(b, 0, cy, 1.275, alpha, alpha+pi, 44)
        _arc(b, 0, -s*8.225, 1.775, alpha, alpha+pi, 56)
        _band(b, 0, -s*8.225, 4.8, .05)
        for lr in (-1, 1):
            _band(b, lr*cut, s*(straight/2-14), .05, straight)
            _band(b, lr*1.275, cy-s*.1875, .05, .375)
            _band(b, lr*2.425, -s*11.1, .05, 5.8)
            for d, t in ((1.75, .05), (2.65, .4), (3.95, .05), (4.85, .05)):
                _band(b, lr*2.5, s*(d+t/2-14), .10, t)
        _band(b, 7.625, s*5.65, .15, .05)
    return b.data('球场 · 双端三分弧与赤陶跳球圈')


def _rim(b):
    # 45 cm 内径、上沿 3.05 m。十二个挂耳和三色交错编结按 A41。
    k = len(b.v)
    for i in range(48):
        a = tau*i/48
        for j in range(8):
            t = tau*j/8
            r = .235+.010*cos(t)
            b.v.append((r*cos(a), -1.575+r*sin(a), 3.04+.010*sin(t)))
    for i in range(48):
        for j in range(8):
            u, v = k+8*i, k+8*((i+1)%48)
            l = (j+1)%8
            b.face((u+j, v+j, v+l, u+l), RIM, True)

    def knot(j, row):
        a = tau*(j+.5*(row % 2))/12
        r = (.232, .193, .164, .139, .125, .115, .108)[row]
        z = (3.016, 2.864, 2.803, 2.755, 2.71, 2.666, 2.618)[row]
        return (r*cos(a), -1.575+r*sin(a), z)
    for i in range(12):
        x, y, z = knot(i, 0)
        b.tube((x, y, z-.003), (x, y, z+.021), .006, RIM, 5)
        for row, color in enumerate((WHITE, 'Red.Silk', 'Red.Silk', 'Red.Silk',
                                     'Courts.Thread', 'Courts.Thread')):
            p = knot(i, row)
            for dn in (0, 1 if row%2 else -1):
                _wire(b, p, knot(i+dn, row+1), .0029, color)


def _side_plate(b, profile, width, m, x=0):
    """沿 YZ 剖面切出折臂与加劲板。"""
    k = len(b.v)
    b.prism(profile, x-width/2, x+width/2, m)
    b.v[k:] = [(u, v, w) for v, w, u in b.v[k:]]


@lru_cache(None)
def _basket():
    b = Mesh()
    # A40 斜肩配重箱、脚轮、双后撑、折臂。局部原点位于端线，朝 -Y。
    b.box(0, 1.16, .163, 1.12, 1.72, .215, POLE)
    b.loft([pt(p, .269) for p in rect(0, 1.16, 1.12, 1.72)],
           [pt(p, .428) for p in rect(0, 1.13, .74, 1.34)], POLE)
    b.box(0, 1.16, .071, 1.13, 1.73, .032, WIRE)
    b.box(0, 1.5, .432, .65, .39, .016, POLE)
    _side_plate(b, [(.66,.39), (.86,.39), (.86,2.43), (.79,2.56), (.377,2.99),
                    (.188,3.057), (-1.185,3.057), (-1.185,2.905), (.18,2.883),
                    (.294,2.84), (.641,2.462), (.66,2.36)], .192, POLE)
    b.box(0, .651, 1.35, .221, .081, 1.88, POLE)
    b.box(0, .604, 1.35, .15, .016, 1.75, PAD)
    b.box(0, .592, 1.84, .117, .011, .061, STEEL)
    for s in (-1, 1):
        for y in (.49, 1.84):
            b.tube((s*.46, y, .062), (s*.38, y, .062), .062, 'Metal.Black', 12)
        b.tube((s*.32, 1.72, .412), (s*.08, .852, 2.355), .033, POLE, 8)
        b.tube((s*.32, 1.72, .413), (s*.32, 1.72, .493), .048, WIRE, 8)
        b.tube((s*.35, 1.63, .422), (s*.084, .825, .86), .022, POLE, 7)
        _side_plate(b, [(.78,2.506), (.29,3.012), (.263,2.987), (.75,2.481)],
                    .009, WIRE, s*.097)
        # 板后四根拉杆，端头留镀锌调节段。
        for z, y in ((3.873, -.137), (3.016, -.31)):
            p, q = (s*.84, -1.165, z), (s*.068, y, 3.053 if z > 3.2 else 2.98)
            b.tube(p, q, .011, ZINC, 7)
            b.tube(mix(p,q,.071), mix(p,q,.945), .019, POLE, 8)
            b.tube((s*.842, -1.202, z), (s*.842, -1.139, z), .024, ZINC, 8)
        b.box(.879*s, -1.192, 3.425, .042, .046, 1.05, STEEL)
        b.box(.87*s, -1.19, 3.041, .074, .079, .304, PAD)
        b.box(.27*s, -1.218, 3.275, .05, .008, .45, WHITE)
        for z in (2.93, 3.021):
            b.tube((.075*s, -1.267, z), (.075*s, -1.217, z), .012, ZINC, 6)
        _side_plate(b, [(-1.248,2.913), (-1.394,3.024), (-1.248,3.043)],
                    .017, RIM, .067*s)
    # 薄钢边、海绵下缘与白色瞄准框。透明面位于金属框内。
    b.patch([(-.875,-1.20,2.9), (.875,-1.20,2.9),
             (.875,-1.20,3.933), (-.875,-1.20,3.933)], 'Courts.Clear')
    b.box(0, -1.192, 3.93, 1.72, .046, .04, STEEL)
    b.box(0, -1.19, 2.915, 1.812, .088, .083, PAD)
    for z in (3.075, 3.475):
        b.box(0, -1.218, z, .49, .008, .05, WHITE)
    b.box(0, -1.215, 2.975, .207, .04, .182, WIRE)
    b.box(0, -1.244, 2.98, .193, .023, .161, RIM)
    b.box(0, -1.305, 3.03, .156, .146, .033, RIM)
    _rim(b)
    return b.data('篮架 · 折臂四拉杆玻璃板与三色挂网')


def _baskets(name, x, y):
    for s in (-1, 1):
        label = name+(' · 北篮架' if s == 1 else ' · 南篮架')
        place(_basket(), label, x, y+s*14, Z, 0 if s == 1 else pi)
        nav.block(label+'配重', x, y+s*15.16, 1.13, 1.73, Z, Z+.44)
        nav.block(label+'斜撑', x, y+s*15.186, .70, 1.195, Z+.44, Z+2.55)
        nav.block(label+'挑臂', x, y+s*13.574, .20, 1.52, Z+2.84, Z+3.057)
        nav.block(label+'板下缘', x, y+s*12.81, 1.815, .09, Z+2.873, Z+3.95)
        nav.disk(label+'篮圈', x, y+s*12.425, .245, Z+2.618, Z+3.05)

@lru_cache(None)
def _net_floor(tennis):
    b = Mesh()
    if tennis:
        # 双打、单打、发球线和短中标。
        _band(b, 0, 0, 10.97, 23.77, 0, 'Courts.Turf')
        _outline(b, 10.97, 23.77)
        for s in (-1, 1):
            _band(b, s*4.09, 0, .05, 23.67)
            _band(b, 0, s*6.375, 8.13, .05)
            _band(b, 0, s*11.785, .05, .1)
        _band(b, 0, 0, .05, 12.7)
    else:
        _band(b, 0, 0, 9, 18, 0, JADE)
        _outline(b, 9, 18)
        for s in (-1, 1):
            _band(b, 0, 2.975*s, 8.9, .05)
            for u in (-1, 1):
                _band(b, u*4.475, s*9.275, .05, .15)
        _band(b, 0, 0, 8.9, .05)
    return b.data('绿地 · 双打边线及发球区' if tennis else '横网球场 · 端线与进攻线 · 排球9×18')


def _stand(b,pole,high,bottom,paint):
    for s in (-1, 1):
        x = s*pole
        b.cyl(x, 0, (high+.041)/2, .046, high+.041, paint, 10)
        b.cyl(x, 0, high+.052, .05, .031, WIRE, 10, .042)
        b.cyl(x, 0, .13, .062, .224, WIRE, 10)
        for z in (bottom+.028, high-.036):
            b.cyl(x, 0, z, .057, .056, ZINC, 8)
        b.box(x+s*.056, 0, high-.188, .064, .082, .108, paint)
        b.tube((x+s*.063, -.069, high-.18), (x+s*.063, .064, high-.18), .022, ZINC, 7)
        b.tube((x+s*.063, -.064, high-.18), (x+s*.095, -.064, high-.272), .009, CORD, 5)
        b.tube((x+s*.095, -.064, high-.272), (x+s*.095, -.122, high-.272), .011, WIRE, 6)


@lru_cache(None)
def _weights(dorm):
    """8091 排球赛场绿座与 3822 黄杆蓝座。羽球与排球分别按网高定位绞盘。"""
    b = Mesh()
    paint = 'Metal.Teal' if dorm else POLE
    pole, high, low = (3.05,1.55,.79) if dorm else (VOLLEY_POLE,NET_HIGH,NET_HIGH-1)
    _stand(b,pole,high,low,'Gold.Star' if dorm else POLE)
    for s in (-1,1):
        u = pole*s
        x = u+s*WEIGHT_X
        b.box(x,0,.063,WEIGHT_W,WEIGHT_D,.072,paint)
        b.box(x+s*.15,0,.211,.49,.454,.241,paint)
        b.box(x+s*.15,0,WEIGHT_H-.009,.50,.464,.018,paint if dorm else 'Red.Ceremony')
        b.cyl(u,0,.146,.081,.175,paint,10)
        for side in (-1,1):
            y = side*.177
            b.tube((x+s*.345,y-.043,.047),(x+s*.345,y+.043,.047),.047,'Metal.Black',10)
            b.cyl(u,y,.016,.037,.032,WIRE,8)
            b.cyl(x+s*.15,y,WEIGHT_H+.003,.014,.006,ZINC,6)
    return b.data('羽毛球 · 蓝座黄柱' if dorm else '排球 · 绿配重箱与绞盘')


@lru_cache(None)
def _cross_net(tennis):
    """白色包带随钢索下垂。排球网宽 1 m，网目约 10 cm，边带与场线对位。"""
    b = Mesh()
    pole, end = (6.40, 6.35) if tennis else (VOLLEY_POLE, NET_END)
    high, sag = (1.07, .156) if tennis else (NET_HIGH, SAG)
    bottom = .052 if tennis else high-1.
    def top(x):
        return high-sag*(1-(x/end)**2)
    def foot(x):
        return bottom if tennis else top(x)-1.
    if tennis:
        _stand(b,pole,high,bottom,POLE)
    for s in (-1,1):
        if tennis:
            b.cyl(s*pole, 0, .014, .116, .028, ZINC, 12)
        for z in (bottom+.028,high-.036):
            b.tube((s*pole,0,z),(s*end,0,z),.005,CORD,5)
        b.tube((s*end,0,bottom),(s*end,0,high),.015,WHITE,6)
        if not tennis:
            b.box(4.475*s,0,top(4.475)-.50,.05,.014,1.,WHITE)
            for i in range(8):
                b.cyl(4.50*s,0,top(4.5)+.05+i*.10,.009,.10,WHITE if i%2 else RIM,6)
    nx, nz = (204,16) if tennis else (97,10)
    tape = .058 if tennis else .07
    for i in range(1, nx):
        x = end*(2*i/nx-1)
        _wire(b, (x, 0, foot(x)+.006), (x, 0, top(x)-.027), .0022, CORD)
    for i in range(16):
        x, u = end*(i/8-1), end*((i+1)/8-1)
        b.beam((x,0,top(x)-tape/2),(u,0,top(u)-tape/2),.016,tape,WHITE)
        if not tennis:
            b.beam((x,0,foot(x)+.025),(u,0,foot(u)+.025),.012,.05,WHITE)
        for j in range(1, nz):
            def node(v):
                return (v,.0018,foot(v)+(top(v)-tape-foot(v))*j/nz)
            _wire(b, node(x), node(u), .002, CORD)
    if tennis:
        b.box(0, 0, .457, .048, .026, .914, WHITE)
        b.box(0,0,bottom+.01,2*end,.012,.022,CORD)
    return b.data('绿地 · 中带低网' if tennis else '横网 · 白包边排球网与标志杆')


@lru_cache(None)
def _shuttle_floor():
    b = Mesh()
    _band(b,0,0,6.10,13.40,0,'Courts.Turf')
    _outline(b,6.10,13.40,.04)
    for s in (-1,1):
        _band(b,s*2.57,0,.04,13.32)
        _band(b,0,s*1.98,6.02,.04)
        _band(b,0,s*5.94,6.02,.04)
        _band(b,0,s*4.33,.04,4.66,.004)
    return b.data('尚德园 · 羽毛球单双打边线及发球区')


@lru_cache(None)
def _shuttle_net():
    b = Mesh()
    def node(j,h=0):
        x = 3.05*(j/80-1)
        return (x,0,1.524+.026*(x/3.05)**2-h)
    for j in range(161):
        _wire(b,node(j,.037),node(j,.76),.00155,CORD)
    for j in range(0,160,10):
        b.beam(node(j,.019),node(j+10,.019),.012,.038,WHITE)
        for i in range(1,20):
            _wire(b,node(j,i*.04),node(j+10,i*.04),.00155,CORD)
    return b.data('尚德园 · 白包带羽球网')


def _net(name, x, y, tennis, dorm=False):
    if dorm:
        place(_shuttle_net(),name+' · 羽球网',x,y,Z)
        place(_weights(True),name+' · 羽球网架',x,y,Z)
        for side in (-1,1):
            nav.disk(name+'网柱',x+side*3.05,y,.083,Z,Z+1.62)
            nav.block(name+'配重',x+side*(3.05+WEIGHT_X),y,WEIGHT_W,WEIGHT_D,Z,Z+WEIGHT_H+.006)
        nav.barrier(name+'横网',[(x-3.05,y),(x+3.05,y)],.014,Z+.764,Z+1.55)
        return
    pole, top = (6.40, 1.14) if tennis else (VOLLEY_POLE, NET_HIGH+.068)
    place(_cross_net(tennis), name+' · 白带球网', x, y, Z)
    if not tennis:
        place(_weights(dorm), name+' · 排球网架', x, y, Z)
    for s in (-1, 1):
        nav.disk(name+'网柱',x+s*pole,y,.119 if tennis else .083,Z,Z+top)
        if not tennis:
            nav.block(name+'配重',x+s*(pole+WEIGHT_X),y,WEIGHT_W,WEIGHT_D,Z,Z+WEIGHT_H+.006)
            nav.disk(name+'标志杆',x+s*4.5,y,.01,Z+NET_HIGH-SAG,Z+NET_HIGH+.80)
    nav.barrier(name+'横网', [(x-pole, y), (x+pole, y)], .014,
                Z if tennis else Z+NET_HIGH-1-SAG, Z+(top if tennis else NET_HIGH))


@lru_cache(None)
def _drain_row(length, count):
    """U16 白色盖板上的圆孔压边和孔内阴影，共用左右两道的模板。"""
    b = Mesh()
    for i in range(count):
        y = length*(i+.5)/count
        b.flat(ring(0,y,.055,10), .001, 'Stone.Granite')
        b.flat(ring(0,y,.045,10), .002, 'Stone.Charcoal')
    return b.data('球场 · 多孔排水盖板')


@lru_cache(None)
def _grate(length):
    """8091 f01/f02 围网内沿的浅色条孔沟盖，与外排圆孔盖板分开。"""
    b = Mesh()
    _band(b,0,0,length,.232,.002,'Paving.Edge')
    count = round(length/.14)
    for j in range(count):
        _band(b,((j+.5)/count-.5)*length,0,.048,.174,.004,'Stone.Slate')
    return b.data('排球场 · 围网内沿条孔边沟')


def _courts(lot, bounds, xs, ys, sport, apron):
    """内场、缓冲带、收边不叠面。每块独立记入 JSON，通道与实体同坐标。"""
    left, low, right, high = bounds
    a, c, d, e = LOTS[lot]
    assert a <= left < right <= d and c <= low < high <= e
    title = {'湖东北球场':'湖东北排球场','东南球场':'南苑食堂南侧球场'}.get(lot,lot)
    group('16 '+lot+(' · '+title if lot!=title else ''))
    b = Mesh()
    outer = [(left, low), (right, low), (right, high), (left, high)]
    b.loft([pt(p, -.019) for p in outer], [pt(p, Z) for p in outer], 'Stone.Granite', False)
    faces = []
    def strip(x1, y1, x2, y2, m=apron):
        assert x2 > x1 and y2 > y1
        f = [(x1,y1,Z), (x2,y1,Z), (x2,y2,Z), (x1,y2,Z)]
        b.patch(f, m)
        faces.append(f)
    k = .33
    l, r, lo, hi = left+k, right-k, low+k, high-k
    strip(left, low, right, lo, 'Paving.Edge')
    strip(left, hi, right, high, 'Paving.Edge')
    strip(left, lo, l, hi, 'Paving.Edge')
    strip(r, lo, right, hi, 'Paving.Edge')
    # U16 近景孔式盖板，其他场地用缝隙式排水槽。
    for x in (left+k/2, right-k/2):
        n = ceil((hi-lo)/1.5)
        if lot == '湖东北球场':
            place(_drain_row(hi-lo, n*7), '湖东北 · 孔式盖板', x, lo, Z)
        else:
            for off in (-.031, .031):
                _band(b, x+off, (hi+lo)/2, .016, hi-lo, Z+.0015, 'Stone.Charcoal')
        for i in range(n+1):
            _band(b, x, lo+(hi-lo)*i/n, k, .012, Z+.001, 'Paving.Joint')

    w, h = {'basket':(15,28), 'volleyball':(9,18),'badminton':(6.10,13.40), 'tennis':(10.97,23.77)}[sport]
    if sport == 'badminton':
        floor = _shuttle_floor()
    else:
        floor = _basket_floor() if sport == 'basket' else _net_floor(sport == 'tennis')
    v = lo
    for j, y in enumerate(ys):
        strip(l, v, r, y-h/2)
        u = l
        for i, x in enumerate(xs):
            strip(u, y-h/2, x-w/2, y+h/2)
            name = f'{title} · {j*len(xs)+i+1:02d}'
            place(floor, name, x, y, Z)
            nav.deck(name, 'court', rect(x, y, w, h), Z)
            if sport == 'basket':
                _baskets(name, x, y)
            else:
                _net(name, x, y, sport == 'tennis', sport == 'badminton')
            u = x+w/2
        strip(u, y-h/2, r, y+h/2)
        v = y+h/2
    strip(l, v, r, hi)
    b.link(lot+' · 场边通道')
    nav.surface(lot+' · 场边通道', 'court', faces)


# U16 菱形铁丝的两股分置横杆外侧，不用贴图或带 alpha 的整片围挡。
PANEL, CROSS, GATE = 3.2, 3.88, 2.6


def _diamonds(b, start, width, z0, nx, nz):
    step = width/nx
    for j in range(1-nx, nz):
        a, d = max(0,-j), min(nx,nz-j)
        for s in (-1, 1):
            def node(i):
                return (start+step*(i if s>0 else nx-i), -.032+s*.0019, z0+(j+i)*.1)
            _wire(b, node(a), node(d), .00213, WIRE)


def _post(b, x):
    b.cyl(x, 0, CROSS/2, .047, CROSS, WIRE, 10)
    b.cyl(x, 0, .067, .079, .134, WIRE, 10, .063)
    b.cyl(x, 0, CROSS+.016, .052, .043, WIRE, 10, .038)
    for h in (.16, 1.08, 2.43, 3.79):
        b.cyl(x, 0, h, .053, .036, WIRE, 9)
        b.tube((x, -.061, h), (x, -.049, h), .009, ZINC, 6)


@lru_cache(None)
def _fence_run(n):
    b = Mesh()
    for i in range(n):
        x = i*PANEL
        _post(b, x)
        _diamonds(b, x, PANEL, .08, 32, 38)
        for j in range(1, 8):
            u = x+j*PANEL/8
            # 同实拍用窄卡箍和外露扣钉把网丝绑在中横杆。
            b.box(u, -.030, 1.078, .018, .023, .112, WIRE)
            b.tube((u,-.046,1.116), (u,-.029,1.116), .006, ZINC, 5)
            _wire(b, (u,-.032,1.015), (u,.024,1.098), .003, WIRE)
    for h, r in ((.08,.034), (1.08,.033), (CROSS,.035)):
        b.tube((0,0,h), (n*PANEL,0,h), r, WIRE, 8)
    return b.data(f'深绿围网 · {n}跨交织菱格')


@lru_cache(None)
def _gate():
    b = Mesh()
    _post(b, 0)
    _diamonds(b, 0, GATE, 2.48, 26, 14)
    for z in (2.48, CROSS):
        b.tube((0,0,z), (GATE,0,z), .043, WIRE, 9)
    for s in (-1, 1):
        x = GATE if s == 1 else 0
        b.box(x-s*.036, 0, 1.24, .064, .082, 2.48, WIRE)
        for z in (.29, 1.16, 2.1):
            b.cyl(x, -.065, z, .022, .129, ZINC, 7)
            b.box(x, -.044, z, .061, .038, .069, WIRE)
        b.tube((x, 0, 2.50), (x-s*.475, 0, 2.97), .028, WIRE, 7)
    return b.data('围网 · 门框与上亮网')


@lru_cache(None)
def _vine(seed):
    """U16 少量不规则攀藤，叶片沿中横杆和立杆转折。"""
    b, rng = Mesh(), Random(seed)
    for j in range(6):
        def point(t):
            return (.073*sin(t*12+j)+(.38*j-1.04)*t**2, -.078+.028*sin(t*17+j),
                    (1.23+.88*(j%2)+1.34*(j==3))*t)
        p = point(0)
        for i in range(1, 30):
            t = i/29
            q = point(t)
            _wire(b, p, q, .008-.004*t, 'Wood.Shadow' if t<.45 else 'Leaf.Forest')
            p = q
            if t<.15 or rng.random()<.19:
                continue
            angle = rng.uniform(0,tau)
            dx, dy = cos(angle), sin(angle)
            length = rng.uniform(.091, .199)
            def leaf(f, w, z):
                return (q[0]+length*(f*dx-w*dy), q[1]+length*(f*dy+w*dx), q[2]+z*length)
            for s in (-1, 1):
                b.patch([q, leaf(.37, s*.27, .23), leaf(.86, s*.20, .133), leaf(1,0,-.063),
                         leaf(.59, 0, .245)], rng.choice(('Leaf.Moss','Leaf.Forest','Leaf.Olive')))
    return b.data('围网 · 缠枝藤叶 '+str(seed))


def _enclosure(lot, bounds, x_gate, y_gate):
    """围网顺逆时针均只在段首放柱，跨门处断开碰撞与横杆。"""
    x0, y0, x1, y1 = bounds
    if lot=='湖东北球场':
        _lake_edge()
        for y in (y0+.39,y1-.31):
            place(_grate(x1-x0-.62),'湖东北排球场 · 边沟',(x0+x1)/2,y,Z)
    corners = [(x0,y0), (x1,y0), (x1,y1), (x0,y1)]
    for i, p in enumerate(corners):
        if lot=='湖东北球场' and i<2:
            continue
        q = corners[(i+1)%4]
        length = dist(p,q)
        a = atan2(q[1]-p[1], q[0]-p[0])
        def at(u):
            return mix(p, q, u/length)
        name = lot+' · '+'南东北西'[i]
        mid = abs((x_gate if i%2==0 else y_gate)-p[i%2])
        start, end = mid-GATE/2, mid+GATE/2
        for u, v in ((0, start), (end, length)):
            n = max(1, round((v-u)/PANEL))
            step = (v-u)/n
            for t in range(0, n, 5):
                place(_fence_run(min(n-t, 5)), name+'围网', *at(u+t*step), Z,
                      a, (step/PANEL, 1, 1))
            nav.barrier(name+'围网', [at(u),at(v)], .084, Z, Z+CROSS+.04)
            if lot=='湖东北球场':
                for j in range(2, n, 5):
                    place(_vine((j+i)%2), '网边攀藤', *at(u+j*step), Z, a)
        place(_gate(), name+'门', *at(start), Z, a)
        nav.opening(name+'门', at(start+.084), at(end-.084), Z, 2.437)
        nav.barrier(name+'门楣', [at(start),at(end)], .045, Z+2.437, Z+CROSS+.04)


def _bleachers():
    """D011 北坪，三层坐阶在入场道断开。每个坐阶对应两级红色踏步。"""
    group('16 TY01 · 北坪看台')
    b = Mesh()
    material('Courts.Yellow', 'ffcc13', .73)
    paths = (-238.76, -219.14, -200.27, -181.47, -160.6, -154.04)
    for i,(left,right) in enumerate(zip((-257.7,)+tuple(x+1.44 for x in paths),
                                        tuple(x-1.44 for x in paths)+(-141.3,))):
        mid = (left+right)/2
        title = f'篮球北看台{i+1}'
        for j in range(3):
            h = .021+.32*(j+1)
            y = 299.34+.56*(j+.5)
            for a,c in ((left,mid-.72),(mid+.72,right)):
                b.box((a+c)/2,y,h/2,c-a,.56,h,'Courts.Yellow')
                nav.deck(title+'坐阶','platform',rect((a+c)/2,y,c-a,.56),h)
                nav.block(title+'立面',(a+c)/2,y,c-a,.56,0,h)
            for k in range(2):
                z = h-.16*(1-k)
                v = y-.14+.28*k
                b.box(mid,v,z/2,1.44,.28,z,CLAY)
                nav.deck(title+'踏步','stairs',rect(mid,v,1.44,.28),z)
        nav.barrier(title+'背墙',[(left,301.02),(right,301.02)],.018,0,1)
        ROUTES[title+'梯道'] = [(mid,298.8),(mid,300.53)]
    b.link('TY01 · 明黄看台与砖红梯道')


def _lake_edge():
    """D013、016、022、055。南边连续封墙，东侧从砖步道平进。"""
    b = Mesh()
    b.box(88,380,1.35,58,.26,2.70,'Wall.Ivory')
    b.box(88,380,.12,58,.31,.24,'Stone.Slate')
    for side in (-1,1):
        eave=[(59,380+side*.28,2.68),(117,380+side*.28,2.68),(117,380,2.8),(59,380,2.8)]
        if side>0:eave.reverse()
        b.loft(eave,[(x,y,z+.035) for x,y,z in eave],'Tile.Red')
        for i in range(291):
            x=59+i*.2
            b.tube((x,380+side*.28,2.70),(x,380,2.82),.038,'Tile.Clay',7)
    b.tube((59,380,2.85),(117,380,2.85),.075,'Tile.Clay',10)
    nav.block('湖东北南白墙',88,380,58,.31,0,2.925)
    # 排间低网退开东西通道，中央留口串接两排。
    for left,right in ((59,86.5),(89.5,116.5)):
        y = 414.45
        for j in range(10):
            x = left+(right-left)*j/10
            b.cyl(x,y,.81,.038,1.54,WIRE,8)
            _diamonds(b,x,(right-left)/10,.115,27,14)
        b.cyl(right,y,.81,.038,1.54,WIRE,8)
        for h in (.1,1.53):
            b.tube((left,y,h),(right,y,h),.024,WIRE,8)
        nav.barrier('湖东北中轴隔网',[(left,y),(right,y)],.04,Z,1.58)
    b.box(88,451.88,2.83,1.17,.045,.56,'Courts.Thread')
    lettering('出口',88,451.84,2.83,.78,.35,.02,WHITE,'simhei.ttf')
    # 原图只能辨认版面分栏，不拟写宣传文字。
    for y in (420.85,423.55):
        b.cyl(120.34,y,1.04,.04,2.08,ZINC)
    b.box(120.34,422.2,1.51,.09,2.76,1.13,ZINC)
    b.box(120.285,422.2,1.51,.025,2.67,1.04,WHITE)
    for j in range(6):
        y=421.1+j*.44
        b.box(120.264,y,1.91,.02,.40,.16,'Courts.Thread')
        for k in range(3):
            b.box(120.264,y,1.15+.24*k,.02,.34,.15,(JADE,CLAY,'Paving.Edge')[(j+k)%3])
    nav.block('排球场宣传栏',120.34,422.2,.12,2.8,0,2.09)
    b.loft([pt(p,.04) for p in rect(120.29,424.4,.43,.42)],
           [pt(p,.84) for p in rect(120.29,424.4,.57,.54)],'Courts.Thread')
    b.box(120.29,424.4,.89,.615,.58,.097,'Courts.Thread')
    nav.block('排球场蓝桶',120.29,424.4,.62,.58,0,.94)
    # 东口两面均可见公告栏，沿砖道方向留出通行净宽。
    b.box(120.395,422.2,1.51,.012,2.67,1.04,WHITE)
    for j in range(6):
        b.box(120.406,421.1+j*.44,1.91,.009,.4,.16,'Courts.Thread')
    b.box(119.09,416,.019,3.16,72,.012,'Paving.Rose')
    nav.deck('排球场东砖步道','walk',rect(119.09,416,3.16,72),.025)
    b.link('TY02 · 白墙瓦脊、隔网、宣传栏和蓝桶')


def _corner():
    # D002 尚德园南坪西南角。路口保留自然石轮廓。
    group('16 TY05 · 西南路口')
    b=Mesh()
    x,y=142.8,152.6
    p=[(-2,-.51),(-.73,-.94),(1.6,-.62),(2,.4),(.53,1.05),(-1.61,.86)]
    base=[(x+.83*a,y+.82*c,-.04) for a,c in p]
    waist=[(x+a,y+c,h) for (a,c),h in zip(p,(.44,.57,.61,.48,.37,.55))]
    cap=[(x+.74*a-.12,y+.63*c,h) for (a,c),h in zip(p,(1.17,1.43,1.18,.93,1.16,1.34))]
    for lo,hi in ((base,waist),(waist,cap)):
        b.loft(lo,hi,'Stone.Basalt',False,True)
    for i,v in enumerate(cap):
        b.patch([cap[i-1],v,(x-.59,y+.14,1.51)],'Stone.Basalt')
    nav.poly('羽毛球场景石',[(x+a,y+c) for a,c in p],0,1.49)
    x+=4.37
    for z,r,h in ((.47,.091,.88),(.12,.14,.09),(.83,.127,.077),(.947,.055,.075)):
        b.cyl(x,y,z,r,h,'Red.Ceremony',12)
    b.tube((x-.21,y,.63),(x+.21,y,.63),.063,'Red.Ceremony')
    for s in (-1,1):
        b.tube((x+.17*s,y,.63),(x+.22*s,y,.63),.079,ZINC,8)
    nav.disk('羽毛球场消防栓',x,y,.18,0,.99)
    b.link('TY05 · 自然石和红消防栓')


def _masts():
    """D003、028、035、079。单管至圆筒格栅，针尖距地 35 m。"""
    group('16 运动区 · 通信塔')
    b=Mesh()
    b.cyl(0,0,.18,.72,.36,'Stone.Granite')
    b.cyl(0,0,14.3,.44,28.0,STEEL,24,.225)
    for z in (.39,10,20,28.2):
        b.cyl(0,0,z,.55-z*.007,.09,STEEL)
    for s in (-1,1):
        b.tube((s*.18,-.59,1.5),(s*.18,-.38,28.3),.019,STEEL)
    for j in range(90):
        y,z=-.59+.21*j/89,1.5+.30*j
        b.tube((-.18,y,z),(.18,y,z),.015,STEEL,6)
    b.cyl(0,0,30.48,.59,4.48,'Metal.Aluminium')
    for z in (28.24,30.48,32.72):
        b.cyl(0,0,z,.85,.09,STEEL,32)
    for a in range(36):
        x,y=.79*cos(tau*a/36),.79*sin(tau*a/36)
        b.box(x,y,30.48,.11,.063,4.44,STEEL,tau*a/36)
    b.cyl(0,0,33.87,.047,2.26,STEEL,8,.01)
    for i in range(3):
        b.tube((0,0,32.79),(1.48*cos(i*tau/3),1.48*sin(i*tau/3),34.31),.043,STEEL,8,.012)
    data=b.data('35米白色单管 · 梯与栅罩')
    for name,x,y in (('田径场东',-98,405),('体育馆西后方',-260,465),('篮球场西',-261,243)):
        place(data,name+'通信塔',x,y)
        nav.disk(name+'通信塔',x,y,.72,0,35)



def build():
    _materials()
    _bleachers()
    _corner()
    _masts()
    _courts('篮球场十片', (-257.7,230.5,-161.3,298.3), MAIN_X, MAIN_Y, 'basket', CLAY)
    nav.teleport('十片篮球场', (-201.6,248.6,Z), (-227.2,284.,3.3))
    _courts('露天球场', (-159.9,230.5,-141.1,298.3), (OPEN_X,), MAIN_Y, 'basket', CLAY)
    nav.teleport('露天球场', (-155.8,233.4,Z), (-149.2,253.,4.2))
    _courts('跑道东球场', (-94.7,368.2,-74.5,469.2), (TRACK_X,), TRACK_Y, 'basket', CLAY)
    nav.teleport('跑道东球场', (-89.,372.,Z), (-84.6,410.,2.1))
    _courts('湖东北球场', (58.5,379.5,117.5,452.5), LAKE_X, LAKE_Y, 'volleyball', 'Courts.Rose')
    _enclosure('湖东北球场', (59.,380.,117.,452.), 88., 416.)
    nav.teleport('湖东北排球场', (61.2,410.5,Z), (80.9,397.5,1.60))
    _courts('宿舍南球场', (144.,155.2,194.,184.5), DORM_X, (167.5,), 'badminton', 'Courts.Berry')
    nav.teleport('宿舍南球场', (146.,158.,Z), (171.,166.,1.35))
    _courts('东南球场', (161.,2.,196.5,34.), SOUTH_X, (18.,), 'tennis', CLAY)
    _enclosure('东南球场', (161.5,2.5,196.,33.5), 178.75, 12.5)
    nav.teleport('南苑食堂南侧球场', (178.75,4.,Z), (180.,42.,3.32))


# 路线穿过全部围网开口、网端绕行点和背靠背篮架间隙。保留八道米，由入口统一缩放。
ROUTES = {
    '十场北排横穿': [(-258.3,281.), (-160.6,281.)],
    '十场南排横穿': [(-258.3,247.8), (-160.6,247.8)],
    '十场背架通道': [(-258.3,264.4), (-160.6,264.4)],
    '十场纵穿至中圈': [(-206.4,229.), (-206.4,247.8), (-209.4,247.8),
                   (-206.4,259.), (-206.4,269.), (-209.4,281.), (-206.4,291.), (-206.4,298.8)],
    '露天球场纵穿': [(OPEN_X,229.7), (OPEN_X,231.1), (-154.,231.1), (-154.,297.7),
                 (OPEN_X,297.7), (OPEN_X,298.9)],
    '跑道东三场': [(-87.7,367.), (-87.7,385.5), (TRACK_X,385.5), (-87.7,396.),
                (-87.7,410.), (TRACK_X,418.7), (-87.7,428.), (-87.7,442.),
                (TRACK_X,451.9), (-87.7,462.), (-87.7,470.)],
    '湖东北南北门': [(88.,378.), (118.6,378.), (118.6,382.), (88.,382.), (88.,454.)],
    '排球东步道': [(118.6,378.),(118.6,453.)],
    '湖东北东西门': [(57.4,416.), (118.6,416.)],
    '宿舍南三场绕网': [(143.5,161.), (192.,161.), (192.,171.), (143.5,171.)],
    '南苑食堂南场南北门': [(178.75,1.2), (178.75,34.8)],
    '南苑食堂南场东西门': [(159.,12.5), (198.,12.5)],
    '南苑食堂南场双边绕网': [(178.75,12.5), (162.9,12.5), (162.9,24.), (194.6,24.),
                     (194.6,12.5), (178.75,12.5)],
}
for _i,_x in enumerate(DORM_X,1):
    ROUTES[f'尚德园南坪至羽毛球场{_i}'] = [(_x,183.),(_x,175.),(_x,169.),(_x+4.6,169.),
                                          (_x+4.6,166.),(_x,166.),(_x,160.)]
for _row, _y in zip(('南场', '中间通道', '北场'), (MAIN_Y[0], sum(MAIN_Y)/2, MAIN_Y[1])):
    ROUTES['露天球场横穿'+_row] = [(-160.4, _y), (-140.6, _y)]
for _side, _x in (('西', OPEN_X-8.66), ('东', OPEN_X+8.66)):
    ROUTES['露天球场'+_side+'边线'] = [(_x, 229.7), (_x, 298.9)]
for _j, _y in enumerate(LAKE_Y):
    ROUTES['湖东北'+('南' if not _j else '北')+'排绕网'] = [
        (88.,416.), (88.,_y-5), (60.3,_y-5), (60.3,_y+5), (115.7,_y+5),
        (115.7,_y-5), (88.,_y-5), (88.,416.)]
    # 各场从端线走向网前，两端绕开真实配重，再从对侧进攻线折返。
    for _i,_x in enumerate(LAKE_X):
        _r = VOLLEY_POLE+WEIGHT_X+WEIGHT_W/2+.63
        ROUTES[f'湖东北排球场{_j*len(LAKE_X)+_i+1:02d}双侧绕柱'] = [
            (_x,_y-9.3),(_x,_y-.78),(_x+_r,_y-.78),(_x+_r,_y+.78),
            (_x,_y+.78),(_x,_y+9.3),(_x,_y+3.),(_x-_r,_y+3.),
            (_x-_r,_y-.78),(_x,_y-.78)]

VIEWS = {
    '十场与露天球场': ((-176.,157.,74.), (-196.,249.,0.), 29.),
    '篮球场望体育馆': ((-194.,246.,1.65), (-225.,310.,6.3), 32.),
    '斜撑篮架': ((-212.14,257.92,1.55), (-209.4,260.85,3.15), 32.),
    '露天球场': ((-131.5,222.,15.4), (-157.,262.,1.8), 30.),
    '跑道东三场': ((-34.,349.,51.), (-79.,401.,1.), 26.),
    '湖东北八场': ((64.,339.,72.), (88.,405.,.5), 28.),
    '菱网与宿舍': ((57.20,413.40,1.67), (77.,393.,1.59), 26.),
    '白网近景': ((62.,386.8,1.68), (73.,400.,1.27), 25.),
    '湖东北排球网与配重': ((75.83,394.1,1.58), (70.10,398.,1.46), 27.5),
    # 8091 f01 以北排近场四角校正，4:3 原帧按全高放入 16:9。
    '乾德园西望排球场': ((138.50,439.38,15.47), (84.57,433.40,1.61), 27.8),
    '尚德园与羽毛球场': ((124.,135.,35.), (170.,180.,4.), 32.),
    '宿舍南三场': ((153.,126.,20.), (165.,159.,2.), 27.),
    '南苑绿地球场': ((157.,-16.,22.), (177.,13.,1.), 23.5),
    '南苑食堂与南侧两场': ((151.,-12.8,32.6), (179.,32.,5.5), 24.2),
}
# 历史构图引用只在相机字典兼容，场地、落点及路线使用现址名称。
VIEWS['弘德绿地球场'] = VIEWS['南苑绿地球场']
