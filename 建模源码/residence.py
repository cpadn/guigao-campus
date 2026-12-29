"""18 四德园、19 东门。距离为 U26 八道底图米，缩放交给 kit 与 navdata。

按修订轮廓保留南 2、中 3、北 2+2 条平行宿舍楼，统一四坡围合屋面。
8.3s / 12.3s 从明德路向西，横路左（南）尚德园②，右（北）坤德园①。
A38 厚德园背后还有一组，A29 乾德园远端开敞，据此推定北两院顺序。
3822 两开间共一座圆弧券；8785/A38 梯塔外侧为退后的斜檐端墙。
西开院门、东连桥。楼长、券径、檐口、标高、岗亭细部和房间尺寸为影像估值。
"""
from functools import lru_cache
from math import cos, sin, pi, sqrt
from random import Random

from kit import Mesh, group, lettering, material, place, pt, rect, ring
from details import hip, pane
from foliage import tuft
import navdata as nav
import dorm_room

# 西端面、南翼轴线、标准开间数。中段多一列，按 A32 保留百叶朝南的中翼。
COURTS = (
    ('尚德园', 145., 197., 14),
    ('坤德园', 142., 258., 14),
    ('厚德园', 127.8, 363., 12),
    ('乾德园', 140.5, 429., 12),
)
BAY, CORE, HALF, PITCH = 3.6, 5.8, 5.4, 31.
GAP = PITCH - 2 * HALF

GROUND, F2, STOREY = .168, 4.24, 3.24
ROOF = F2 + 5 * STOREY
LEVELS = tuple(F2+i*STOREY for i in range(5))
PAVE, EDGE, DECK = .038, .178, .318
WEST, EAST = -pi/2, pi/2
BRICK, BASE = 'Wall.Sand', 'Brick.Slate'
BAND, BLUE = 'Residence.Orange', 'Residence.Blue'
LOUVER, TIMBER = 'Residence.Louver', 'Residence.Timber'
# 券脚与铺面同一基准，半弦、矢高确定圆心。外墙在局部 -Y，内廊在 +Y。
ARCH_HALF, RISE, SPRING = 2.86, .785, 2.81
ARCH_R = (ARCH_HALF**2+RISE**2)/(2*RISE)
FRONT, BACK, LIP = -5.10, -4.48, .043
JAMB = BAY-ARCH_HALF
RETURN, RECESS = 1.72, 4.87


def _palette():
    material('Residence.Log','20463e',.76)
    material('Residence.Ink','eac465')
    material(BAND, 'c86536', .76, 0, 49)
    material(BLUE, '60768d', .46, .2, 32)
    material(LOUVER, '634448', .48, .32, 40)
    material(TIMBER, '76544a', .73, 0, 65)
    material('Residence.Column', 'efba81', .64, .03, 36)
    material('Residence.Paver', 'c6927c', .83, 0, 48)
    # 雨篷薄玻璃独立于会在夜间发光的房间窗。
    glass = material('Residence.Canopy', 'acced9', .16, .11)
    glass.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value = .27


def _xy(x, y, a, u, v):
    return (x + cos(a)*u - sin(a)*v, y + sin(a)*u + cos(a)*v)


def _face(b, x, y, z, w, h, mat, side=-1):
    """正对 ±Y 的细杆、压条表面。"""
    l, r = x - w*.5, x + w*.5
    t, u = z - h*.5, z + h*.5
    q = [(l,y,t),(r,y,t),(r,y,u),(l,y,u)]
    b.patch(q if side < 0 else q[::-1], mat)


def _intrados(u):
    return SPRING+RISE-ARCH_R+sqrt(ARCH_R**2-u*u)


@lru_cache(None)
def _arch():
    """3822 灰砖券肩、前凸浅米券脸和贯穿墙厚的券腹，左右各留一半实墩。"""
    b = Mesh()
    top = F2-.25
    trim = 'Stone.Marble'
    # 沿圆弧共用剖面顶点。券脸与洞口一体，前缘出挑 43 mm，下方无封面。
    edge = (trim,'Wall.Ivory',BASE,BASE,trim,trim)
    for i in range(29):
        u = ARCH_HALF*(i/14-1)
        h = _intrados(u)
        k = len(b.v)
        b.v.extend((u,v,z) for v,z in (
            (FRONT-LIP,h),(BACK,h),(BACK,top),(FRONT,top),
            (FRONT,h+.172),(FRONT-LIP,h+.172)))
        if i:
            for j,m in enumerate(edge):
                t = (j+1)%6
                b.face((k-6+j,k-6+t,k+t,k+j),m,j==0)
    for s in (-1,1):
        # 两侧的白券边落至地面，阴影下仍有浅色的洞边和回折面。
        x = s*(ARCH_HALF+JAMB/2)
        b.box(x,(FRONT+BACK)/2,(GROUND+top)/2,JAMB,BACK-FRONT,top-GROUND,BASE)
        b.box(s*(ARCH_HALF+.084),FRONT-LIP/2,(SPRING+GROUND+.172)/2,
              .168,LIP,SPRING+.172-GROUND,trim)
        b.box(s*(ARCH_HALF+.007),(FRONT+BACK)/2,(SPRING+GROUND)/2,
              .018,BACK-FRONT,SPRING-GROUND,trim)
    # 成对立管、管箍与朝前的清扫口，均落在右侧半墩。另有檐下横管折入楼板。
    for dx in (.207,.427):
        x,y = BAY-dx,FRONT-.094
        b.cyl(x,y,(GROUND+2.795)/2,.075,2.795-GROUND,'Metal.White',10)
        b.tube((x,y,2.774),(x,FRONT+.05,2.957),.076,'Metal.White',10)
        for z in (.89,1.689,2.696):
            b.cyl(x,y,z,.085,.042,'Stone.Pearl',10)
        b.tube((x,y,.998),(x,FRONT-.21,.998),.058,'Metal.White',8)
    b.tube((-3.24,FRONT-.049,3.84),(2.20,FRONT-.049,3.84),.035,'Metal.White',8)
    b.tube((2.18,FRONT-.049,3.84),(2.34,FRONT-.049,4.02),.035,'Metal.White',8)
    b.tube((-3.21,FRONT-.049,3.815),(-3.21,FRONT-.049,4.02),.055,'Metal.White',8)
    return b.data('四德园 · 双开间圆拱券与双立管')


def _gallery(b,w,z):
    # C004 内侧瓷面、压顶与外缘滴水。保留晾衣杆，灯居两道桥架之间。
    c=w/2
    b.box(c,5.126,z+.55,w,.031,1.101,'SD.Tile')
    b.box(c,5.246,z+1.142,w,.38,.046,'Stone.Marble')
    b.box(c,5.515,z-.06,w,.278,.082,'Stone.Pearl')
    b.box(c,5.621,z-.115,w,.031,.041,'Stone.Marble')
    for j in range(1,round(w/.8)):
        _face(b,j*w/round(w/.8),5.109,z+.549,.006,1.094,'Stone.Pearl')
    _face(b,c,5.108,z+.566,w,.006,'Stone.Pearl')
    for y in (3.56,4.78):
        b.box(c,y,z+2.714,w,.344,.119,'Metal.Zinc')
        for s in (-1,1):
            b.box(c,y+s*.169,z+2.77,w,.024,.048,'Metal.Aluminium')
        for j in range(16):
            x=(j+.5)*w/16
            b.box(x,y,z+2.637,.04,.429,.038,'Metal.Frame')
            for s in (-1,1):
                b.box(x,y+s*.196,z+2.813,.017,.017,.39,'Metal.Zinc')


@lru_cache(None)
def _straight(closed):
    b=Mesh()
    b.box(0,-4.79,3.74,7.2,.62,.51,BASE)
    for s in (-1,1):
        b.box(s*(BAY-JAMB/2),-4.79,1.83,JAMB,.62,3.33,BASE)
        for i in range(2):
            b.cyl(s*(BAY-.23-.19*i),-5.18,2.05,.067,3.77,'Metal.White',10)
    if closed:
        b.box(0,-4.79,.687,5.72,.42,1.038,'Brick.Slate')
        b.box(0,-4.79,1.232,5.76,.48,.066,'Stone.Pearl')
        for i in range(3):
            b.box((i-1)*1.907,-4.79,2.37,1.855,.086,2.24,'Glass.Recess')
        for i in range(37):
            b.box((i-18)*.158,-5.01,2.37,.034,.054,2.24,'Metal.Black')
        for z in (1.31,2.97,3.45):
            b.box(0,-5.04,z,5.72,.052,.058,'Metal.Black')
        for i in (-1,1):
            b.box(i*.954,-4.86,2.37,.18,.42,2.24,'Wall.Light')
    return b.data('乾德北 · 灰砖窗台铁窗' if closed else '坤德北 · 架空直梁')


def _access(b,hand):
    # 梯厅局部坐标与 _stair 一致。铁闸停放在两侧门垛。
    def box(s,t,z,w,d,h,m):
        b.box(-hand*s,t,z,w,d,h,m)
    box(5.823,2.84,2.87,1.43,2.414,.126,'Stone.Marble')
    box(5.814,2.84,2.793,1.41,2.372,.061,'Metal.Zinc')
    box(5.709,3.317,3.301,.48,1.061,.676,'Metal.White')
    for j in range(11):
        box(5.957,3.317,3.061+j*.045,.032,.94,.018,'Metal.Zinc')
    for s in (-1,1):
        for i in range(5):
            t=2.84+s*(.718+i*.04)
            box(5.431,t,1.311,.085,.023,2.26,'Metal.Aluminium')
            if i<4:
                for z in (.507,1.17,1.833):
                    for k in (-1,1):
                        b.beam((-hand*5.477,t,z+k*.297),(-hand*5.477,t+s*.04,z-k*.297),
                               .017,.032,'Metal.Zinc')
    box(5.452,2.84,2.523,.165,1.964,.081,'Metal.Frame')
    # 绿板面向梯厅内侧。C014 只刻印刷标题与表格，不写个人记录。
    box(4.208,.275,1.665,1.88,.058,.923,'Metal.Aluminium')
    box(4.208,.312,1.665,1.84,.027,.873,'Residence.Log')
    for j in range(17):
        box(3.323+j*.085,.33,1.61,.004,.007,.68,'Residence.Ink')
    for j in range(11):
        box(4.003,.331,1.27+j*.068,1.362,.006,.003,'Residence.Ink')
    for j in range(3):
        box(4.922,.331,1.278+j*.329,.374,.006,.005,'Residence.Ink')


def _notice(name,x,y):
    # S09–11 前面为释义与校训，C064 蓝绿背板。门体保持原样。
    b=Mesh()
    metal='Steel.Brushed'
    for s in (-1,1):
        b.cyl(0,s*1.68,1.08,.041,2.16,metal,12)
        b.ball(0,s*1.68,2.186,.065,metal)
        b.box(0,0,1.39+s*.667,.074,3.38,.073,metal)
        b.box(0,s*.822,1.39,.052,1.609,1.277,'Metal.Teal')
        b.box(-.033,s*.822,1.39,.021,1.569,1.234,'SD.Tile')
        for k in (-1,1):
            b.box(-.049,s*.822,1.39+k*.564,.006,1.421,.009,'Red.Wine')
            b.box(-.049,s*.822+k*.71,1.39,.006,.009,1.137,'Red.Wine')
    b.link(name+' · 作息与宣传栏',x,y)
    nav.block(name+'宣传栏',x,y,.123,3.461,0,2.21)
    def line(text,u,z,w,h,ink):
        lettering(text,x-.06,y+u,z,w,h,.011,ink,font='simhei.ttf',angle=WEST)
    if name in ('尚德园','厚德园'):
        line('宿舍楼楼名释义',.82,1.827,1.143,.107,'Red.Wine')
        line(name,.82,1.49,.545,.137,'Metal.Frame')
        words=('君子哉若人','尚德哉若人') if name=='尚德园' else ('地势坤','君子以厚德载物')
        for i,text in enumerate(words):
            line(text,.82,1.26-.162*i,.097*len(text),.076,'Metal.Frame')
        line('学校精神',-.82,1.808,.624,.106,'Red.Wine')
        for j,text in enumerate(('敢为人先','臻于至善')):
            line(text,-.82,1.52-.322*j,1.19,.216,'Sign.Navy')
    else:
        for s,txt in ((1,'作息时间表'),(-1,'学生宿舍')):
            line(txt,s*.82,1.808,1.08,.15,'Sign.Navy')
            grid=Mesh()
            for i in range(7):
                grid.box(x-.049,y+s*.82,1.+i*.101,.006,1.28,.009,BLUE)
            for i in range(5):
                grid.box(x-.049,y+s*.82+(i-2)*.32,1.302,.006,.009,.6,BLUE)
            grid.link(name+' · 作息表格')


def _services(name,x,y,side):
    # C054/063 墙脚 PE 干管与蓝阀，贴西端灰墙，避开梯口和院路。
    b=Mesh()
    for z in (.46,.831):
        b.tube((x-.173,y-1.38*side,z),(x-.173,y+1.15*side,z),.071,'Metal.Black')
        b.cyl(x-.173,y-1.38*side,z/2,.071,z,'Metal.Black')
        b.cyl(x-.173,y+1.15*side,(z+1.46)/2,.071,1.46-z,'Metal.Black')
        for d in (-.178,.178):
            b.tube((x-.173,y+d-.026,z),(x-.173,y+d+.026,z),.127,'Metal.Blue',12)
        b.tube((x-.173,y-.16,z),(x-.173,y+.16,z),.095,'Metal.Blue')
        b.tube((x-.173,y,z),(x-.402,y,z),.037,'Metal.Blue')
        for j in range(10):
            def v(i): return (x-.408,y+.124*cos(i*pi/5),z+.124*sin(i*pi/5))
            b.tube(v(j),v(j+1),.015,'Metal.Blue',6)
    b.link(name+' · 黑管与闸阀')
    nav.block(name+'墙脚管',x-.2,y,.43,2.98,0,1.51)


def _tanks():
    # C040/044/045 厚德东连桥外、辅路西侧。箱壁冲压方格，四周蓝柱白杆。
    b=Mesh()
    steel='Steel.Brushed'
    for s in (-1,1):
        x=s*3.37
        b.box(x,0,.191,6.31,4.38,.38,'Stone.Granite')
        b.box(x,0,1.88,6.,4.,3.,steel)
        for a,n,d in ((0,6,2),(pi,6,2),(EAST,4,3),(WEST,4,3)):
            for i in range(n):
                for j in range(3):
                    def panel(w,y):
                        return [(*_xy(x,0,a,i+.5-n/2+u*w,-d-y),.88+j+v*w)
                                for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))]
                    b.loft(panel(.483,0),panel(.39,.057),'Metal.Aluminium',cap=False)
                    b.loft(panel(.39,.057),panel(.24,.132),steel)
    for x in (-6.69,0,6.69):
        for s in (-1,1):
            b.box(x,s*2.27,1.922,.136,.136,3.844,'Metal.Frame')
            b.beam((x,0,4.33),(x,s*2.61,3.72),.114,.153,'Metal.Frame')
    for s in (-1,1):
        b.beam((0,0,4.43),(0,s*2.9,3.76),14.38,.052,'Tile.Red')
        for i in range(-56,57):
            b.beam((i*.127,0,4.467),(i*.127,s*2.9,3.797),.041,.034,'Tile.Clay.Cinnabar')
    for a,n,d in ((0,8,3.38),(pi,8,3.38),(EAST,4,7.48),(WEST,4,7.48)):
        span=14.96 if n==8 else 6.76
        for j in range(n+1):
            u=(j/n-.5)*span
            b.box(*_xy(0,0,a,u,-d),.91,.084,.084,1.82,'Metal.Blue')
        for h in (.178,1.43,1.615):
            b.box(*_xy(0,0,a,0,-d),h,span,.043,.042,'Metal.Blue',a)
        for j in range(n*13):
            u=((j+.5)/(n*13)-.5)*span
            b.box(*_xy(0,0,a,u,-d),.903,.03,.03,1.56,'Metal.White')
    b.link('厚德园 · 不锈钢模块水箱与红顶棚',196.46,378.5)
    nav.block('厚德园水箱围栏',196.46,378.5,14.99,6.83,0,4.51)


def _east_detail():
    # A3 小屋、A4 路牌，配电屋只做照片可见的外壳。
    b=Mesh()
    x,y=206.8,169.2
    b.box(x,y,1.68,4.62,3.88,3.36,'Wall.Boundary')
    b.box(x,y,.43,4.67,3.92,.86,'Wall.BrickPier')
    for j in range(31):
        z=.88+j*.079
        for s in (-1,1):
            b.box(x,y+s*1.944,z,4.614,.009,.006,'Stone.Pearl')
            b.box(x+s*2.314,y,z,.009,3.881,.006,'Stone.Pearl')
            for k in range(15):
                b.box(x+s*2.314,y+(k-7)*.242+(j%2)*.121,z+.039,.009,.006,.078,'Stone.Pearl')
    b.box(x+2.35,y-.33,1.184,.079,.93,2.24,TIMBER)
    b.box(x+2.4,y-.33,1.184,.03,.842,2.161,'Wood.Cedar')
    b.ball(x+2.449,y-.637,1.14,.048,'Steel.Brushed')
    b.box(x,y,3.404,5.51,4.73,.184,'Metal.White')
    hip(b,x,y,3.55,5.59,4.826,.562,ribs=.156)
    b.link('东围墙 · A3 白砖配电屋')
    nav.block('东围墙配电屋',x,y,4.83,3.95,0,3.53)
    WHITE='Metal.White'
    x,y=220.9,212.
    b=Mesh()
    b.cyl(x,y,1.628,.061,3.256,WHITE,12)
    b.box(x,y,3.195,1.79,.083,.766,WHITE)
    b.box(x,y+.047,3.281,1.748,.018,.557,'Metal.Blue')
    lettering('湖东路',x,y+.069,3.329,1.279,.304,.013,WHITE,font='simhei.ttf',spacing=1.42,angle=pi)
    lettering('Hudong Lu',x,y+.069,3.087,.715,.068,.01,WHITE,font='arial.ttf',angle=pi)
    b.link('东围墙 · 湖东路蓝牌')
    nav.disk('湖东路牌',x,y,.085,0,3.6)
    # terrain.walls 已有瓦坡与脊。沿东墙实有柱距补两面滴水瓦头。
    b=Mesh()
    for k in range(19):
        for side in (-1,1):
            u=.286+.196*k
            b.tube((u,side*.286,2.354),(u,side*.334,2.318),.043,'Tile.Red',7)
    cap=b.data('湖东 · 红瓦滴水')
    for j in range(78):
        place(cap,'东围墙瓦头',218+5*j/78,474-321*j/78,0,-pi/2+.015575,(1.00386,1,1))




def _gaps(n):
    return {1, n//2-1, n//2, n-2}


def _sides(name):
    return (1,1,-1) if name=='坤德园' else (1,-1)


@lru_cache(None)
def _structure(n):
    b = Mesh()
    w = n*BAY
    c = w/2
    b.box(c,0,GROUND/2,w,10.8,GROUND,'Paving.Ground')
    b.box(c,1.20,3.82,w,.51,.46,'Wall.Ivory')
    b.box(c,2.1,3.829,w,.293,.513,'Wall.Ivory')
    b.box(c,3.82,3.521,w,.084,.088,'Door.Vermilion')
    b.box(c,4.28,3.681,w,.096,.10,'Metal.Aluminium')
    for i in range(n+1):
        u = i*BAY
        b.box(u,1.20,2.01,.49,.55,3.808,'Wall.Ivory')
        b.box(u,1.20,.78,.524,.59,1.24,'Stone.Pearl')
        b.box(u,1.20,.217,.556,.62,.107,'Stone.Basalt')
        if i%3 == 0:
            b.box(u,1.503,1.12,.192,.032,1.86,'Metal.Teal')
    # 临院金属栏牢固落在首层铺面，按通行跨断开。
    for j in range(n):
        if j in _gaps(n):
            continue
        x = (j+.5)*BAY
        b.box(x,5.297,1.162,BAY,.052,.055,'Metal.Aluminium')
        b.box(x,5.297,.273,BAY,.034,.035,'Metal.Zinc')
        for k in range(20):
            t = x-BAY/2+k*.18
            if k%10:
                for side in (-1,1):
                    _face(b,t,5.297+side*.010,.71,.022,.88,'Metal.Aluminium',side)
            else:
                b.box(t,5.297,.673,.043,.044,1.01,'Metal.Zinc')
    # 分户墙随门窗实例，202 二层单独排轴。
    count,bay=16,w/16
    for i in range(n):
        x=(i+.5)*BAY
        b.box(x,1.46,3.8,.36,7.35,.46,'Wall.Ivory')
        b.box(x,2.10,3.56,.68,.17,.06,'Light.Cornice')
    for z in LEVELS:
        b.box(c,0,z-.125,w,10.82,.25,'Tile.Ivory')
        b.box(c,-5.195,z-.085,w,.46,.264,BRICK)
        b.box(c,5.285,z+.47,w,.29,1.252,'Wall.Honey')
        b.box(c,5.355,z+1.112,w,.383,.091,'Wall.Light')
        b.box(c,5.237,z-.357,w,.439,.427,BAND)
        b.box(c,5.218,z-.605,w,.466,.067,'Wall.Ivory')
        # 外廊晾衣杆：单根横向不锈钢圆管，细直吊杆固定在上层边梁底面。
        rail_y, rail_z = 5.17, z + 2.18
        b.tube((0,rail_y,rail_z),(w,rail_y,rail_z),.019,'Steel.Brushed',24)
        for j in range(2*count):
            u = (j+.5)*bay/2
            b.tube((u,rail_y,rail_z),(u,rail_y,z+2.62),.008,'Steel.Brushed',10)
        _gallery(b,w,z)
        b.box(c,4.27,z+3.013,w,.098,.065,'Metal.Aluminium')
    b.box(c,0,ROOF-.105,w,10.85,.21,'Stone.Pearl')
    b.box(c,5.222,ROOF-.34,w,.45,.27,BAND)
    # V01_f06 四面瓦垄在四条斜脊收头，浅灰内槽比圈脊低 1.13 m。
    rw,rd,inset = w+.54,11.92,3.37
    hip(b,c,0,ROOF+.118,rw,rd,1.194,inset=inset,ribs=.264,well=True)
    iw,idp = rw-2*inset,rd-2*inset
    b.box(c,0,ROOF+.144,iw,idp,.085,'Bridge.Paver')
    for s in (-1,1):
        b.box(c,s*idp/2,ROOF+.722,iw,.144,1.173,'Tile.Grey')
        b.box(c+s*iw/2,0,ROOF+.722,.144,idp,1.173,'Tile.Grey')
        b.box(c,s*(idp/2-.16),ROOF+.193,iw-.16,.113,.013,'Bridge.Rib')
    for i in range(1,n):
        b.box(c+iw*(i/n-.5),0,ROOF+.19,.021,idp-.46,.01,'Bridge.Rib')
    return b.data('四德园 · %d跨 · 架空层与红坡顶内槽'%n)


def _wingtip(b,hand):
    """8785/A38：端梯塔外侧退进一面山墙。顶层向外放脚，斜压檐末端微扬。"""
    def slab(profile,front,back,m):
        # 剖面按 (向外距离, 标高) 逆时针，镜像时保持两端封面法线向外。
        row = profile[::-1] if hand>0 else profile
        b.loft([(hand*u,front,z) for u,z in row],[(hand*u,back,z) for u,z in row],m)
    # 斜檐在红瓦框端部收头，外角伸出 0.74 m。仅上部外挑，首层紧贴原轮廓。
    slope = 1.194/3.37
    edge = [(RETURN,ROOF+1.394),(2.59,ROOF+1.312),
            (5.36,ROOF+.095+.60*slope),(5.72,ROOF+.191),(5.94,ROOF+.218),(6.14,ROOF+.353)]
    b.box(hand*(RETURN+HALF)/2,(RECESS+CORE)/2,F2/2,HALF-RETURN,CORE-RECESS,F2,BASE)
    b.box(hand*(RETURN+HALF)/2,(RECESS+CORE)/2,.175,HALF-RETURN+.04,CORE-RECESS+.04,.35,'Stone.Basalt')
    slab([(RETURN,F2),(HALF,F2),(HALF,ROOF-3.23),(5.61,ROOF-1.59),
          (5.89,ROOF-.34),(6.14,ROOF+.353),*edge[-2::-1]],RECESS,CORE,BRICK)
    for (u,h),(v,k) in zip(edge,edge[1:]):
        slab([(u,h),(v,k),(v,k+.148),(u,h+.148)],RECESS-.08,CORE+.042,'Tile.Grey')
        slab([(u,h+.148),(v,k+.148),(v,k+.174),(u,h+.174)],RECESS-.096,CORE+.053,'Stone.Pearl')
    # 白色端管沿短墙背靠灰砖，末段向外折入檐下。
    u,v = hand*4.74,RECESS-.083
    b.cyl(u,v,(ROOF-.15)/2,.056,ROOF-.15,'Metal.White',10)
    b.tube((u,v,ROOF-.17),(u+hand*.77,v,ROOF-.11),.055,'Metal.White',9)
    b.tube((u+hand*.75,v,ROOF-.11),(u+hand*.75,RECESS+.032,ROOF-.11),.055,'Metal.White',9)
    for z in (1.15,5.,9.,13.,17.,20.):
        b.box(u,v,z,.137,.18,.041,'Metal.Aluminium')


# 梯塔局部 s 向院内，t 自端墙向楼身。上下行两跑只在两端平台相连。
FOOT, TURN, LOBBY = 3.327, -.082, 4.14
WALL, T0 = -1.52, .24


def _flight_width(link):
    return 1.45 if link else 2.56


def _runs(link):
    """每跑返回起止坐标、踏面数和标高。建模与可行走面用同一组分点。"""
    width = _flight_width(link)
    for i,(z0,z1) in enumerate(zip((GROUND,)+LEVELS,LEVELS)):
        mid = (z0+z1)*.5
        for j,(a,c,lo,hi) in enumerate(((FOOT,TURN,z0,mid),(TURN,FOOT,mid,z1))):
            t = T0+width/2+j*(width+.18)
            yield i,j,width,t,a,c,lo,hi,12 if not i else 10


@lru_cache(None)
def _stair(hand, east, link):
    """沿用原端面窄窗、蓝灰凸窗及山墙翘檐。坤德中栋东端另留南桥通道。"""
    b = Mesh()
    crown = ROOF+1.69
    c,w = (RETURN-HALF)*hand/2,RETURN+HALF
    def box(s,t,z,ds,dt,h,m):
        b.box(-hand*s,t,z,ds,dt,h,m)
    _wingtip(b,hand)
    _access(b,hand)
    # 只封外围，满层楼板在梯段投影内完全断开。
    b.box(c,CORE/2,GROUND/2,w,CORE,GROUND,'Paving.Ground')
    b.box(c,.12,F2/2,w,.24,F2,BASE)
    b.box(c,.118,.175,w+.025,.27,.35,'Stone.Basalt')
    for l,r in ((-HALF,-4.71),(-3.57,RETURN)):
        b.box((l+r)*hand/2,.12,(F2+crown)/2,r-l,.24,crown-F2,BRICK)
    x = -4.14*hand
    for f,z in enumerate(LEVELS):
        pane(b,x,.206,z+1.26,1.14,1.47,2,'Glass.Window' if f%2 else 'Glass.Study',th=.05)
        b.box(x,.092,z+.621,1.14,.164,1.215,'Wall.Light')
        b.box(x,.12,z+2.985,1.14,.24,.51,BRICK)
        b.box(x,.048,z+1.218,1.23,.28,.107,'Clay.Trim')
    b.box(x,.12,(crown+ROOF)/2,1.14,.24,crown-ROOF,BRICK)
    stop = 3.48 if link else CORE
    box(-1.62,stop/2,crown/2,.2,stop,crown,BRICK)
    box(.775,CORE-.13,crown/2,4.99,.26,crown,BRICK)
    # 楼梯靠背墙的转角凸窗与百叶。
    for f,z in enumerate((GROUND,)+LEVELS):
        x = hand*(RETURN+.157)
        b.box(x,1.568,z+1.063,.314,1.738,1.192,BLUE)
        b.box(x,1.568,z+2.826,.315,1.738,.136,BLUE)
        for v in (.765,2.371):
            b.box(x,v,z+2.201,.315,.137,1.14,BLUE)
        b.box((RETURN+.203)*hand,1.568,z+2.19,.087,1.48,1.135,
              'Glass.Sky' if f in (2,5) else 'Glass.Span')
        b.box((RETURN+.274)*hand,1.568,z+2.19,.084,.058,1.14,'Metal.Frame')
    b.box((RETURN+.014)*hand,3.916,ROOF+.541,.048,1.04,.792,'Vent.Brown')
    for k in range(8):
        b.box((RETURN+.05)*hand,3.916,ROOF+.212+.091*k,.09,1.04,.026,LOUVER)

    # 首层由庭院入梯，二至六层东端由连桥入梯，西端为防护窗。
    for f,z in enumerate((GROUND,)+LEVELS):
        h = (LEVELS[f] if f<5 else ROOF)-z
        mat = BRICK if f else BASE
        for l,r in ((0,1.91),(3.77,CORE)):
            box(5.29,(l+r)*.5,z+h/2,.22,r-l,h,mat)
        box(5.29,2.84,z+(h+2.42)/2,.22,1.86,h-2.42,mat)
        for t in (1.956,3.724):
            box(5.29,t,z+1.21,.268,.092,2.42,'Metal.Frame')
        box(5.29,2.84,z+2.36,.265,1.728,.125,'Metal.Frame')
        if f and not east:
            box(5.29,2.84,z+1.174,.09,1.7,2.348,'Glass.Study')
            box(5.29,2.84,z+.474,.24,1.78,.948,BRICK)
            box(5.29,2.84,z+1.61,.143,.047,1.41,'Metal.Frame')
        if f:
            box((FOOT+HALF)/2,CORE/2,z-.115,HALF-FOOT,CORE,.23,'Tile.Ivory')
            box(4.2,CORE,z-.024,1.922,.19,.059,'Stone.Pearl')
        box(LOBBY,2.84,z+h-.297,.211,1.176,.067,'Light.Room')
    if link:
        # 让出中栋的南桥通道，短侧墙与翘檐根部之间净宽 1.39 m。
        box((FOOT+WALL)/2,3.4,ROOF/2,FOOT-WALL,.16,ROOF,'Tile.Ivory')
        box(-1.62,4.64,F2/2,.2,2.32,F2,BASE)
        box(-3.56,1.32,(ROOF+F2)/2,3.68,.16,ROOF-F2,BRICK)
        for z in LEVELS:
            box((FOOT-1.72)/2,4.51,z-.115,FOOT+1.72,2.06,.23,'Tile.Ivory')
            box(-3.56,3.055,z-.115,3.68,3.63,.23,'Tile.Ivory')
            for l,r in ((1.24,1.99),(3.69,RECESS)):
                box(-5.29,(l+r)/2,z+1.62,.22,r-l,STOREY,BRICK)
            box(-5.29,2.84,z+2.785,.22,1.7,.91,BRICK)
            box(-3.556,3.5,z+2.908,.687,.145,.062,'Light.Room')
        box(-3.56,3.055,ROOF-.118,3.68,3.63,.236,'Stone.Pearl')
        hip(b,3.56*hand,3.055,ROOF+.109,4.027,4.01,.868,ribs=.263)
    for i,j,width,t,a,d,lo,hi,count in _runs(link):
        run,rise = (d-a)/count,(hi-lo)/count
        if not j:
            box((TURN+WALL)/2,T0+width+.09,hi-.111,TURN-WALL,2*width+.18,.222,'Tile.Ivory')
            ceiling = (LEVELS[i]+LEVELS[i+1])/2-.222 if i<4 else ROOF-.206
            box(-.86,T0+width+.09,ceiling-.031,.156,1.057,.058,'Light.Room')
        for k in range(count):
            h = lo+(k+1)*rise
            box(a+(k+.5)*run,t,h-.134,abs(run),width,.268,'Stone.Marble')
            box(a+(k+.128)*run,t,h+.002,.038,width-.073,.004,'Stone.Granite')
        def pt3(s,v,z):
            return (-hand*s,v,z)
        # 斜底、内侧两道独立金属扶手和防坠竖杆。
        b.beam(pt3(a,t,lo-.143),pt3(d,t,hi-.143),width,.184,'Stone.Pearl')
        rail = t+(1-2*j)*(width/2+.029)
        for dh in (.39,1.042):
            b.beam(pt3(a,rail,lo+dh),pt3(d,rail,hi+dh),.059,.054,'Steel.Brushed')
        for k in range(count+1):
            box(a+run*k,rail,lo+rise*k+.486,.033,.033,1.072,'Metal.Frame')
    # 封首层回程梯底，顶层封上行尽端，楼层间无横跨封板。
    width = _flight_width(link)
    box(FOOT-.067,T0+1.5*width+.18,1.283,.134,width,2.566,BASE)
    box(FOOT-.067,T0+width/2,LEVELS[-1]+.517,.134,width,1.034,BRICK)
    box(FOOT-.067,T0+width/2,LEVELS[-1]+1.061,.184,width,.061,'Steel.Brushed')
    b.box(c,CORE/2,ROOF-.103,w,CORE,.206,'Stone.Pearl')
    b.box(c,CORE/2,ROOF+.265,w,CORE,.53,BRICK)
    b.box(c,CORE/2,crown-.69,w+.074,CORE+.074,.97,'Wall.Light')
    b.box(c,CORE/2,crown-.127,w+.18,CORE+.18,.246,'Tile.Grey')
    hip(b,c,CORE/2,crown+.095,w+.58,CORE+.54,.89,inset=2.51,ribs=.243)
    return b.data('四德园 · 翘檐端梯 %d %s'%(hand,'双桥' if link else '东' if east else '西'))


@lru_cache(None)
def _seal(num):
    b = Mesh()
    p = ring(0,0,.317,28)
    for (u,h),(v,k) in zip(p,p[1:]+p[:1]):
        _segment(b,u,h,v,k,.037)
    # A29 数字圆章与云尾。数字以直、曲笔复用，避免额外字体。
    lines = {
        1:[(-.07,.088),(.012,.157),(.012,-.154)],
        2:[(-.11,.075),(-.069,.146),(.038,.156),(.10,.088),(.078,.016),(-.108,-.139),(.126,-.139)],
        3:[(-.104,.101),(-.046,.16),(.059,.145),(.108,.084),(.041,.015),(-.022,.007),
           (.058,-.005),(.113,-.075),(.053,-.152),(-.059,-.146),(-.12,-.085)]
    }
    for line in (lines[num], [(-.26,-.456),(.08,-.44),(.252,-.409),(.352,-.349),(.41,-.273),
              (.542,-.226),(.66,-.295),(.635,-.412),(.534,-.432),(.47,-.376),(.536,-.323)],
              [(.02,-.49),(.36,-.476),(.484,-.444)]):
        for p,q in zip(line,line[1:]):
            _segment(b,*p,*q,.041)
    return b.data('四德园 · 圆章 %d'%num)


def _segment(b,x,z,u,h,w):
    d = w*.5 / ((u-x)**2+(h-z)**2)**.5
    a,c = (h-z)*d,(x-u)*d
    b.patch([(x+a,-.026,z+c),(u+a,-.026,h+c),(u-a,-.026,h-c),
             (x-a,-.026,z-c)],'Gold.Letters')


def _tower(x,y,a,hand,name,num,num_bays):
    east = a==EAST
    link = east and name=='坤德园' and num==2
    title = f'{name}{num}栋'+('东梯' if east else '西梯')
    def loc(s,t):
        return _xy(x,y,a,-hand*s,t)
    def block(tag,s,t,ds,dt,low=0,high=ROOF):
        nav.block(title+tag,*loc(s,t),ds,dt,low,high,a)
    def floor(tag,s,t,ds,dt,z):
        nav.upper_deck(title+tag,'landing',rect(*loc(s,t),ds,dt,a),z)
    place(_stair(hand,east,link),title,x,y,0,a)
    lettering('贵港市高级中学学生宿舍日志表',*loc(4.208,.338),2.017,1.5,.076,.008,
              'Residence.Ink',font='simhei.ttf',angle=a+pi)
    lettering('文明宿舍评比结果',*loc(4.208+hand*.712,.338),1.874,.36,.048,.006,
              'Residence.Ink',font='simhei.ttf',angle=a+pi)
    for j in range(5):
        lettering('  '.join(str((6-j)*100+i) for i in range(1,17)),
                  *loc(4.208-hand*.205,.338),1.91-.136*j,1.34,.036,.005,
                  'Residence.Ink',font='arialbd.ttf',spacing=1.095,angle=a+pi)
    for t in (2.072,3.608):
        block('折叠铁闸',5.431,t,.13,.243,.17,2.47)
    if not east:
        _services(title,x,y,hand)
    block('端墙',1.84,.12,7.12,.24)
    block('梯背',-1.62,1.74 if link else 2.9,.20,3.48 if link else CORE)
    block('内墙',.775,CORE-.13,4.99,.26)
    block('凸窗',-RETURN-.16,1.568,.32,1.738,.635)
    block('翼角端墙',-(RETURN+HALF)/2,(RECESS+CORE)/2,HALF-RETURN+.04,CORE-RECESS+.04)
    block('落水管',-4.74,RECESS-.083,.137,.18)
    for l,r in ((0,2.002),(3.678,CORE)):
        block('侧门框',5.29,(l+r)/2,.266,r-l)
    if not east:
        block('防护窗',5.29,2.84,.24,1.78,F2)
    nav.deck(title+'首层','arcade',rect(*loc(1.84,CORE/2),7.12,CORE,a),GROUND)
    nav.opening(title+'庭院门',loc(5.29,2.002),loc(5.29,3.678),GROUND,2.29)
    width = _flight_width(link)
    divider = T0+width+.09
    block('双跑扶手',(FOOT+TURN)/2,divider,FOOT-TURN+.04,.18)
    block('底层梯下',FOOT-.067,T0+1.5*width+.18,.134,width,0,2.566)
    block('顶层护栏',FOOT-.067,T0+width/2,.134,width,LEVELS[-1],LEVELS[-1]+1.10)
    if link:
        block('侧通廊',(FOOT+WALL)/2,3.4,FOOT-WALL,.16)
        block('侧通廊底墙',-1.62,4.64,.2,2.32,0,F2)
        block('南桥侧墙',-3.56,1.32,3.68,.16,F2)
        for l,r in ((1.24,1.99),(3.69,RECESS)):
            block('南桥门框',-5.29,(l+r)/2,.22,r-l,F2)
    for f,z in enumerate(LEVELS,2):
        tag = str(f)+'层'
        floor(tag+'梯厅',(FOOT+HALF)/2,CORE/2,HALF-FOOT,CORE,z)
        nav.opening(title+tag+'外廊',loc(3.27,CORE),loc(5.13,CORE),z,2.86)
        if east:
            nav.opening(title+tag+'桥口',loc(5.29,2.002),loc(5.29,3.678),z,2.29)
        if link:
            floor(tag+'侧通廊',(FOOT-1.72)/2,4.51,FOOT+1.72,2.06,z)
            floor(tag+'南桥厅',-3.56,3.055,3.68,3.63,z)
            nav.opening(title+tag+'南桥口',loc(-5.29,1.99),loc(-5.29,3.69),z,2.33)
            nav.upper_routes({title+tag+'南北桥互通':[loc(s,t) for s,t in (
                (-5.93,2.84),(-3.65,2.84),(-3.65,4.13),(LOBBY,4.13),(LOBBY,2.84),(5.93,2.84))]},z)
    ascent = [loc(6.32,2.84),loc(LOBBY,2.84)]
    for i,j,width,t,p,q,lo,hi,count in _runs(link):
        tag = f'{i+1}至{i+2}层'
        if not j:
            floor(tag+'折返台',(TURN+WALL)/2,divider,TURN-WALL,2*width+.18,hi)
        faces = []
        for k in range(count):
            u,v = (p+(q-p)*r/count for r in (k,k+1))
            z = lo+(hi-lo)*(k+1)/count
            faces.append([(*xy,z) for xy in rect(*loc((u+v)/2,t),abs(v-u),width,a)])
        nav.upper_surface(title+tag+('回程' if j else '首跑'),'stairs',faces)
        ascent.extend((loc(-.801 if j else LOBBY,t),loc(LOBBY if j else -.801,t)))
    ascent.append(loc(LOBBY,CORE+1.26))
    nav.routes({title+'庭院登六层':ascent})
    nav.upper_routes({title+'六层下庭院':ascent[::-1]},LEVELS[-1])
    if not east and num==1:
        nav.teleport(name+'西梯入口',(*ascent[0],PAVE),(*loc(LOBBY,2.84),1.68))
        nav.teleport(name+'二层梯厅',(*loc(LOBBY,2.84),F2),(*loc(LOBBY,CORE+4),F2+1.49))
    pos = _xy(x,y,a,-hand*.61,-.032)
    for i,char in enumerate(name):
        lettering(char,*pos,12.266-i*1.24,.718,.828,.085,angle=a)
    place(_seal(num),name+' · 楼号',*pos,8.712,a)


def _arcade(x,y,a,n,label):
    """由同一局部坐标发出可见实例、首层面、柱脚和所有栏杆断口。"""
    def loc(u,v):
        return _xy(x,y,a,u,v)
    place(_structure(n),label+' · 拱廊与坡顶',x,y,0,a)
    w = n*BAY
    nav.block(label+'外廊护墙',*loc(w/2,5.31),w,.347,F2,20.2,a)
    for f,z in enumerate(LEVELS,2):
        nav.upper_routes({label+f'栋{f}层双梯外廊':[loc(-2.96,LOBBY),loc(w+2.96,LOBBY)]},z)
    nav.deck(label+'架空铺面','arcade',rect(*loc(w/2,0),w,HALF*2,a),GROUND)
    # 两个原开间共用一座圆券，按左右通行带分别登记，保留每个开间的独立横穿采样。
    y0 = (FRONT+BACK)/2
    depth = BACK-FRONT+LIP
    for j in range(0,n,2):
        c = (j+1)*BAY
        # C067 由 S06 越横街看坤德北翼，限西段。C076/077 乾德北端保留中部穿行。
        closed=label=='乾德园2' and j in (0,2,8,10)
        straight=closed or (label=='坤德园3' and j>=8)
        shape=_straight(closed) if straight else _arch()
        tag='铁窗半墙' if closed else '直梁' if straight else '圆拱券'
        place(shape,label+' · '+tag+str(j//2+1),*loc(c,0),0,a)
        left,right=c-ARCH_HALF+.002,c+ARCH_HALF-.002
        if closed:
            nav.block(label+'半墙铁窗',*loc(c,y0),right-left,depth,GROUND,F2,a)
        else:
            for k,(lo,hi) in enumerate(((left,c),(c,right))):
                nav.opening(label+('梁下' if straight else '拱门')+str(j+k+1),loc(lo,y0),loc(hi,y0),GROUND,
                            (3.485 if straight else SPRING)-GROUND)
            nav.block(label+('直梁' if straight else '券肩'),*loc(c,y0-LIP/2),right-left,depth,
                      3.485 if straight else SPRING,F2,a)
        nav.block(label+'双立管',*loc(c+BAY-.317,FRONT-.105),.39,.21,GROUND,2.96,a)
    for j in range(n+1):
        u = j*BAY
        nav.block(label+'柱础',*loc(u,1.20),.556,.62,.11,3.9,a)
        if not j%2:
            l,r = max(0,u-JAMB-.002),min(w,u+JAMB+.002)
            nav.block(label+'券柱',*loc((l+r)/2,y0-LIP/2),r-l,depth,GROUND,F2,a)
        if j == n:
            continue
        if j in _gaps(n):
            if j-1 not in _gaps(n):
                end = u+(2 if j+1 in _gaps(n) else 1)*BAY
                nav.opening(label+'廊口%d'%(j+1),loc(u+.025,5.297),loc(end-.025,5.297),GROUND,3.39)
        else:
            nav.block(label+'栏',*loc(u+BAY/2,5.297),BAY,.052,GROUND,1.19,a)


def _wing(name,num,x,y,n,side):
    east = x+2*CORE+n*BAY
    _tower(x,y,WEST,side,name,num,n)
    _tower(east,y,EAST,-side,name,num,n)
    _arcade(x+CORE if side>0 else east-CORE,y,0 if side>0 else pi,n,name+str(num))


@lru_cache(None)
def _bridges():
    # A34 每层三大跨；8.3s 临东面另有半跨竖肋。底层开口连续通往东区辅路。
    b = Mesh()
    b.box(0,0,GROUND/2,GAP,3.74,GROUND,'Paving.Ground')
    for i in (-1,1):
        for j in (-1,1):
            u,v = i*GAP/6,j*1.568
            b.box(u,v,2.047,.522,.565,4.094,BASE)
            b.box(u,v,.221,.604,.641,.235,'Stone.Slate')
            b.box(u,v,(ROOF+F2)/2,.491,.50,ROOF-F2+.818,BRICK)
    for f in range(5):
        z = F2+f*STOREY
        b.box(0,0,z-.116,GAP,3.568,.232,'Wall.Light')
        # 板端独立实例的单精度变换有微缝，压条两侧搭接 42 mm。
        for side in (-1,1):
            b.box(side*GAP/2,0,z-.009,.084,2.74,.024,'Stone.Pearl')
        for side in (-1,1):
            b.box(0,1.643*side,z+.345,GAP,.298,1.513,BRICK)
            b.box(0,1.672*side,z+1.114,GAP,.32,.068,'Wall.Honey')
            b.box(0,1.674*side,z-.391,GAP,.316,.068,'Clay.Trim')
        for i in (-1,0,1):
            b.box(i*GAP/3,.17,z+2.921,.373,.20,.072,'Light.Cornice')
        for u in (-GAP/3,GAP/3):
            b.box(u,1.687,z+1.937,.264,.36,1.854,'Wall.Honey')
    b.box(0,0,ROOF-.144,GAP,3.601,.288,'Stone.Pearl')
    for side in (-1,1):
        b.box(0,1.68*side,ROOF+.187,GAP,.323,1.074,BRICK)
        b.box(0,1.68*side,ROOF+.745,GAP,.389,.099,'Tile.Grey')
    return b.data('四德园 · 三跨五层连桥')


def _bridge(name,x,y):
    place(_bridges(),name+' · 东连桥',x,y,0,WEST)
    nav.deck(name+'桥下','arcade',rect(x,y,3.74,GAP),GROUND)
    for f,z in enumerate(LEVELS,2):
        tag = name+str(f)+'层连桥'
        nav.upper_deck(tag,'gallery',rect(x,y,3.568,GAP),z)
        # 坤德园南庭北端到中栋，须从南桥厅绕过梯井，在北侧接回中栋外廊。
        south,north=y-PITCH/2,y+PITCH/2
        ex=x-4.52
        path=[(ex,south+LOBBY),(x,south+LOBBY)]
        if name=='坤德园':
            path.extend([(x,north-3.65),(x-1.29,north-3.65),(x-1.29,north+LOBBY)])
            end_y=north+LOBBY
        else:
            end_y=north-LOBBY
            path.append((x,end_y))
        path.append((ex,end_y))
        nav.upper_routes({tag:path},z)
        nav.teleport(tag,(x,south+LOBBY,z),(x,north-HALF,z+1.51))
        for side,v in (('南',south+HALF),('北',north-HALF)):
            nav.opening(tag+side+'接缝',(x-.826,v),(x+.826,v),z,2.29)
    for s in (-1,1):
        for j in (-1,1):
            nav.block(name+'桥柱',x+s*1.568,y+j*GAP/6,.50,.491,F2,ROOF)
        nav.block(name+'桥栏',x+s*1.637,y,.36,GAP,F2-.41,ROOF)
    for side in (-1,1):
        for j in (-1,1):
            nav.block(name+'桥座',x+side*1.568,y+j*GAP/6,.641,.604,0,4.094)
    for idx,(l,r) in enumerate(((-GAP/2+.09,-GAP/6-.302),(-GAP/6+.302,GAP/6-.302),
                                (GAP/6+.302,GAP/2-.09))):
        nav.opening(name+'连桥下%d'%(idx+1),(x,y+l),(x,y+r),GROUND,F2-.425-GROUND)


@lru_cache(None)
def _portal():
    """A28、A32、A36、A37 的挑梁、后退门房和两端廊口。局部 +Y 入院。"""
    b = Mesh()
    for side in (-1,1):
        for t in (4.25,7.45):
            b.box(t*side,.36,1.679,.62,.72,3.29,BRICK)
            b.box(t*side,.36,.168,.644,.763,.258,'Stone.Slate')
            b.box(t*side,.36,3.135,.666,.743,.122,'Wall.Honey')
            b.box(t*side,1.983,3.444,.58,3.177,.434,BRICK)
            b.box(t*side,1.983,3.221,.54,3.155,.053,'Wall.Light')
        # U09 侧廊红棕色竖条，中央整跨留空。
        for j in range(9):
            b.box(side*(4.648+.299*j),.361,1.66,.09,.245,3.097,'Red.Grille')
        b.box(side*5.848,.361,.121,2.574,.29,.137,'Stone.Basalt')
        b.box(side*7.316,.402,3.714,5.569,.792,1.054,BRICK)
        b.box(side*7.316,.402,4.248,5.569,.853,.073,'Clay.Sill')
        # 两侧门房分开做，双面留真实窗洞、窗台，中央为贯通的门厅。
        c = 4.652*side
        b.box(c,4.891,.586,6.196,3.588,1.10,BASE)
        b.box(c,4.891,2.973,6.196,3.588,.896,BASE)
        b.box(side*1.75,4.891,1.83,.392,3.588,1.42,BASE)
        b.box(side*7.56,4.891,1.83,.38,3.588,1.42,BASE)
        for t,w in ((.678,.57),(2.905,1.34),(5.343,.966)):
            b.box(side*(t+1.55),4.891,1.83,w,3.588,1.42,BASE)
        for u in (3.15,5.76):
            for v in (3.244,6.539):
                b.box(u*side,v,1.827,1.296,.058,1.438,'Glass.Window')
                for dx in (-.616,0,.616):
                    b.box(u*side+dx,v,1.827,.059,.145,1.427,'Metal.Frame')
                for z in (1.115,2.192,2.518):
                    b.box(u*side,v,z,1.307,.161,.059,'Metal.Frame')
                b.box(u*side,v,1.111,1.418,.436,.088,'Stone.Pearl')
        # 门斗内侧浅石压边，暗处仍能分辨窗台、窗楣与门框。
        for u in (3.15,5.76):
            for v in (3.084,6.704):
                for dx in (-.682,.682):
                    b.box(u*side+dx,v,1.827,.088,.152,1.514,'Stone.Granite')
                b.box(u*side,v,2.559,1.48,.177,.086,'Stone.Pearl')
        b.box(1.559*side,3.097,1.51,.118,.169,2.93,'Stone.Pearl')
        b.box(1.88*side,3.022,2.115,.186,.101,.392,'Light.Cornice')
        # 固定在打开位置的玻璃门扇与门把手。
        for v in (3.142,6.63):
            b.box(side*1.497,v,1.35,.109,.168,2.648,'Metal.Frame')
        b.box(side*1.382,3.851,1.193,.051,1.357,2.301,'Glass.Recess')
        b.box(side*1.378,4.535,1.193,.108,.078,2.306,'Metal.Frame')
        b.box(side*1.3,4.289,1.219,.046,.044,.574,'Metal.Aluminium')
        b.box(side*1.481,3.836,.072,.272,1.507,.054,'Stone.Charcoal')
        b.box(side*1.481,3.836,2.353,.272,1.507,.084,'Metal.Frame')
    b.box(0,.351,4.345,9.077,.795,2.317,'Wall.Honey')
    b.box(0,.351,5.656,9.144,.856,.377,BLUE)
    b.box(0,.351,5.87,9.223,.926,.079,'Stone.Pearl')
    b.box(0,.396,3.162,7.903,.73,.069,'Wall.Light')
    b.box(0,4.891,3.181,3.128,3.586,.492,BASE)
    b.box(0,3.076,2.999,3.28,.201,.111,'Stone.Pearl')
    for v in (3.14,6.63):
        b.box(0,v,2.658,3.074,.061,.606,'Glass.Sky')
        b.box(0,v,2.658,.062,.129,.615,'Metal.Frame')
        for z in (2.363,2.928):
            b.box(0,v,z,3.102,.163,.087,'Metal.Frame')
    b.box(0,4.891,3.735,15.5,3.588,.696,BRICK)
    b.box(0,4.891,4.102,15.738,3.791,.179,'Stone.Granite')
    b.box(0,1.906,3.946,15.48,2.327,.19,'Stone.Pearl')
    for v in (1.804,4.89):
        b.box(0,v,2.879 if v>3 else 3.829,.81,.192,.07,'Light.Cornice')
    # 半透明顶板、六榀钢牛腿和驳接爪。上表面向街侧排水。
    b.box(0,-1.284,3.779,9.46,.119,.13,BLUE)
    for j in range(6):
        u = (j-2.5)*1.845
        b.box(u,-.091,3.724,.293,.116,.456,BLUE)
        b.beam((u,-.15,3.784),(u,-1.443,3.774),.126,.139,BLUE)
        b.beam((u,-.14,3.546),(u,-.759,3.777),.076,.066,'Metal.Frame')
        for v in (-.25,-1.212):
            for sign in (-1,1):
                b.beam((u,v,3.829),(u+sign*.136,v,3.971+.047*v),.03,.031,'Metal.Aluminium')
                b.cyl(u+sign*.136,v,3.997+.047*v,.04,.058,'Metal.Zinc',8)
        if j != 5:
            a,d = u+.009,u+1.836
            b.patch([(a,-1.536,3.913),(d,-1.536,3.913),(d,-.068,3.982),(a,-.068,3.982)],
                    'Residence.Canopy')
            b.box(u+.9225,-1.537,3.91,1.838,.021,.035,'Metal.Zinc')
    # 门额用实体分缝，保留 GLB 近看时的错缝砖纹。
    for j in range(29):
        z = 3.224+j*.079
        _face(b,0,-.048,z,9.07,.006,'Wall.Seam')
        for k in range(33):
            u = (k-16)*.272 + (.068 if j%2 else -.068)
            _face(b,u,-.049,z+.0395,.005,.072,'Wall.Seam')
    return b.data('四德园 · 门房 · 六榀钢挑梁玻璃雨篷')


def _gate(name,x,y):
    if '北庭' not in name:
        _notice(name,x-1.22,y+5.785)
    place(_portal(),name+' · 西院门',x,y,0,WEST)
    for j,char in enumerate(name[:3]):
        lettering(char,x-.094,y-(j-1)*1.796,4.742,.718,.828,.085,angle=WEST)
    for s in (-1,1):
        for t in (4.25,7.45):
            nav.block(name+'门柱',x+.36,y+s*t,.763,.644,0,3.283)
        nav.block(name+'竖栅',x+.361,y+s*5.848,.29,2.574,0,3.184)
        nav.block(name+'值班房',x+4.891,y+s*4.652,3.588,6.196,0,4.19)
        nav.block(name+'门框',x+4.891,y+s*1.497,3.656,.109,0,2.674)
        nav.block(name+'开扇',x+3.854,y+s*1.399,1.465,.244,0,2.365)
        nav.opening(name+('南侧廊' if s<0 else '北侧廊'),(x+.36,y+s*7.772),
                    (x+.36,y+s*10.08),PAVE,3.149)
    nav.opening(name+'西院门',(x+.36,y+3.928),(x+.36,y-3.928),PAVE,3.089)
    nav.opening(name+'门厅',(x+3.848,y+1.277),(x+3.848,y-1.277),PAVE,2.281)
    nav.teleport(name,(x-3.08,y,PAVE),(x+1,y,3.61))


@lru_cache(None)
def _tree(seed):
    """A30 支架与 A34 的高分枝庭荫树，复用 foliage 的立体簇叶。"""
    b = Mesh()
    rng = Random(seed*199+561)
    b.tube((0,0,-.18),(.012,.018,1.18),.125,'Wall.Light',8,.108)
    b.tube((.012,.018,1.18),(-.07,.03,3.14),.111,'Wood.Shadow',8,.071)
    for i in range(3):
        t = i*2*pi/3
        b.tube((.689*cos(t),.689*sin(t),-.04),(.11*cos(t),.11*sin(t),1.677),
               .034,'Wood.Rose',6)
    b.cyl(0,0,1.686,.155,.08,'Metal.Frame',8)
    for i in range(10):
        a = 2.4*i
        rad = rng.uniform(.661,1.319) if i<7 else rng.uniform(.21,.67)
        tip = (rad*cos(a),rad*sin(a),3.56+.209*i+rng.uniform(-.12,.35))
        p = (.54*tip[0],.54*tip[1],2.74+i*.086)
        b.tube((-.033,.03,2.04+.115*i),p,.049,'Wood.Shadow',5,.037)
        b.tube(p,tip,.037,'Wood.Rose',5,.017)
        tuft(b,rng,tip,rng.uniform(.607,.891),rng.uniform(.704,1.114),
             ['Leaf.Moss','Leaf.Olive' if i<5 else 'Leaf.Fresh','Leaf.Spring'],18,7)
    return b.data('四德园 · 支护小乔木 %d'%seed)


def _plant(x,y,z,scale,seed):
    place(_tree(seed%3),'院树',x,y,z,seed*2.17,(scale,scale,scale))
    nav.disk('院树',x,y,.143*scale,z-.16,z+3.11*scale)
    if z < .1:
        for k in range(3):
            a = seed*2.17 + k*2*pi/3
            p = [(x+scale*r*cos(a),y+scale*r*sin(a)) for r in (.11,.689)]
            nav.barrier('幼树支架',p,.034*scale,0.,1.7*scale)


@lru_cache(None)
def _platform():
    b = Mesh()
    rng = Random(39)
    b.box(0,0,(PAVE+EDGE)/2,10.5,13.50,EDGE-PAVE,'Stone.Slate')
    b.box(0,0,EDGE-.031,10.48,13.48,.062,TIMBER)
    b.box(0,0,EDGE+.051,9.776,12.776,.102,'Wood.Shadow')
    for u in (-1,1):
        b.box(4.889*u,0,EDGE+.059,.032,12.781,.079,TIMBER)
        b.box(0,6.389*u,EDGE+.059,9.776,.032,.079,TIMBER)
    # 80 块独立木板在长树池和圆树孔处截断，保留树孔木端与板缝。
    for j in range(80):
        y = (j-39.5)*.16
        spans = [(-4.9,4.9)]
        if abs(y)<4.96:
            spans = [(-4.9,-4.32),(-2.38,4.9)]
        if abs(y)<.8:
            half = sqrt(.8**2-y*y)
            spans[-1:] = [(-2.38,1.55-half),(1.55+half,4.9)]
        for a,d in spans:
            b.box((a+d)/2,y,DECK-.019,d-a,.152,.038,
                  TIMBER if rng.random()>.19 else 'Wood.Rose')
    b.box(-3.35,0,.293,1.928,9.915,.03,'Grass.Shade')
    b.cyl(1.55,0,.296,.791,.029,'Grass.Shade',28)
    r = ring(1.55,0,.802,28)
    for p,q in zip(r,r[1:]+r[:1]):
        b.beam(pt(p,DECK),pt(q,DECK),.085,.039,'Wood.Rose')
    for j in range(18):
        for dx in (-.41,.41):
            tuft(b,rng,(-3.35+dx+rng.uniform(-.08,.08),(j-8.5)*.529,.45),.488,
                 rng.uniform(.202,.347),['Grass.Shade','Leaf.Olive','Leaf.Spring'],6,6)
    return b.data('四德园 · 长树池及圆树孔木台')


def _terrace(label,x,y,sign,seed):
    place(_platform(),label+' · 树池木台',x,y,0,0 if sign==1 else pi)
    nav.deck(label+'踏边','step',rect(x,y,10.5,13.5),EDGE)
    nav.deck(label+'木台','platform',rect(x,y,9.8,12.8),DECK)
    nav.block(label+'花池',x-sign*3.35,y,1.94,9.92,.272,.879)
    nav.disk(label+'树孔',x+sign*1.55,y,.846,.275,.392)
    for u,v,k in ((-3.35,-3.54,1.16),(-3.35,3.54,1.05),(1.55,0,.98)):
        _plant(x+sign*u,y+sign*v,.3,k,seed)
        seed += 1


# A35 深色棋盘交格架，两方阵咬合，黄柱带红蓝箍。
def _posts():
    return [(u,v) for u in (-2.1225,-.7075,.7075,2.1225) for v in (-2.1225,-.7075,.7075,2.1225)
            if (u,v) not in ((-2.1225,2.1225),(2.1225,-2.1225))]


@lru_cache(None)
def _shade():
    b = Mesh()
    for u,v in _posts():
        high = 3.02 if u+v>1.46 else 2.83
        b.cyl(u,v,(high+PAVE)/2,.143,high-PAVE,'Residence.Column',12)
        for z,m,h,r in ((high-.38,'Metal.Teal',.123,.15),(high-.288,'Red.Ceremony',.058,.151),
                        (high-.237,'Wall.Ivory',.041,.15),(high-.056,'Metal.Frame',.098,.17)):
            b.cyl(u,v,z,r,h,m,10)
    for i in range(5):
        for j in range(5):
            if abs(i-j)>2 or i+j in (0,8):
                continue
            x,y = (i-2)*1.415,(j-2)*1.415
            h = 2.841 if i+j<=4 else 3.036
            for side in (-1,1):
                b.box(x,y+side*.678,h,1.414,.055,.106,'Metal.Frame')
                b.box(x+side*.676,y,h+.026,.053,1.414,.11,'Metal.Frame')
            if (i+j)%2 == 0:
                for k in range(-2,3):
                    b.box(x+k*.214,y,h+.031,.041,1.302,.059,'Metal.Iron')
                    b.box(x,y+k*.214,h+.055,1.302,.041,.041,'Metal.Iron')
    return b.data('四德园 · 交错方格遮阴架')


def _court(name,x,y,n,index):
    length = n*BAY+2*CORE
    mid = x+length/2
    end = x+length
    b = Mesh()
    start,stop = x-3.68,end+2.24
    c,w = (start+stop)/2, stop-start
    b.box(c,y,PAVE/2,w,GAP,PAVE,'Residence.Paver')
    nav.deck(name+'庭院','court',rect(c,y,w,GAP),PAVE)
    # 入口青石、暖红错缝砖及排水边沟。细缝和踏鼻与行走面仅相差毫米。
    b.flat(rect(x+1.635,y,10.615,GAP),PAVE+.003,'Paving.Ground')
    for side in (-1,1):
        b.flat(rect(c,y+side*9.795,w,.491),PAVE+.004,'Paving.Light')
        b.flat(rect(c,y+side*9.694,w,.065),PAVE+.006,'Stone.Slate')
        b.flat(rect(x-2.691,y+side*7.116,1.367,5.89),PAVE+.006,'Paving.Rose')
        b.flat(rect(x+2.015,y+side*3.774,11.12,.135),PAVE+.008,'Paving.Joint')
    rows = 52
    for i in range(rows):
        u = x+7+(i+.5)*(stop-x-7)/rows
        b.flat(rect(u,y,.024,GAP-.61),PAVE+.002,'Paving.Warm')
        for k in range(10):
            v = y+(k-4.5)*1.867 + (i%2-.5)*.48
            b.flat(rect(u,v,.749,.023),PAVE+.0025,'Paving.Warm')
    for j in range(4):
        for i in range(8):
            b.flat(rect(x-3.1+j*2.05,y+(i-3.5)*.94,.018,.921),PAVE+.007,'Paving.Joint')
    b.link(name+' · 入口与院内砖地')
    _gate(name,x,y)
    _terrace(name+'西',x+15.,y,1,index)
    _terrace(name+'东',end-13.8,y,-1,index+4)
    place(_shade(),name+' · 方格架',mid,y)
    for u,v in _posts():
        nav.disk(name+'棚柱',mid+u,y+v,.144,PAVE,3.04)
    nav.teleport(name+'内院',(x+8.32,y,PAVE),(mid,y,5.04))


def _booth(b):
    # U28 东门北侧小亮顶，窗扇、石勒脚和短坡压檐按校内同类小建筑推估。
    x,y = 223.,150.80
    b.box(x,y,.149,5.002,4.102,.262,'Stone.Basalt')
    b.box(x,y,.638,4.918,4.006,.794,BASE)
    for a,w,d in ((0,4.91,4.),(pi,4.91,4.),(EAST,4.,4.91),(WEST,4.,4.91)):
        def loc(u,v):
            return _xy(x,y,a,u,-d/2+v)
        for j in (-1,1):
            b.box(*loc((w/2-.178)*j,.144),1.983,.352,.36,2.032,BRICK,a)
        b.box(*loc(0,.11),1.039,w,.429,.108,'Stone.Pearl',a)
        b.box(*loc(0,.093),1.957,w-.66,.066,1.783,'Glass.Window',a)
        for k in range(5):
            b.box(*loc((k-2)*(w-.72)/4,.022),1.957,.071,.118,1.826,'Metal.Frame',a)
        for z in (1.124,2.399,2.8):
            b.box(*loc(0,.009),z,w-.667,.116,.073,'Metal.Frame',a)
        b.box(*loc(0,-.132),2.924,1.632,.151,.061,'Light.Cornice',a)
    b.box(x-2.513,y+.676,1.476,.17,1.176,2.643,'Metal.Frame')
    b.box(x-2.609,y+.676,1.457,.044,1.041,2.32,'Glass.Span')
    b.box(x-2.639,y+.676,.69,.034,1.045,.777,BLUE)
    b.box(x-2.676,y+.263,1.372,.043,.043,.488,'Metal.Aluminium')
    b.box(x,y,2.934,5.003,4.162,.267,BRICK)
    b.box(x,y,3.095,5.827,4.83,.183,'Wall.Light')
    b.box(x,y,3.223,6.109,4.997,.144,'Tile.Grey')
    b.box(x,y,3.418,5.915,4.863,.294,BRICK)
    hip(b,x,y,3.641,6.12,5.04,.664,inset=1.213,ribs=.192)
    b.box(225.992,y,3.273,.196,2.693,.616,BLUE)
    lettering('东门',226.116,y,3.281,1.121,.419,.066,angle=EAST)
    nav.block('东门岗亭',x,y,5.002,4.102,.018,4.39)
    nav.block('东门岗亭门扇',x-2.582,y+.676,.229,1.176,.142,2.835)


def _folded(b,y,s):
    # 收折状态，两段钢伸缩门的机头朝通道，横街路中不设岗岛。
    for i in range(8):
        v = y+s*(.086+.145*i)
        for t in (-1,1):
            x = 223.+t*.226
            b.box(x,v,.711,.049,.041,1.244,'Metal.Aluminium')
            if i<7:
                for dz in (-1,1):
                    b.beam((x,v,.745+.441*dz),(x,v+.145*s,.745-.441*dz),
                           .03,.051,'Metal.Zinc')
        b.box(223.,v,1.364,.474,.052,.085,'Metal.Aluminium')
        if i%2==0:
            b.cyl(223.,v,.11,.075,.14,'Metal.Black',8)
    v = y+s*1.302
    b.box(223.,v,.801,.654,.354,1.54,BLUE)
    b.box(223.,v,1.465,.671,.365,.083,'Metal.Aluminium')
    b.box(223.,v,1.097,.679,.301,.191,'Red.Ceremony')
    b.box(223.,v,1.607,.375,.258,.072,'Light.Cornice')
    nav.block('东门收折排',223.,y+s*.567,.51,1.173,.018,1.41)
    nav.block('东门门机',223.,v,.679,.365,.018,1.647)


def _east():
    group('19 东门 · 岗亭和通道')
    b = Mesh()
    _booth(b)
    # 旧校墙在 132、153 处有端柱，仅补相接段及独立门柱。
    for y in (132.,153.):
        nav.block('东门校墙端柱',223.,y,.557,.561,0,2.21)
    b.box(223.,132.414,1.345,.838,.438,2.646,BASE)
    b.box(223.,135.486,1.531,1.017,.844,3.052,BRICK)
    b.box(223.,135.486,.509,1.036,.876,.988,BASE)
    b.box(223.,135.486,3.099,1.22,1.064,.22,'Stone.Pearl')
    b.box(223.,133.912,2.728,1.417,3.8,.278,BRICK)
    b.box(223.,133.912,2.919,1.6,3.802,.148,'Tile.Grey')
    b.box(223.,133.816,2.574,.455,.78,.046,'Light.Cornice')
    nav.block('东门南耳柱',223.,132.414,.838,.438,0,2.668)
    nav.block('东门分隔柱',223.,135.486,1.036,.876,0,3.212)
    _folded(b,135.91,1)
    _folded(b,148.754,-1)
    for y in (136.328,148.133):
        b.box(224.071,y,.579,.442,.328,1.109,'Stone.Charcoal')
        b.box(224.071,y,1.049,.454,.341,.163,'Gold.Star')
        b.box(224.071,y,1.852,.119,.109,1.695,'Metal.Iron')
        b.box(224.16,y,2.641,.488,.171,.175,'Metal.White')
        b.box(224.405,y,2.625,.029,.13,.121,'Glass.Recess')
        nav.block('门岗识别柱',224.071,y,.454,.341,.018,2.731)
    for v,d,mat in ((133.984,3.968,'Paving.Ground'),(142.289,12.642,'Asphalt.Dark'),
                    (150.805,4.39,'Paving.Ground')):
        shape = rect(223.,v,7.52,d)
        b.prism(shape,0,.018,mat)
        nav.deck('东门'+('车道' if d>10 else '步道'+str(round(v))),'paving',shape,.018)
    for x in (222.78,223.22):
        b.flat(rect(x,142.28,.035,12.612),.022,'Metal.Zinc')
    for y in (135.747,148.537):
        b.flat(rect(223.,y,7.49,.113),.021,'Paving.Edge')
    for i in range(6):
        b.flat(rect(220.+1.22*i,133.83,.047,2.80),.022,'Paving.Joint')
    b.link('东门 · 值守窗、收折门与通道')
    nav.opening('东门车道',(223.,137.3945),(223.,147.2695),.018,9.)
    nav.opening('东门步行口',(223.,132.633),(223.,135.048),.018,2.533)
    nav.teleport('东门',(226.39,143.,.018),(220.,145.,2.37))


def _apron(name,x,y,n,side):
    """只在地块内收口。8.3s 的红步道沿北侧楼脚转向东，外部交路由底盘完成。"""
    end = x+2*CORE+n*BAY
    b = Mesh()
    v = y+side*7.972
    u = end+1.14
    line = [(x-3.7,v),(u,v)] + [(u+2.04*sin(k*pi/16),v+side*2.04*(1-cos(k*pi/16))) for k in range(1,9)]
    if name=='尚德园':
        line.append((u+2.04,241.987))
    sections = []
    for i,(px,py) in enumerate(line):
        a = min(8,max(0,i-1))*pi/16
        sections.append([(px-dx*side*sin(a),py+dx*cos(a),.024) for dx in (-.78,.78)])
    faces = []
    for a,c in zip(sections,sections[1:]):
        face = [a[0],c[0],c[1],a[1]]
        b.patch(face,'Paving.Rose')
        faces.append(face)
        for j in (0,1):
            p,q = (tuple(.949*u+.051*v for u,v in zip(t[j],t[1-j])) for t in (a,c))
            b.beam(p,q,.067,.018,'Paving.Edge')
    nav.surface(name+'绕楼小径','paving',faces)
    b.link(name+' · 红砖小径')
    # 树列在红砖步道外沿，冠幅避让两开间圆券及上部阳台。
    for i in (2,n//2-2,n//2+1,n-3):
        _plant(x+CORE+(i+.5)*BAY,y+side*9.53,.003,.93+(.093 if i%2 else 0),i)


@lru_cache(None)
def _lantern():
    # A29、A31 短横挑方灯，限院边绿地。
    b = Mesh()
    b.box(0,0,.124,.32,.32,.248,'Stone.Basalt')
    b.box(0,0,.51,.167,.167,.602,'Metal.Black')
    b.box(0,0,2.21,.112,.112,3.124,'Metal.Frame')
    b.box(.26,0,3.535,.987,.107,.096,'Metal.Frame')
    b.beam((.014,0,3.211),(.361,0,3.534),.039,.051,'Metal.Frame')
    b.box(.529,0,3.395,.074,.069,.253,'Metal.Iron')
    b.box(.529,0,3.048,.332,.332,.471,'Light.Cornice')
    for i in (-1,1):
        b.box(.529,0,3.048+i*.257,.425,.433,.066,'Metal.Frame')
        for j in (-1,1):
            b.box(.529+i*.157,j*.157,3.048,.039,.041,.467,'Metal.Frame')
            b.box(.529+i*.176,j*.081,3.048,.016,.013,.294,'Metal.Frame')
            b.box(.529+i*.081,j*.176,3.048,.014,.016,.294,'Metal.Frame')
    return b.data('四德园 · 短挑方灯')


def _verge():
    # 对齐双开间券柱，原株数和 A38 的树列节奏不变，拱心前留出进出的位置。
    for label,x,y,n in (COURTS[0],COURTS[2]):
        for j in range(1,n,2):
            _plant(x+CORE+(j-1)*BAY,y-7.19,.004,.837+(j%3)*.034,j)
        for k in (0,n//2,n):
            u,v = x+CORE+k*BAY-.96,y-8.261
            place(_lantern(),label+'庭灯',u,v)
            nav.block(label+'庭灯',u,v,.32,.32,0,3.772)


def build():
    _palette()
    dorm_room.palette()
    wings=[]
    for j,(name,x,y,n) in enumerate(COURTS):
        group('18 四德园 · '+name)
        # A32、A33 同有坤德园门额，前者左侧是百叶、后者是廊，分置南北两庭。
        for i,side in enumerate(_sides(name)):
            _wing(name,i+1,x,y+PITCH*i,n,side)
            w=round(n*BAY,2)
            wings.append(dict(name=name+str(i+1)+'栋',x=round(x+CORE+(w if side<0 else 0),3),
                              z=-(y+PITCH*i),sign=side,length=w))
            if i:
                title = name if i==1 else name+'北庭'
                cy = y+PITCH*(i-.5)
                _court(title,x,cy,n,j+i)
                _bridge(title,x+2*CORE+n*BAY-2.84,cy)
    group('18 四德园 · 院侧步道')
    dorm_room.build(sorted(wings,key=lambda w:w['name']),LEVELS)
    _verge()
    _apron('尚德园',145.,228.,14,1)
    _apron('厚德园',127.8,394.,12,1)
    _apron('乾德园',140.5,429.,12,-1)
    for i in (2,5,8,11):
        _plant(147.8+(i+.5)*BAY,251.66,.003,.724,i)
    _tanks()
    _east_detail()
    _east()


# 首层院路由 campus 登记，重叠楼层和双向梯段随对应实例登记。
ROUTES = {
    '东门通礼仪横街':[(233,143),(223,143),(217,143),(209,142.89)],
    '东门步行口':[(231,133.85),(223,133.85),(217,133.85),(217,143)],
    '东门至尚德园':[(223,143),(217,143),(217,181),(141.92,181),(141.92,212.5),(145,212.5)],
    '坤德园南北两庭':[(138.92,246),(138.92,273.5),(138.92,304.5),(142,304.5)],
    '横街至厚德园':[(124.72,340),(124.72,378.5),(127.8,378.5)],
    '北支路至乾德园':[(137.42,476),(137.42,444.5),(140.5,444.5)],
}
for _name,_x,_y,_n in (*COURTS,('坤德园北庭',142.,289.,14)):
    _end = _x+2*CORE+_n*BAY
    _mid = (_x+_end)/2
    _cy = _y+PITCH/2
    _ux = _mid-1.39
    ROUTES[_name+'穿门至桥下'] = [
        (_x-3.08,_cy),(_x+8.1,_cy),(_x+8.1,_cy+7.7),(_x+21.92,_cy+7.7),
        (_mid-4.47,_cy+7.7),(_mid-4.47,_cy),(_mid+4.46,_cy),(_mid+4.46,_cy-7.7),
        (_end-7.31,_cy-7.7),(_end-7.31,_cy),(_end+4.21,_cy)]
    ROUTES[_name+'木台'] = [
        (_x+8.15,_cy+5.71),(_x+21.21,_cy+5.71),(_x+21.21,_cy),(_mid,_cy),
        (_end-20.31,_cy),(_end-20.31,_cy-5.71),(_end-7.05,_cy-5.71)]
    ROUTES[_name+'穿架空层'] = [
        (_ux,_y-6.68),(_ux,_cy),(_ux,_y+PITCH+6.68)]
    for _s,_side in ((-1,'南'),(1,'北')):
        ROUTES[_name+_side+'廊'] = [
            (_x-2.54,_cy+_s*8.8),(_end-7.,_cy+_s*8.8),(_end-7.,_cy+_s*6.47),
            (_end+3.15,_cy+_s*6.47)]


def _arch_route(x,y,a,n):
    # 从整券正中穿入，在廊下向旁边移半开间，避开内排柱，再经原栏杆断口入院。
    j = n//2
    if j%2==0:
        j -= 1
    u,v = j*BAY,(j+.5)*BAY
    return [_xy(x,y,a,p,q) for p,q in ((u,-5.72),(u,-2.53),(v,-2.53),(v,5.76))]


for _name,_x,_y,_n in COURTS:
    for _i,_s in enumerate(_sides(_name)):
        ROUTES[_name+str(_i+1)+'拱心入廊'] = _arch_route(
            _x+CORE+(0 if _s>0 else _n*BAY),_y+PITCH*_i,0 if _s>0 else pi,_n)


VIEWS = {
    '尚德园门头':((134.21,212.49,1.72),(145.58,212.5,4.49),27.2),
    '坤德园门廊':((128.05,268.35,2.42),(142,273.6,4.88),23.15),
    '四德园内院':((157.7,209.4,1.895),(194.,214.7,7.468),19.86),
    '天井正视':((162.86,212.5,2.193),(200.,212.5,8.311),18.87),
    '拱廊与百叶':((156.5,282.10,3.51),(185.5,283.6,8.42),20.6),
    '坤德园圆拱券':((160.2,277.17,1.89),(172.55,284.4,3.24),23.4),
    '尚德园球场望拱廊':((152.5,156.8,1.67),(183.,191.9,3.93),33.),
    '厚德园端墙翘檐':((113.82,353.77,15.8),(132.76,358.92,20.02),49.23),
    '龙湖二桥望厚德园':((24.4,371.76,3.528),(127.8,373.86,9.36),36.4),
    '坤德园双翼端墙':((105.95,272.7,2.12),(142.,273.5,11.87),23.5),
    '树池与廊桥':((164.51,218.46,2.69),(183.74,211.94,4.96),21.2),
    '厚德园外廊':((104.6,337.,3.18),(145.75,367.78,11.8),21.4),
    '明德路宿舍':((254.8,245.45,18.65),(191.,244.15,8.16),21.78),
    '北区双院':((250.6,310.84,67.54),(173.45,402.69,8.97),26.6),
    '四园屋顶':((335.,291.,189.),(165.,329.,11.),24.),
    '尚德园样板寝室':((155.78,199.55228,5.80),(156.107,194.18876,5.54),16.),
    '尚德园双厕镜台':((156.275,193.01096,5.80),(155.355,193.06532,5.36),9.05),
    '坤德园北庭连桥':((177.8,301.47,12.78),(200.91,304.45,10.56),22.),
    '尚德园镜台':((156.275,193.01096,5.80),(155.355,193.06532,5.38),11.3),
    '东门通道':((242.66,139.87,2.2),(223.,143.156,2.31),26.2),
}
