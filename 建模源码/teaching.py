"""三组教学楼。U03/U19、A20–22、IMG_6329、IMG_6527 和航拍 2.3/6.3/16.3 秒。
南向教室，北向外廊，近广场为成对楼梯塔和低门亭，远侧为四层跨院连桥。
"""
from functools import lru_cache
from math import pi,cos,sin,dist
from random import Random
from kit import Mesh,group,place,rect,pt,mix,lettering,material,ccw
from details import pane,hip,lamp
from ornament import school_name,wash,circle_xz,court_inscriptions,vertical
from foliage import tree,bush
from botany import cluster
from plan import offset,LOTS
import navdata as nav
import classroom as rooms

BASE,H,D,PITCH=4.38,3.91,6.50,12.40
ROOF=BASE+4*H
START=13.7
# u 从广场一侧向院内，前翼 4 跨，后两翼各 6 跨。U26/U28 屋面相对地面有投影偏移。
SITES=(('教学西一','启德楼',-161.65,-1,10.65),
       ('教学西二','明德楼',-35.04,-1,46.1),
       ('教学东','立德楼',34.82,1,46.1))
SPACE=35.26
# 架空层轴线不变。长翼前四个上层开间每间让出 940 mm，合成贯通南北的过厅。
UPITCH=11.46
LINK_W=4*(PITCH-UPITCH)
LINK_U=START+4*PITCH-LINK_W/2
NORTH_COLS=(-5.886,.01,5.304)
def centres(j,i):
    pitch=UPITCH if j and i<4 else PITCH
    return START+(i+.5)*pitch,pitch

# 架空地坪、进深及编号按 6329/6527 估计。高度均为标定前的底图米。
COURT,RISE,TREAD=.021,.12,.367
FLOOR=COURT+3*RISE
LAWN,CAP=.046,.406
TILE=PITCH/20
LANDING=6.607                 # 21 行大砖，两边各留 97 mm 压边
RAMP_U,RAMP_WIDTH,RAMP_RUN,KERB=29.8,2.44,4.41,.11
PASS_U=34.8
PORTAL_FOOT,PORTAL_TOP,PORTAL_END,INNER_FOOT=-.40,5.532,13.70,19.1
PORTAL_HALF=2.94
WING_NUMBERS='一二三'  # +Y 北，南、中、北三翼
LIGHT_Z=BASE-.416
TUBES=tuple((x,y,LIGHT_Z) for y in (-4.08,-.36,3.95) for x in (-5.18,-2.19,.615,3.33))
# 柱中心、宽、进深和外侧朝向。院内面贴青砖，向内加深，保持原外墙轴位。
PIERS=tuple((x,-D+.528,w,1.056,-1) for x,w in ((-6.006,.388),(-4.173,.535),(-.047,.519),(4.331,.477)))+(
    (-5.881,D-.506,.635,1.012,1),(-.108,D-.506,.635,1.012,1),
    (-4.167,1.223,.56,.55,0),(4.32,1.223,.56,.55,0))
ROUTES={}
VIEWS={
    '明德楼门亭缓坡':((-22.74,58.08,1.58),(-41.12,64.55,2.22),26.),
    '明德楼红砖外廊':((-49.90,86.18,5.94),(-64.65,85.73,6.38),21.),
    '明德楼跨楼连廊':((-96.46,51.15,5.94),(-96.44,74.65,5.82),22.),
    '明德楼样板教室':((-50.09,44.525,5.94),(-59.84,44.25,5.91),18.5),
    '明德楼红旗侧卫生间':((-36.33,48.18,5.94),(-37.76,43.3,5.60),15.2),
    '明德楼院口':((-.9,43.8,4.2),(-41.65,61.13,11.876),21.7),
    '立德楼端头折返梯':((99.59,49.44,1.94),(100.65,43.35,2.82),15.5),
    '立德楼桥下教室与露台':((80.6,59.5,7.6),(93.81,68.53,3.92),24.),
    '立德楼内院':((55.28,53.797,9.11),(78.41,74.984,9.21),17.84),
    '明德楼转角':((-125.13,29.57,3.6),(-97.28,47.11,10.37),27),
    '立德楼檐墙':((110.14,26.64,8.8),(94.71,42.47,10.08),31),
    '启德楼连廊':((-171.5,27.84,3.7),(-221.29,26.05,9.04),23),
    '教学楼航拍':((146.59,8.177,86.2),(76.4,78.62,7.2),31.4),
    '明德楼架空层':((-70.70,79.21,2.012),(-54.28,70.41,2.07),17.15),
    '明德楼横金字':((-58.80,55.10,8.109),(-58.12,52.60,8.762),18.5),
    '启德楼瓷砖柱裙':((-183.91,10.64,1.82),(-185.38,18.34,1.87),21.3),
    '立德楼踏步与小坡':((71.61,68.44,1.67),(66.23,74.99,1.33),18.6),
    '明德楼花池步道':((-71.04,72.98,1.61),(-52.75,72.98,2.61),20.25),
}

def school_materials():
    # 地砖和灰缝在标准 GLB 内也有独立面。相邻釉面保留轻微色差与粗糙度差。
    material('Brick.Gallery','a45839',.79,0,48)
    material('Stone.Portal','c3c1b9',.65,.012,78)
    material('Fabric.Khaki','c1ac86',.87,0,62)
    material('Door.Chestnut','79332a',.36,.12,44)
    material('Metal.School','88432e',.43,.36)
    material('Tile.Stair','cfcecb',.32,0,46)
    material('Sign.Exit','38ed74',.34,0,0,('2cff63',2.4))
    glass=material('Glass.School','acd1e6',.19,.04)
    glass.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value=.16
    glass.surface_render_method='BLENDED'
    material('Paving.School','e7e3da',.201)
    material('Paving.SchoolPearl','e2dfd8',.226)
    material('Tile.SchoolWhite','eeeee9',.246)
    material('Wall.SchoolLime','f4f1e9',.77)
    material('Brick.SchoolSplit','61676a',.82,.01,52)
    tube=material('Light.School','f6f6f0',.36,.035,0,('fff9ed',.46))
    graph=tube.node_tree
    out=graph.nodes.new('ShaderNodeOutputMaterial')
    out.target='CYCLES'
    out.location=(520,-470)
    source=graph.nodes.new('ShaderNodeEmission')
    source.location=(238,-470)
    source.inputs[0].default_value=(.993,.981,.956,1.)
    source.inputs[1].default_value=3.97
    graph.links.new(source.outputs[0],out.inputs[0])
    nav.info['materials']['interior'].append('Light.School')

def stripe(b,x,y,z,w,h,mat='Clay.Trim',pitch=.148):
    """用于 GLB 近景的浅勾缝。墙面实际错缝与颗粒由 kit 的 Cycles 材质提供。"""
    for j in range(1,int(h/pitch)):
        v=z+j*pitch
        b.patch([(x-w/2,y,v),(x+w/2,y,v),(x+w/2,y,v+.009),(x-w/2,y,v+.009)],mat)

def condenser(b,x,y,z):
    """R11、U19。外机有散热器、轴流风机护圈、侧栅与落架。"""
    b.box(x,y+.21,z+.37,1.196,.398,.646,'HVAC.White')
    b.box(x,y+.202,z+.706,1.224,.422,.041,'Metal.White')
    for sx in (-.437,.437):
        b.box(x+sx,y+.245,z+.032,.074,.636,.051,'Metal.Frame')
    u=x-.163
    b.patch([(u+.256*cos(i*pi/16),y-.002,z+.371+.256*sin(i*pi/16)) for i in range(32)],'HVAC.Fan')
    for r in (.226,.182,.074):circle_xz(b,u,y-.013,z+.371,r,.014,'Metal.Aluminium',16)
    for i in range(4):
        a=i*pi/2+.038
        b.patch([(u+.251*cos(t),y-.018,z+.371+.251*sin(t)) for t in (a,a+.14)]+[(u,y-.018,z+.371)],'Metal.White')
    for j in range(6):
        b.box(x+.391,y+.002,z+.151+j*.052,.207,.029,.016,'HVAC.Fan')
    b.box(x+.378,y-.002,z+.566,.21,.031,.049,'Metal.Blue')
    b.box(x+.47,y-.002,z+.565,.048,.034,.05,'Door.Vermilion')

def slim_lights(b,x,y,z,w,h,n,material='Wall.Sand'):
    """窄窗带在正南面，玻璃退后 0.32 m。"""
    b.box(x,y+.347,z+h/2,w,.069,h,'Glass.Span')
    pitch=w/n
    for j in range(n+1):
        u=x-w/2+pitch*j
        b.box(u,y+.119,z+h/2,.267,.44,h,material)
        b.box(u,y-.116,z+h/2,.121,.046,h,'Wall.Light')
    for k in (.036,h*.59,h-.036):b.box(x,y+.211,z+k,w,.095,.065,'Metal.Frame')
    b.box(x,y+.096,z-.042,w+.165,.505,.084,'Stone.Pearl')

def column(b,x,y,w=.723,t=.741):
    b.box(x,y,BASE*.5,w,t,BASE,'Brick.Slate')
    b.box(x,y,.138,w+.067,t+.068,.267,'Stone.Basalt')
    b.box(x,y,.297,w+.083,t+.083,.062,'Stone.Granite')
    b.box(x,y,BASE-.403,w+.125,t+.087,.172,'Stone.Slate')

def masonry(b,a,c,low,high,pitch,length,grout='Brick.Joint'):
    """沿逆时针边界砌错缝，压在青砖面外 2 mm。柱侧与斜花池共用做法。"""
    size=dist(a,c)
    dx,dy=(c[0]-a[0])/size,(c[1]-a[1])/size
    def p(u,z):
        return (a[0]+u*dx+.002*dy,a[1]+u*dy-.002*dx,z)
    def joint(u,v,z,h):
        b.patch([p(u,z),p(v,z),p(v,h),p(u,h)],grout)
    rows=max(1,round((high-low)/pitch))
    step=(high-low)/rows
    for row in range(rows):
        z=low+row*step
        if row:joint(0,size,z-.006,z)
        u=length*(.5 if row%2 else 1)
        while u<size-.006:
            joint(u-.003,u+.003,z,z+step-.006)
            u+=length

def tiled_pier(b,x,y,w,d,side):
    # 6329 近柱的砖贴面在外侧及两旁折入，内口为白抹灰，裙板四道白釉砖。
    top=BASE-.317
    if side:
        depth=.105
        body=rect(x,y+side*depth/2,w,d-depth)
        b.prism(body,.015,top,'Brick.SchoolSplit')
        for i,a in enumerate(body):
            if i!=(2 if side<0 else 0):
                masonry(b,a,body[(i+1)%4],FLOOR,BASE-.655,.098,.291)
        if w>.51:
            # 6527 朝通道侧的小型暗盒。
            b.box(x-w/2-.004,y,FLOOR+.84,.014,.159,.19,'Stone.Charcoal')
            b.box(x-w/2-.013,y,FLOOR+.84,.008,.122,.154,'Metal.Black')
        y-=side*(d-depth)/2
        d=depth
    skirt=FLOOR+1.24
    b.box(x,y,(top+skirt)/2,w,d,top-skirt,'Wall.SchoolLime')
    b.box(x,y,FLOOR+.62,w,d,1.24,'Tile.SchoolWhite')
    for j in range(1,5):
        b.box(x,y,FLOOR+.31*j,w+.003,d+.003,.004 if j<4 else .011,'Stone.Granite')

def tiled_slab(b,w,d):
    """缝底低于瓷面 3 mm，整列压边不越过踏步踢面。"""
    b.prism(rect(0,0,w,d),.013,FLOOR-.003,'Paving.Joint')
    nx,ny=round(w/TILE),round(d/TILE)
    dx=w/nx
    rng=Random(6329)
    for j in range(ny):
        for i in range(nx):
            x=(i+.5-nx/2)*dx
            y=(j+.5-ny/2)*TILE
            mat='Paving.School' if rng.random()<.72 else 'Paving.SchoolPearl'
            b.flat(rect(x,y,dx-.005,TILE-.005),FLOOR,mat)
    lip=(d-ny*TILE)*.5
    for k in (-1,1):
        b.flat(rect(0,k*(d-lip)*.5,w,lip),FLOOR,'Stone.Marble')
        for offset in (.027,.054):
            b.flat(rect(0,k*(d*.5-offset),w,.008),FLOOR+.001,'Stone.Granite')

@lru_cache(None)
def undercroft():
    """48 开间共一份首层模板。两向白梁、明管及吸顶灯与上层窗色变体分开。"""
    b=Mesh()
    tiled_slab(b,PITCH,2*LANDING)
    white='Wall.SchoolLime'
    b.box(0,0,BASE-.16,PITCH,2*D,.32,white)
    for pier in PIERS:tiled_pier(b,*pier)
    # 柱内侧的红牌、低位金属面板（6527），均在柱面范围内。
    x,y=-4.173,-D+1.056
    b.box(x-.123,y+.005,FLOOR+1.128,.207,.012,.144,'Door.Vermilion')
    b.box(x+.04,y+.009,FLOOR+.355,.152,.021,.102,'Metal.Frame')
    b.box(x+.04,y+.022,FLOOR+.355,.114,.008,.067,'Metal.Aluminium')
    for x in (-4.167,4.32):
        b.box(x,0,BASE-.463,.486,12.48,.336,white)
    b.box(0,1.223,BASE-.49,PITCH,.476,.397,white)
    for side in (-1,1):
        b.box(0,side*(D-.245),BASE-.48,PITCH,.478,.368,white)
        b.box(0,side*(D+.014),BASE-.363,PITCH,.107,.584,'Brick.Slate')
        b.box(0,side*(D+.097),BASE-.083,PITCH,.352,.133,'Tile.Grey')
        b.box(0,side*(D+.194),BASE-.179,PITCH,.115,.048,'Stone.Granite')
    for x,y,z in TUBES:
        b.box(x,y,z+.068,1.286,.098,.064,'Metal.Aluminium')
        b.box(x,y,z+.032,1.271,.124,.017,'Metal.White')
        b.tube((x-.607,y,z),(x+.607,y,z),.021,'Light.School',8)
        for e in (-.615,.615):
            b.box(x+e,y,z+.007,.039,.07,.065,'Metal.White')
    # 6329 侧廊天花可见细消防明管与成排吊卡。
    b.tube((-PITCH/2,2.146,3.588),(PITCH/2,2.146,3.588),.041,'Door.Vermilion',8)
    for x in (-4.167,4.32):
        for y in (2.069,2.223):
            b.box(x,y,3.596,.023,.018,.164,'Metal.Zinc')
        b.box(x,2.146,3.532,.073,.192,.024,'Metal.Frame')
    for j in range(4):
        x=-5.093+(j-1.5)*.371
        b.box(x,-D-.108,BASE/2,.123,.445,BASE,'Red.Grille')
        b.box(x,-D-.34,BASE/2,.064,.026,BASE,'Red.Rib')
    b.tube((-4.32,-D-.093,.198),(-4.32,-D-.093,BASE),.047,'Stone.Pearl',7)
    for y in (3.117,4.65):tray(b,y,3.29,BASE-.32,PITCH,'Metal.Zinc')
    for y,r in ((-1.48,.072),(-1.83,.046)):
        b.tube((-PITCH/2,y,3.417),(PITCH/2,y,3.417),r,'Metal.White',10)
        for x in (-4.167,0,4.32):
            b.box(x,y,3.321,.042,.287,.035,'Metal.Frame')
            for k in (-1,1):b.box(x,y+k*.121,3.674,.021,.021,.704,'Metal.Frame')
    b.tube((4.327,-1.48,3.417),(4.327,-5.226,3.417),.053,'Metal.White')
    for x,y,z in TUBES[4:8]:
        b.tube((x-.61,y+.103,z),(x+.61,y+.103,z),.021,'Light.School',8)
    for x in (-4.167,4.32):
        for s in (-1,1):
            q=x+s*.293
            b.box(q,1.223,2.298,.018,.417,.916,'Wood.Shadow')
            b.box(q+s*.011,1.223,2.298,.011,.383,.891,'Stone.Marble')
            b.box(q+s*.023,1.223,2.603,.015,.291,.092,'Wood.Rose')
            for i in range(12):
                b.box(q+s*.024,1.223,2.489-i*.043,.008,.284+.039*sin(i),.009,'Sign.Navy')
            # A53 与架空层原片，回纹带、卡通人像及深蓝腰线。
            b.box(q,1.223,1.721,.023,.55,.051,'Sign.Navy')
            for i in range(7):
                u=1.223+(i-3)*.059
                b.box(q,u,2.813,.018,.052,.047,'Wood.Shadow')
                b.box(q+.014*s,u,2.813,.012,.031,.028,'Wall.Ivory')
                b.box(q+.013*s,u,1.721,.009,.028,.028,'Metal.White')
            for k in (-1,1):
                u=1.223+k*.079
                b.ball(q,u,3.173,.073,'Wood.Shadow',8,5,(.26,1,1.12))
                b.ball(q+.02*s,u,3.154,.055,'Stone.Gold',8,5,(.26,1,1))
                b.box(q,u,3.037,.038,.124,.161,'Door.Vermilion' if k<0 else 'Sign.Navy')
                b.box(q,u,3.244,.046,.149,.036,'Gold.Bronze')
                for t in (-1,1):b.box(q,u+t*.033,2.925,.027,.035,.077,'Metal.Frame')
    return b.data('教学 · 白瓷柱裙与架空层日光灯')

def tray(b,y,z,ceiling,length,body='Metal.Black'):
    # 图 08 黑色封闭桥架、吊杆和托臂。吊挂点成对落在楼板底面。
    b.box(0,y,z,length,.304,.122,body)
    for side in (-1,1):
        b.box(0,y+side*.156,z+.043,length,.022,.062,'Metal.Frame')
    n=max(1,round(length/1.52))
    for i in range(n):
        x=length*((i+.5)/n-.5)
        b.box(x,y,z-.078,.044,.442,.035,'Metal.Black')
        for side in (-1,1):
            b.box(x,y+side*.199,(ceiling+z-.08)/2,.016,.016,ceiling-z+.08,'Metal.Frame')

@lru_cache(None)
def classroom(variant,cut_side=0):
    b=Mesh()
    # 一开间=四联红色竖肋+两组教室主窗与竖向侧亮，层高 3.91 m。
    L=-PITCH/2
    y=-D
    cx=L+1.107
    # 首层红肋另随原柱网放样，楼上按门厅两侧新开间排列。
    for j in range(4):
        x=cx+(j-1.5)*.371
        b.box(x,y-.108,BASE+1.5*H,.123,.445,3*H,'Red.Grille')
        b.box(x,y-.34,BASE+1.5*H,.064,.026,3*H,'Red.Rib')
        b.box(x,y-.095,BASE+3.5*H,.10,.316,H,'Red.Wine')
        b.box(x,y-.244,BASE+3.5*H,.076,.041,H,'Red.Grille')
    b.box(cx,y+.566,BASE+H*2,1.498,.121,4*H,'Glass.Shade')
    # R11 的窗台排水弯管。竖管抱箍和上层汇水支管沿墙垛交接。
    b.tube((L+1.88,y-.093,BASE),(L+1.88,y-.093,ROOF-.273),.047,'Stone.Pearl',7)
    for i in range(4):
        h=BASE+H*i
        b.box(L+1.88,y-.11,h+.346,.139,.109,.054,'Metal.Frame')
        b.tube((L+1.88,y-.087,h+.338),(L+2.029,y-.097,h+.181),.036,'Stone.Pearl',6)
        b.tube((L+2.029,y-.097,h+.181),(L+3.495,y-.08,h+.181),.035,'Stone.Pearl',6)
    for f in range(4):
        m='Wall.Sand' if f<3 else 'Wall.Light'
        z=BASE+H*f
        # 南侧四联肋后保留设备带；侧墙止于北廊内侧，课室净宽 8.42 m。
        clear=rooms.CEILING
        for a,c in ((L,rooms.CX-rooms.D/2-.196),(rooms.CX+rooms.D/2+.196,-L)):
            b.box((a+c)/2,rooms.CY+.12,z+clear/2,c-a,rooms.W+.24,clear,m)
        b.box(cx,y+.645,z+clear*.5,1.516,.14,clear,m)
        b.box(0,y+.638,z+.5,PITCH,.154,1.,'Tile.SchoolWhite')
        b.box(0,y+.638,z+(clear+3.426)/2,PITCH,.154,clear-3.426,'Wall.SchoolLime')
        # 室内梁间净高 3.85；独立北廊压低梁底，沿用 236 mm 厚度。
        b.box(0,-1.895,z+(H+clear)/2,PITCH,9.06,H-clear,'Wall.Ivory')
        b.box(0,4.5995,z+H-.118,PITCH,3.929,.236,'Wall.Ivory')
        b.box(0,y+.31,z+H-.227,PITCH,.722,.454,m)
        b.box(0,y+.184,z+.071,PITCH,.612,.142,m)
        b.box(0,y-.056,z+H-.056,PITCH,.219,.132,'Wall.Honey' if f<2 else 'Wall.Ivory')
        # 双主窗之间的两道窄亮。深窗楣和侧垛在天光下形成层次。
        glass=['Glass.Study','Glass.Window','Glass.Shade','Glass.Sky']
        for j,(x,w) in enumerate([(L+.192,.384),(L+2.16,.822),(L+5.912,.397),
                                  (L+7.245,.322),(L+8.589,.402),(L+12.157,.486)]):
            b.box(x,y+.342,z+clear*.5,w,.745,clear,m)
        for i,x in enumerate((L+4.14,L+10.358)):
            g=glass[(variant+2*i+f)%4]
            rooms.sash(b,x,y+.533,z+1.073,3.179,2.369,4,g)
            for s in (-1,1):
                b.box(x+s*1.198,y+.296,z+.567,.758,.652,.959,m)
                b.box(x+s*.821,y+.238,z+.545,.077,.583,.896,'Clay.Sill')
            b.box(x,y+.264,z+.995,3.274,.933,.099,'Stone.Granite')
            b.box(x,y+.037,z+.934,3.233,.222,.056,'Tile.Grey')
            b.box(x,y+.243,z+.15,1.796,.804,.112,'Tile.Grey')
            condenser(b,x,y+.017,z+.203)
        for i,x in enumerate((L+6.593,L+7.899)):
            pane(b,x,y+.567,z+1.077,.991,2.376,1,glass[(f+variant+i+2)%4],transom=.731,th=.061)
            b.box(x,y+.493,z+.61,1.014,.317,.919,'Clay.Sill')
            b.box(x,y+.431,z+.244,1.011,.293,.083,'Wall.Honey')
        for xx in (L+2.16,L+12.157):
            if f<3:stripe(b,xx,y-.034,z+.1,.799 if xx<0 else .47,H-.23)
        # 北侧双门与窗扇由共享课室提供。廊板上铺浅釉砖，立柱以里保持通长。
        b.flat(rect(0,4.57,PITCH,3.87),z+.004,'Tile.Ivory')
        for k in range(1,21):
            b.flat(rect(L+k*PITCH/21,4.57,.005,3.85),z+.006,'Paving.Joint')
        for k in range(1,7):
            b.flat(rect(0,rooms.FRONT_WALL+k*.6,PITCH,.005),z+.006,'Paving.Joint')
        b.box(0,D-.361,z+H-.218,PITCH,.58,.436,m)
        tray(b,5.481,z+3.221,z+H-.236,PITCH)
        for xx in NORTH_COLS:
            if cut_side and xx*cut_side>PITCH/2-LINK_W-.21:continue
            b.box(xx,D-.16,z+H*.5,.412,.36,H,'Brick.Gallery')
            masonry(b,(xx-.206,D-.34),(xx+.206,D-.34),z+.035,z+3.47,.083,.24,'Stone.Pearl')
        for xx,w in ((-3.42,4.87),(3.44,5.52)):
            a,c=xx-w*.5,xx+w*.5
            if cut_side>0:c=min(c,PITCH/2-LINK_W)
            if cut_side<0:a=max(a,-PITCH/2+LINK_W)
            b.box((a+c)/2,D-.152,z+.519,c-a,.284,1.035,m)
            b.box((a+c)/2,D-.308,z+.521,c-a,.028,1.027,'Brick.Gallery')
            masonry(b,(a,D-.322),(c,D-.322),z+.03,z+1.032,.083,.242,'Stone.Pearl')
            b.box((a+c)/2,D-.126,z+1.066,c-a+.056,.366,.114,'Tile.Grey')
        for j in range(10):
            b.box(-.944+j*.182,D-.116,z+.539,.021,.043,1.044,'Metal.White')
        b.box(-.09,D-.096,z+1.071,1.998,.082,.071,'Metal.White')
        b.box(-1.895,D-1.507,z+H-.262,1.462,.093,.059,'Light.Cornice')
        b.box(cx,y+.324,z+.159,1.464,.32,.264,'Wall.Sand' if f<3 else 'Wall.Light')
    for s in (-1,1):
        b.box(0,s*(D-.147),ROOF-.102,PITCH,.74,.268,'Wall.Light')
        b.box(0,s*(D+.314),ROOF+.069,PITCH,.258,.125,'Tile.Grey')
    return b.data('教学 · 四联格栅双主窗及北廊 '+str((variant,cut_side)))


def double_hip(b,x,y,z,w,d,h):
    # U06/U07 两级出挑，暗灰滴水、赤陶瓦，下层屋面藏进上层檐影。
    b.box(x,y,z-.123,w-.082,d-.082,.284,'Wall.Ivory')
    b.box(x,y,z+.052,w+.113,d+.113,.162,'Tile.Grey')
    hip(b,x,y,z+.156,w,d,.439,1.231,'Tile.Red',.206)
    b.box(x,y,z+.711,w-2.396,d-2.396,.317,'Wall.Light')
    b.box(x,y,z+.833,w-2.031,d-2.031,.126,'Tile.Grey')
    hip(b,x,y,z+.964,w-1.914,d-1.914,h,ribs=.203,top=.137)

def flat_cap(b,x,y,z,w,d):
    b.box(x,y,z+.64,w,d,1.28,'Wall.Light')
    for dz,over in ((.14,.49),(1.38,.79)):
        b.box(x,y,z+dz,w+over,d+over,.185,'Wall.Ivory')
        b.box(x,y,z+dz+.119,w+over+.064,d+over+.064,.072,'Tile.Grey')

@lru_cache(None)
def tower(s,narrow,window,facilities=False,limit=None,flat=False):
    b=Mesh()
    top=ROOF+.183
    # 砖芯在窗梃之后，突出的两翼墙垛组成窄窗带的窗洞。
    if facilities:
        b.box(0,0,BASE/2,7.896,9.263,BASE,'Brick.Slate')
    else:
        if flat:
            b.box(s*2.63,0,(top+BASE)/2,2.62,9.263,top-BASE,'Wall.Sand')
            b.box(s*1.876,0,BASE/2,1.112,9.263,BASE,'Brick.Slate')
        else:
            b.box(s*2.63,0,top/2,2.62,9.263,top,'Wall.Sand')
    for f in range(5):
        z,h,m=(0,BASE,'Brick.Slate') if not f else (BASE+(f-1)*H,H,'Wall.Sand')
        for side in (-1,1):
            if facilities and side!=s:
                if facilities and f:b.box(side*4.155,-.64,z+h/2,.439,8.049,h,m)
                else:b.box(side*4.155,0,z+h/2,.439,9.329,h,m)
        for x in (-1,1):
            if x<0 and not facilities:
                # 端梯采光墙独立放样，塔芯只封余下的侧跨。
                b.box(s*2.6,-4.85,z+h/2,3.6,.52,h,m)
                continue
            start=len(b.v)
            y=-6.92 if facilities and f and x==1 else -5.11
            w=3.35 if narrow else 4.749
            for t in (-1,1):
                b.box(t*(8.8+w)*.25,y+.261,z+h/2,(8.8-w)*.5,.524,h,m)
            b.box(0,y+.261,z+.289,w+.147,.52,.578,m)
            b.box(0,y+.262,z+h-.259,w+.144,.52,.518,m)
            if flat:
                pane(b,0,y+.19,z+.568,w,h-1.086,4,'Glass.Window')
            else:
                slim_lights(b,0,y+.055,z+.568,w-.086,h-1.107,4 if narrow else 6,m)
            if x==1:b.v[start:]=[(-u,-v,zz) for u,v,zz in b.v[start:]]
            if x==1 and f and not facilities:
                b.v[start:]=[(s*2.6+u*3.6/8.8,v,zz) for u,v,zz in b.v[start:]]
        # 端面带窄侧窗与金字，凹进字心、窗套及贯通垛墙。
        start=len(b.v)
        y=-4.441
        for k in (-1,1):
            b.box(k*4.176,y+.131,z+h*.5,1.864,.341,h,m)
        if flat and not f:
            # 东侧深灰砖门斗，窗下退进 1.8 米。
            b.box(0,y+1.027,3.901,6.73,2.024,.958,'Brick.Slate')
            for u in (-3.06,0,3.06):
                b.box(u,y+.981,1.746,.456,2.14,3.492,'Brick.Slate')
            b.box(0,y+.009,3.48,6.74,.384,.213,'Stone.Slate')
            for u in (-1.53,1.53):
                b.box(u,y+1.946,1.922,2.617,.117,3.176,'Wall.SchoolLime')
        elif flat:
            for u,l in ((-1.721,3.09),(1.532,.384),(3.14,.24)):
                b.box(u,y+.24,z+h/2,l,.38,h,m)
            for u in (.584,2.372):
                b.box(u,y+.24,z+.5175,1.52,.38,1.035,m)
                b.box(u,y+.24,z+h-.338,1.52,.38,.676,m)
                pane(b,u,y+.195,z+1.035,1.52,h-1.711,2,'Glass.Window')
        elif narrow and facilities and f==0 and s==-1:
            b.box(-1.63,y+.24,h/2,3.28,.38,h,m)
            b.box(3.01,y+.24,h/2,.53,.38,h,m)
            b.box(1.38,y+.24,.698,2.76,.38,1.396,m)
            b.box(1.38,y+.24,3.824,2.76,.38,1.112,m)
            pane(b,.874,y+.216,1.44,1.699,1.81,2,'Glass.Window')
        elif window:
            w=1.483
            for u,l in ((-2.542,1.429),(1.452,3.734)):
                b.box(u,y+.249,z+h*.5,l,.388,h,m)
            for off,ht in ((.594,1.188),(h-.314,.629)):
                b.box(-1.108,y+.255,z+off,1.519,.378,ht,m)
            pane(b,-1.108,y+.213,z+1.17,w,2.147 if f else 2.456,2,'Glass.Window',transom=.711)
            stripe(b,1.478,y+.05,z,3.419,h,'Brick.Joint' if f==0 else 'Clay.Trim',.155 if f==0 else .148)
        else:
            b.box(0,y+.241,z+h*.5,6.563,.413,h,m)
            stripe(b,0,y+.031,z,6.39,h,'Brick.Joint' if f==0 else 'Clay.Trim',.155 if f==0 else .148)
        if facilities and f:
            b.box(s*4.23,-4.22,z+h/2,4.94,.36,h,m)
        a=s*pi/2
        b.v[start:]=[(u*cos(a)-v*sin(a),u*sin(a)+v*cos(a),zz) for u,v,zz in b.v[start:]]
    if facilities:
        b.box(0,5.95,top-.13,9.11,2.43,.26,'Tile.Grey')
        b.box(0,6.94,top+.063,9.19,.25,.158,'Stone.Marble')
    for z,w,d,h,m in [(.123,9.058,10.427,.246,'Stone.Basalt'),(.291,9.114,10.526,.095,'Stone.Slate'),
                       (BASE-.219,9.06,10.45,.163,'Stone.Slate'),(BASE-.065,9.29,10.719,.145,'Tile.Grey'),
                       (top+.046,9.017,10.411,.178,'Wall.Ivory'),(top+.774,8.921,10.326,1.439,'Wall.Light'),
                       (top+1.543,9.341,10.756,.142,'Tile.Grey')]:
        if flat and z>top:continue
        if facilities and z==BASE-.065:z-=.016
        if not facilities and z<BASE and z>.35:
            for side in (-1,1):b.box(0,side*(d/2-.14),z,w,.28,h,m)
            b.box(s*(w/2-.14),0,z,.28,d,h,m)
        else:b.box(0,0,z,w,d,h,m)
    if flat:
        flat_cap(b,0,0,top,8.86,10.34)
    else:
        for side in (-1,1):
            pane(b,0,side*4.57,top+1.635,6.576,1.298,5,'Glass.Study')
            b.box(side*3.95,0,top+2.26,.075,7.65,1.28,'Glass.Study')
        for t in (-1,1):
            b.box(0,t*5.147,top+.256,4.821,.429,1.439,'Wall.Light')
            b.box(0,t*5.179,top-.493,5.093,.576,.129,'Wall.Ivory')
            b.box(0,t*5.367,top+.507,2.598,.085,.79,'Wall.Ivory')
            b.box(t*4.432,0,top+.296,.452,5.246,1.418,'Wall.Light')
            b.box(t*4.477,0,top-.441,.594,5.497,.137,'Wall.Ivory')
            for r in (-1,1):
                x,v=r*3.692,t*4.346
                b.box(x,v,top+2.45,1.106,1.134,1.75,'Wall.Light')
                b.box(x,v,top+1.703,1.21,1.259,.21,'Stone.Pearl')
                b.box(x,v,top+3.155,1.294,1.355,.272,'Wall.Ivory')
                for d in (-1,1):
                    b.box(x+d*.413,v+t*.562,top+2.408,.159,.126,1.498,'Wall.Ivory')
                wash(b,r*2.635,t*5.242,BASE+.055)
                wash(b,r*4.543,t*3.118,BASE+.055,pi/2)
            b.box(0,t*4.67,top+3.13,8.73,.359,.428,'Wall.Ivory')
            b.box(t*3.981,0,top+3.13,.357,9.399,.428,'Wall.Ivory')
            b.box(0,t*4.615,top+2.891,3.062,.142,.086,'Light.Cornice')
        b.box(0,0,top+3.259,9.98,11.254,.184,'Clay.Sill')
        double_hip(b,0,0,top+3.527,10.163,11.564,1.512)
        b.tube((0,0,top+5.973),(0,0,top+6.807),.022,'Metal.Zinc',6,.011)
    # 立德楼东端两座原塔的屋檐出挑过界；只收回墙面以外的檐口与压顶。
    if limit is not None:
        face=4.43
        over=max(u for u,v,z in b.v)-face
        r=min(1.,(limit-face)/over)
        b.v=[(u if u<=face else face+(u-face)*r,v,z) for u,v,z in b.v]
    return b.data('教学 · '+('双挑檐' if flat else '重檐')+str((s,narrow,window,facilities)))

@lru_cache(None)
def notice_wall():
    """6527 尽头的浅墙、四皮白瓷裙、消防箱和木框图板。公告内容不可辨。"""
    b=Mesh()
    high=BASE-.32
    skirt=FLOOR+1.24
    b.box(0,-.015,(skirt+high)/2,9.76,.032,high-skirt,'Wall.SchoolLime')
    b.box(0,-.013,FLOOR+.62,9.76,.036,1.24,'Tile.SchoolWhite')
    for j in range(1,5):
        stripe_z=FLOOR+.31*j
        b.box(0,-.032,stripe_z,9.76,.004,.006,'Stone.Granite')
    for j in range(-7,8):
        b.box(.62*j,-.032,FLOOR+.62,.004,.003,1.236,'Stone.Granite')
    b.box(-1.05,-.058,FLOOR+1.062,.804,.062,1.707,'Red.Wine')
    b.box(-1.05,-.095,FLOOR+1.062,.719,.022,1.607,'Door.Vermilion')
    b.box(-.787,-.114,FLOOR+1.065,.038,.033,.198,'Metal.Zinc')
    for x,w in ((.045,.975),(2.43,3.451)):
        b.box(x,-.064,FLOOR+1.717,w,.084,1.456,'Wood.Shadow')
        b.box(x,-.109,FLOOR+1.717,w-.138,.014,1.314,'Wood.Cedar')
    for i,(x,w,h) in enumerate(((.045,.716,1.055),(1.32,.824,.943),(2.36,.962,.914),(3.492,.746,.98))):
        b.box(x,-.122,FLOOR+1.674,w,.016,h,'Stone.Marble' if i!=2 else 'Paving.Edge')
        b.box(x,-.131,FLOOR+1.989,w*.79,.005,.074,'Door.Vermilion')
        for k in range(5):
            b.box(x,-.131,FLOOR+1.811-.105*k,w*(.67+.12*cos(i+2*k)),.005,.031,'Stone.Granite')
    return b.data('教学 · 梯井内侧白瓷公告墙')

# 西跑向南，半层平台折返向北。首层南门可从东跑下方直达北侧起步厅。
STAIR_LEVELS=(FLOOR,BASE,BASE+H,BASE+2*H,BASE+3*H)
TURN,HEAD=-1.08,3.24
AXIS,WIDTH=1.13,2.12
HALF_STEPS=12
GOING=(HEAD-TURN)/HALF_STEPS
SWITCH=-2.37
EXIT_Y=4.41

def flight(z,top,side):
    rise=(top-z)/(2*HALF_STEPS)
    base=z if side<0 else (z+top)/2
    start=HEAD if side<0 else TURN
    for k in range(HALF_STEPS):
        yield side*AXIS,start+side*GOING*(k+.5),base+rise*(k+1)

def screen(b,x,y,w,n,low=BASE):
    # 独立金属翼片，背后为真实开口。
    for i in range(n):
        u=x+((i+.5)/n-.5)*w
        b.box(u,y,(low+ROOF)/2,.097,.263,ROOF-low,'Metal.School')
        b.box(u,y-.134,(low+ROOF)/2,.048,.014,ROOF-low,'Red.Rib')

def stair_windows(b,back,front,width,low):
    # 从后沿到外皮留连续的六条光井，避免层间实体挡住半层采光。
    depth=back-front
    cy=(back+front)/2
    def fill(a,c):
        b.box(0,cy,(a+c)/2,width,depth,c-a,'Wall.SchoolLime')
    for z,top in zip(STAIR_LEVELS,STAIR_LEVELS[1:]):
        sill=(z+top)/2+1.54
        fill(low,sill)
        low=sill+1.981
        for i in range(-3,4):
            b.box(i*.672,cy,sill+.9905,.241,depth,1.981,'Wall.SchoolLime')
        for side in (-1,1):
            b.box(side*(width+4.26)/4,cy,sill+.99,(width-4.26)/2,depth,1.98,'Wall.SchoolLime')
        for i in range(6):
            b.box((i-2.5)*.672,front+.115,sill+.99,.431,.026,1.981,'Glass.School')
    fill(low,ROOF)

def rail_run(b,z,top,side,shift,wall):
    mid=(z+top)/2
    rise=(mid-z)/HALF_STEPS
    a,c,h=(HEAD,TURN,z) if side<0 else (TURN,HEAD,mid)
    a+=shift;c+=shift
    steel='Steel.Brushed'
    def p(u,t,dz):
        return (side*u,a+(c-a)*t,h+rise*.5+(mid-z)*t+dz)
    for i in range(2*HALF_STEPS):
        t=(i+.5)/(2*HALF_STEPS)
        b.tube(p(.1,t,-.056),p(.1,t,1.),.017,steel,6)
    for dz,r in ((.112,.018),(1.,.037)):
        b.tube(p(.1,0,dz),p(.1,1,dz),r,steel)
    b.tube(p(wall-.112,0,.923),p(wall-.112,1,.923),.034,steel)
    for t in (.064,.36,.664,.94):
        b.tube(p(wall,t,.842),p(wall-.112,t,.842),.016,steel,8)
        b.tube(p(wall-.112,t,.842),p(wall-.112,t,.923),.016,steel,8)
    for k in range(5):
        z0=k*.35-.25
        b.beam(p(wall,0,z0+.174),p(wall,1,z0+.174),.042,.348,'Tile.SchoolWhite')
        b.beam(p(wall-.003,0,z0+.35),p(wall-.003,1,z0+.35),.043,.005,'Stone.Granite')

def landing_trim(b,back,turn,mid,wall):
    for side in (-1,1):
        b.box(side*wall,(back+turn)/2,mid+.7,.038,turn-back,1.4,'Tile.SchoolWhite')
    b.box(0,back+.021,mid+.7,wall*2,.042,1.4,'Tile.SchoolWhite')
    for j in range(4):
        b.box(0,back+.044,mid+.35*(j+1),wall*2,.004,.006,'Stone.Granite')
    b.box(-.863,back+.056,mid+1.14,1.226,.022,.589,'Wall.Ivory')
    for dz,m in ((.882,'Red.Ceremony'),(1.397,'Metal.Teal')):
        b.box(-.863,back+.07,mid+dz,1.226,.008,.074,m)
    b.box(.61,back+.084,mid+.45,.348,.065,.154,'Metal.Black')
    b.box(.67,back+.12,mid+.45,.107,.011,.099,'Sign.Exit')
    for d in (-1,1):
        b.beam((.506,back+.12,mid+.45),(.556,back+.12,mid+.45+d*.035),.014,.016,'Sign.Exit')
    b.box(.561,back+.121,mid+.45,.086,.012,.015,'Sign.Exit')

def posters(h,v):
    for z,top in zip(STAIR_LEVELS,STAIR_LEVELS[1:]):
        for text,dz in (('既然选择了远方',1.226),('便只顾风雨兼程',1.066)):
            lettering(text,h-.863,v+.08,(z+top)/2+dz,.962,.115,.007,'Sign.Navy',angle=pi)

def lift_lobby(title,x,v,s):
    b=Mesh()
    for u,m in ((-3.724,'Steel.Brushed'),(-2.194,'Door.Chestnut')):
        b.box(u,-.046,FLOOR+1.236,1.382,.072,2.472,'Metal.Frame')
        for k in (-1,1):
            b.box(u+k*.318,-.089,FLOOR+1.189,.625,.052,2.37,m)
            if u>-3:b.box(u+k*.081,-.145,FLOOR+1.056,.028,.069,.257,'Steel.Brushed')
    b.box(-4.586,-.061,FLOOR+1.116,.136,.08,.322,'Metal.Frame')
    for dz in (1.067,1.166):
        b.tube((-4.586,-.1,FLOOR+dz),(-4.586,-.121,FLOOR+dz),.023,'Metal.White')
    b.link(title+' · 电梯厅',x,v,0,s*pi/2)
    nav.block(title+'电梯厅门面',x+s*.09,v-3.12*s,.183,3.22,FLOOR,FLOOR+2.5)

def guides(title,h,v,s):
    b=Mesh()
    for f,z in enumerate(STAIR_LEVELS[1:],2):
        # 楼梯侧壁红色亚克力平面图及悬吊层牌
        u=s*2.184
        b.box(u,1.52,z+1.87,.062,1.32,.786,'Red.Ceremony')
        for k in range(7):
            dy=1.52+(k-3)*.168
            b.box(u-s*.035,dy,z+1.842,.013,.158,.173,'Wall.Ivory')
            b.box(u-s*.044,dy,z+1.853,.01,.092,.014,'Sign.Navy')
            b.box(u-s*.044,dy,z+1.817,.01,.062,.008,'Sign.Navy')
            b.box(u-s*.044,dy-.058,z+1.757,.01,.027,.036,'Red.Wine')
        b.box(u-s*.044,1.365,z+1.714,.01,.041,.048,'Gold.Letters')
        b.box(u-s*.036,1.52,z+1.626,.014,1.176,.071,'Wall.Light')
        for t in (-1,1):
            for a in (-1,1):b.box(u-s*.039,1.52+t*.611,z+1.87+a*.347,.022,.032,.032,'Steel.Brushed')
        lettering(str(f)+'F',h+u-s*.043,v+1.52,z+2.107,.29,.142,.014,'Metal.White',font='simkai.ttf',angle=-s*pi/2)
        for t in (-1,1):b.box(1.74*s,4.54+t*.441,z+3.413,.022,.022,.63,'Metal.Frame')
        b.box(1.74*s,4.54,z+2.949,.099,1.16,.322,'Metal.Black')
        for t in (-1,1):
            lettering(str(f)+'F',h+1.74*s+t*.061,v+4.54,z+2.949,.414,.191,.019,'Metal.White',font='simkai.ttf',angle=t*pi/2)
        b.tube((s*2.223,3.002,z+1.68),(s*2.223,3.26,z+1.68),.217,'Red.Wine',32)
        lettering(str(f)+'F',h+s*2.223,v+3.27,z+1.68,.31,.153,.017,'Metal.White',font='simkai.ttf',angle=pi)
    b.link(title+' · 梯廊导视',h,v)

@lru_cache(None)
def stairbay():
    """穿堂首层、双跑明梯与北廊。平台模板只覆盖梯口以外，不穿过斜跑。"""
    b=Mesh()
    tiled_slab(b,START-8.8,2*LANDING)
    wall='Wall.SchoolLime'
    steel='Steel.Brushed'
    for side in (-1,1):
        # 首层南北开口方向相反，右手侧为背漆朱红门套。
        x=-side*AXIS
        for t in (-1,1):
            tiled_pier(b,t*2.168,side*5.641,.552,1.702,side)
            b.box(x+t*.79,side*5.036,FLOOR+1.41,.099,.204,2.82,'Door.Vermilion')
        b.box(side*.776,side*5.036,FLOOR+1.4,2.126,.219,2.8,'Brick.Slate')
        b.box(x,side*5.036,FLOOR+2.812,1.664,.211,.105,'Red.Wine')
        b.box(0,side*5.036,FLOOR+3.121,3.787,.232,.545,'Brick.Slate')
        b.box(x,side*5.165,FLOOR+3.042,.617,.059,.203,'Board.Green')
        b.box(x,side*5.198,FLOOR+3.046,.387,.016,.045,'Light.Room')
        b.box(0,side*6.437,BASE-(.039 if side>0 else .526),4.971,.651,.104,'Tile.Grey')
        if side>0:b.box(0,5.77,BASE-.359,4.89,1.49,.415,'Stone.Slate')
        # 向外廊一侧的墙结束于梯段顶，与首层公告栏齐边。
        b.box(side*2.331,-.024,(FLOOR+BASE)/2,.207,9.712,BASE-FLOOR,'Brick.Slate')
        b.box(side*2.331,-.861,(BASE+ROOF)/2,.207,8.202,ROOF-BASE,wall)
        screen(b,0,side*6.334,4.82,15)
        if side<0:continue
        for z in STAIR_LEVELS[1:]:
            mat='Wall.Light' if z==STAIR_LEVELS[-1] else 'Wall.Sand'
            outer=side*6.015+(.177 if side>0 else 0)
            b.box(0,outer,z+.423,4.9,.214,.846,mat)
            b.box(0,outer,z+.882,4.9,.282,.079,'Tile.Grey')
            b.box(0,outer,z+H-.302,4.9,.352,.604,mat)
            for t in (-1,1):
                b.box(t*2.313,side*6.044+(.151 if side>0 else 0),z+H*.5,.265,.255,H,mat)
    stair_windows(b,-4.9,-6.096,4.89,FLOOR+2.8)
    b.box(0,0,ROOF-.127,4.901,12.998,.254,wall)
    # 封住底跑下方，保留东跑下的南北通道（八道基准净高 1.855 m）。
    b.box(-AXIS,(TURN+HEAD)/2,FLOOR+.057,WIDTH,HEAD-TURN,.114,'Stone.Slate')
    for z,top in zip(STAIR_LEVELS,STAIR_LEVELS[1:]):
        mid=(z+top)/2
        rise=(mid-z)/HALF_STEPS
        b.box(0,(TURN-4.9)/2,mid-.072,4.887,TURN+4.9,.144,'Stone.Pearl')
        b.box(0,(HEAD+6.506)/2,top-.118,4.9,6.506-HEAD,.236,'Wall.Ivory')
        b.flat(rect(0,4.873,4.9,3.266),top+.003,'Tile.Ivory')
        # 梯厅与外廊为相邻实例，用整块压缝石跨越局部坐标的接边。
        for side in (-1,1):
            b.box(side*2.45,4.575,top-.023,.19,2.47,.058,'Stone.Pearl')
        b.box(0,4.413,top-.29,1.314,.129,.103,'Light.Room')
        if z!=FLOOR:
            b.box(0,-3.413,mid-.182,1.314,.123,.075,'Light.Room')
        landing_trim(b,-4.9,TURN,mid,2.22)
        for side in (-1,1):
            steps_run=list(flight(z,top,side))
            for i,(x,y,h) in enumerate(steps_run):
                b.box(x,y,h-(rise+.127)/2,WIDTH,GOING,rise+.127,'Stone.Pearl')
                b.flat(rect(x,y,WIDTH,GOING-.004),h+.002,'Tile.Stair')
                for d in (.042,.071):
                    b.flat(rect(x,y-side*(GOING/2-d),WIDTH-.024,.012),h+.003,'Stone.Slate')
                if z==FLOOR and side<0 and i>0:
                    b.box(x,y,(h+FLOOR-.144)/2,WIDTH,GOING,h-FLOOR-.144,'Wall.Ivory')
            rail_run(b,z,top,side,0,2.22)
        b.box(0,TURN,mid+1.004,.24,.072,.067,'Steel.Brushed')
        b.box(0,HEAD,top+1.004,.24,.072,.067,'Steel.Brushed')
    # 五层平台西半边临空，独立封挡。
    top=STAIR_LEVELS[-1]
    b.box(-AXIS,HEAD,top+.522,WIDTH,.123,1.044,'Wall.Ivory')
    b.box(-AXIS,HEAD,top+1.07,WIDTH+.09,.169,.07,'Steel.Brushed')
    return b.data('教学 · 穿堂双跑宽梯与北廊平台')

def open_stairs(title,h,v,s,j):
    posters(h,v-4.9)
    lift_lobby(title,h+s*2.45,v,s)
    guides(title,h,v,s)
    place(stairbay(),title+' · 双跑楼梯',h,v)
    def point(x,y):return h+x,v+y
    for t in (-1,1):
        tag=title+('南' if t<0 else '北')+'梯厅'
        x=h-t*AXIS
        for k in (-1,1):
            nav.block(tag+'门垛',h+k*2.168,v+t*5.641,.552,1.702,0,BASE)
            nav.block(tag+'门套',x+k*.79,v+t*5.036,.099,.204,FLOOR,FLOOR+2.81)
        nav.block(tag+'侧壁',h+t*.776,v+t*5.036,2.126,.219,FLOOR,BASE)
        nav.opening(tag+'通口',(x-.73,v+t*5.036),(x+.73,v+t*5.036),FLOOR,2.76)
        ROUTES[tag+'门前']=[(x,v+t*8.32),(x,v+t*4.41)]
        nav.block(tag+'格栅',h,v+t*6.012+(.177 if t>0 else 0),4.9,.273,BASE,ROOF)
        nav.block(tag+'下墙',h+t*2.331,v-.024,.207,9.712,FLOOR,BASE)
        nav.block(tag+'上墙',h+t*2.331,v-.861,.207,8.202,BASE,ROOF)
    nav.block(title+'南侧梯墙',h,v-4.975,4.884,.166,BASE-.9,ROOF)
    nav.block(title+'首层半台护墙',h,v-4.705,4.86,.17,(FLOOR+BASE)/2,BASE-.28)
    nav.block(title+'中扶手',h,v+(HEAD+TURN)/2,.264,HEAD-TURN+.04,FLOOR,ROOF)
    nav.block(title+'底跑背墙',h-AXIS,v+TURN,WIDTH,.07,FLOOR,(FLOOR+BASE)*.5-.18)
    nav.block(title+'五层护栏',h-AXIS,v+HEAD,WIDTH,.16,STAIR_LEVELS[-1],ROOF)
    bottom=point(-AXIS,EXIT_Y)
    through=[point(AXIS,-8.32),point(AXIS,EXIT_Y),bottom,point(-AXIS,8.32)]
    ROUTES[title+'南门经半平台下穿至北门']=through
    # 整条上行从首层选面；返程及每一层独立进出线路均明确起步脚高。
    path=[point(-AXIS,8.32),bottom]
    # 南、中翼经北口，北翼从院内南口下穿至同一梯脚。绕开花池和重檐门柱。
    t=1 if j<2 else -1
    court=[point((u-11.25)*s,t*d) for u,d in
           ((5.532,SPACE/2),(9.46,SPACE/2),(9.46,8.32))]
    approach=court+(path if t==1 else through[:-1])
    for f,(z,top) in enumerate(zip(STAIR_LEVELS,STAIR_LEVELS[1:])):
        name=title+'%d层'%(f+2)
        faces=[]
        for side in (-1,1):
            for x,y,height in flight(z,top,side):
                faces.append([pt(q,height) for q in rect(h+x,v+y,WIDTH,GOING)])
        nav.upper_surface(name+'双跑梯','stairs',faces)
        nav.upper_deck(name+'半层休息台','landing',rect(h,v+(TURN-4.9)/2,4.887,TURN+4.9),(z+top)/2)
        nav.upper_deck(name+'梯厅','landing',rect(h,v+(HEAD+6.506)/2,4.9,6.506-HEAD),top)
        path.extend([point(-AXIS,SWITCH),point(AXIS,SWITCH),point(AXIS,EXIT_Y)])
        branch=path+[point(2.45*s,EXIT_Y),point(3.63*s,rooms.HALL)]
        ROUTES[name+'北门上外廊']=branch
        nav.upper_routes({name+'返回首层':branch[::-1]},top)
        if f==0:
            a=h+s*(centres(j,0)[0]-11.25)+rooms.CX
            route=approach+branch[2:]+[(a+rooms.FRONT,v+rooms.HALL),
                (a+rooms.FRONT,v+rooms.CY+2.07),(a-3.27,v+rooms.CY+1.58),
                (a-3.27,v+rooms.CY),(a+rooms.REAR,v+rooms.CY),(a+rooms.REAR,v+rooms.HALL)]
            ROUTES[title+'红棚院门经双跑梯至201教室']=route
            nav.upper_routes({title+'201教室经双跑梯回院门':route[::-1]},top)
        if f<3:path.append(bottom)

@lru_cache(None)
def endwall(s):
    # U03、V6.3 暖砖山墙，向北伸出外廊，五层通风口百叶。
    b=Mesh()
    for f in range(5):
        z,h,m=(0,BASE,'Brick.Slate') if not f else (BASE+(f-1)*H,H,'Wall.Light' if f==4 else 'Wall.Sand')
        y=-.488
        x=s*2.131
        b.box(0,y+.673,z+h/2,10.246,.852,h,m)
        # 转角返砖封住楼板、山墙与南窗楣之间的拼缝。
        b.box(-s*4.958,y+.451,z+h/2,.342,1.115,h,m)
        for u,v in [(-5.124,x-.816),(x+.816,5.124)]:
            b.box(.5*(u+v),y+.137,z+h/2,v-u,.286,h,m)
            stripe(b,(u+v)*.5,y-.008,z,v-u,h,'Brick.Joint' if f==0 else 'Clay.Trim' if f<4 else 'Stone.Pearl',.157 if not f else .148)
        wh=2.2 if f<4 else 1.204
        for k,t in [(.57,1.14),((h+1.14+wh)/2,h-1.14-wh)]:
            b.box(x,y+.146,z+k,1.634,.288,t,m)
        pane(b,x,y+.155,z+1.146,1.635,wh,2,'Glass.Window' if f<4 else 'Glass.Recess',transom=.692)
        if f==4:
            for j in range(11):b.box(x-.76+j*.151,y-.007,z+1.737,.031,.112,1.153,'Metal.Aluminium')
        if f in (0,3,4):
            b.box(0,-.183,z+h-.029,10.51,.903,.135,'Tile.Grey' if f!=3 else 'Wall.Honey')
        if f:
            u=s*6.525
            b.box(u,-.07,z+.523,2.994,.314,1.045,m)
            b.box(u,-.072,z+1.106,3.003,.373,.129,'Tile.Grey')
            b.box(u,-.07,z+h-.181,2.961,.484,.361,m)
            b.box(s*7.819,-.046,z+h*.5,.425,.479,h,m)
            b.box(u,-.093,z+h-.392,1.12,.161,.05,'Light.Cornice')
        else:
            b.box(s*7.82,-.043,BASE/2,.43,.496,BASE,'Brick.Slate')
    b.box(0,0,ROOF+.266,10.344,.942,.515,'Wall.Light')
    b.box(0,0,ROOF+.582,10.535,1.042,.154,'Tile.Grey')
    return b.data('教学 · 端墙象牙带与百叶 '+str(s))

@lru_cache(None)
def roof(n):
    b=Mesh()
    L=n*PITCH+4.9
    # 航拍 2.3 秒：灰色顶板在四道斜瓦之间下凹，两侧连续压脊，槽内有水箱和通风罩。
    b.box(0,0,ROOF+.056,L+1.053,14.166,.225,'Tile.Grey')
    b.box(0,0,ROOF+.204,L+.967,14.05,.099,'Wall.Light')
    hip(b,0,0,ROOF+.35,L+.968,14,1.595,4.787,'Tile.Clay',.224,well=True)
    length=L-8.606
    b.box(0,0,ROOF+1.023,length,4.426,.136,'Stone.Pearl')
    for s in (-1,1):
        b.box(0,s*2.21,ROOF+1.504,length,.139,.961,'Wall.Light')
        b.box(0,s*2.161,ROOF+1.984,length+.212,.278,.106,'Stone.Marble')
        b.box(s*(length*.5-.042),0,ROOF+1.527,.15,4.41,.925,'Wall.Ivory')
        b.box(0,s*1.872,ROOF+1.144,length-.19,.19,.069,'Stone.Granite')
        for j in range(n):
            x=(j-(n-1)*.5)*(length-5.81)/(n-1)
            b.box(x,s*2.044,ROOF+1.514,.306,.275,.886,'Wall.Ivory')
    for i in range(n//2):
        x=(i-(n//2-1)*.5)*PITCH*1.61
        b.box(x,.432,ROOF+1.184,2.441,1.741,.181,'Stone.Slate')
        b.box(x,.432,ROOF+1.52,1.946,1.256,.557,'Metal.Aluminium')
        for j in range(3):
            b.cyl(x+(j-1)*.57,.432,ROOF+1.824,.237,.052,'Vent.Brown',12)
            for k in (-1,0,1):b.box(x+(j-1)*.57,.432+k*.113,ROOF+1.86,.461,.026,.021,'Metal.Zinc')
    return b.data('教学 · 赤陶围坡与低位设备槽 %d 跨'%n)

@lru_cache(None)
def skywalk(s,qide):
    """A22、U19。连桥两面都是有净空的栏板与立柱，中段露出白色竖栏。"""
    b=Mesh()
    length=SPACE-2*D
    for j in range(5):
        z=BASE+H*j
        m='Wall.Light' if j>=3 else 'Wall.Sand'
        b.box(0,0,z-.099,4.18,length+.179,.198,'Stone.Pearl' if j!=4 else 'Tile.Grey')
        for sx in (-1,1):
            x=sx*1.921
            b.box(x,0,z-.299,.314,length+.127,.397,'Brick.Slate' if not j else m)
            if j==4:continue
            for sy in (-1,1):
                u=(length+4.102)/4
                w=(length-4.102)/2
                if not j and sx==-s and sy>0:
                    u,w=(length/2+8.47)/2,length/2-8.47
                # 2–4F 暖砖、5F 浅色。启德中央实墙，两侧不锈钢透栏。
                if qide and w>3:
                    steel_span=1.261
                    for outer in (-1,1):
                        cy=sy*(u+outer*(w-steel_span)/2)
                        for i in range(10):
                            b.box(x,cy+(i-4.5)*.124,z+.537,.032,.028,1.064,'Steel.Brushed')
                        b.box(x,cy,z+1.073,.095,steel_span,.071,'Steel.Brushed')
                    w-=2*steel_span
                b.box(x,sy*u,z+.515,.279,w,1.031,m)
                b.box(x,sy*u,z+1.071,.404,w,.106,'Tile.Grey')
                for v,wd in ((2.067,.303),(.537,.232),(8.47,.456),(length*.5-.167,.334)):
                    b.box(x,sy*v,z+H*.5,.324,wd,H,m)
                b.box(x,sy*.534,z+H*.5,.366,.092,H,'Wall.Ivory')
            b.box(x,0,z+.515,.281,4.102,1.031,m)
            b.box(x,0,z+1.071,.404,4.102,.106,'Tile.Grey')
    for s in (-1,1):
        for j in range(4):
            x=s*1.778
            z=BASE+j*H
            b.box(x,0,z-.061,.593,length+.29,.126,'Stone.Granite')
            b.box(0,4.57*s,z-.264,.138,1.504,.077,'Light.Cornice')
    for y in (-8.47,-2.062,2.062,8.47):
        for x in (-1.834,1.834):
            column(b,x,y,.524,.619)
    # 桥顶的灰色天沟和金属泛水
    for x in (-2.021,2.021):b.box(x,0,ROOF+.065,.143,length,.146,'Metal.Aluminium')
    b.box(0,0,ROOF+.006,3.875,length,.031,'Stone.Pearl')
    return b.data('教学 · 四层跨院空廊')

@lru_cache(None)
def kiosk(single):
    b=Mesh()
    for sx in (-1,1):
        for sy in (-1,1):
            x,v=sx*2.74,sy*3.419
            column(b,x,v,.804,.781)
            body=rect(x,v,.806,.783)
            b.prism(body,.235,3.835,'Brick.SchoolSplit')
            for a,c in zip(body,body[1:]+body[:1]):
                masonry(b,a,c,.35,3.82,.099,.287)
            b.box(x,v,.423,.884,.852,.139,'Stone.Slate')
            b.box(x,v,3.679,.869,.843,.13,'Stone.Granite')
            b.box(x,v,4.01,1.05,1.027,.389,'Wall.Ivory')
            b.box(x,v,4.276,1.202,1.149,.152,'Stone.Pearl')
            b.box(x+.364*sx,v,2.856,.081,.367,.284,'Light.Cornice')
        b.box(sx*2.744,0,4.471,.957,7.628,.57,'Wall.Light')
        b.box(0,sx*3.415,4.451,5.532,.864,.526,'Wall.Light')
        b.box(sx*2.74,0,3.982,.816,6.238,.321,'Brick.SchoolSplit')
        b.box(sx*2.74,0,4.167,.925,6.476,.09,'Tile.Grey')
        b.box(0,sx*7.654,4.083,3.54,8.271,.387,'Brick.Slate')
        b.box(0,sx*7.654,4.338,3.827,8.271,.133,'Tile.Grey')
        # 两侧横栏止于门柱，院门中央留通道。
        b.box(0,sx*7.611,FLOOR+.637,.094,7.652,.069,'Metal.Zinc')
        b.box(0,sx*7.611,FLOOR+1.081,.156,7.652,.103,'Metal.Aluminium')
        for j in range(38):b.box(0,sx*(3.814+j*.203),FLOOR+.552,.044,.029,1.063,'Metal.Zinc')
        b.box(0,sx*7.598,FLOOR+.071,.172,7.631,.104,'Stone.Granite')
    b.box(0,0,4.739,7.117,8.261,.212,'Wall.Ivory')
    b.box(0,0,4.557,1.471,.427,.077,'Light.Cornice')
    if single:
        hip(b,0,0,4.859,8.55,9.363,1.174,ribs=.21)
        return b.data('教学 · 启德单檐院门')
    double_hip(b,0,0,4.859,8.55,9.363,1.005)
    return b.data('教学 · 重檐院门')

@lru_cache(None)
def pavers():
    b=Mesh()
    rng=Random(70)
    for j in range(12):
        for i in range(10):
            b.flat(rect(.49+.98*i,.36+.72*j,.965,.707),.021,rng.choices(
                   ['Paving.Light','Paving.Ground','Stone.Pearl'],[6,12,2])[0])
    return b.data('教学 · 庭院石砖')

def pavement(tag,x,s,y0):
    b=Mesh()
    low=y0-9.41 if tag=='启德楼' else 28.017
    high=y0+2*SPACE+9.124
    center=x+s*48.813
    b.flat(rect(center,(high+low)*.5,99.27,high-low),.014,'Paving.Joint')
    # 九排与两条巷道共用一份铺地模板。
    for i in range(10):
        for j in range(10 if tag=='启德楼' else 11):
            place(pavers(),'院内条石',center-49.+9.8*i,low+8.64*j,0)
    b.flat(rect(center,high-1.6005,99.24,3.201),.022,'Paving.Ground')
    for j in range(3):
        v=y0+j*SPACE
        # U19 线性排水沟移至踏步外。坡口贯通，沟面齐平。
        for t in (-1,1):
            span=(64.422 if j==0 else 96.932)
            for dy,w,m in ((.121,.108,'Stone.Slate'),(.233,.075,'Paving.Edge')):
                b.flat(rect(x+s*span/2,v+t*(LANDING+2*TREAD+dy),span,w),.026,m)
    if tag!='启德楼':
        b.flat(rect(center,(28.011+37.94)/2,98.12,9.925),.023,'Paving.Light')
        for i in range(41):
            b.flat(rect(center-48+i*2.4,32.876,.017,9.69),.026,'Paving.Joint')
    b.link(tag+' · 铺地与排水线')
    nav.deck(tag+'院落','courtPaving',rect(center,(high+low)*.5,99.27,high-low),COURT)
    if tag!='启德楼':
        # 衔接门内横向步行广场
        b=Mesh()
        u=x+s*46.731
        for k in range(13):
            b.flat(rect(x+s*(1.31+k*7.73),32.787,.103,8.717),.031,'Paving.Edge')
        b.flat(rect(u,30.283,94.716,.092),.032,'Stone.Granite')
        b.link(tag+' · 广场延伸缝')

@lru_cache(None)
def steps(width):
    """最上一级即瓷砖地坪，踩面和槽线均在下一级踢面内收。"""
    b=Mesh()
    for k in range(2):
        z=FLOOR-(k+1)*RISE
        b.prism(rect(0,(k+.5)*TREAD,width,TREAD),.012,z,'Stone.Pearl')
        for gap in (.036,.065):
            b.flat(rect(0,(k+1)*TREAD-gap,width,.012),z+.001,'Stone.Slate')
        n=round(width/1.23)
        for i in range(1,n):
            b.flat(rect(width*(i/n-.5),(k+.5)*TREAD,.005,TREAD-.015),z+.0006,'Paving.Joint')
    return b.data('教学 · 防滑槽踏步 %.3f'%width)

@lru_cache(None)
def slope():
    b=Mesh()
    # Y=0 接平台。两边为随坡变高的实体石坎，侧面封闭。
    for s in (-1,0,1):
        w,x=(KERB,s*(RAMP_WIDTH+KERB)/2) if s else (RAMP_WIDTH,0)
        base=rect(x,RAMP_RUN/2,w,RAMP_RUN)
        top=[(u,v,(COURT if v else FLOOR)+(.093 if s else 0)) for u,v in base]
        b.loft([pt(p,.012) for p in base],top,'Stone.Slate' if s else 'Paving.Edge')
    for i in range(1,25):
        y=RAMP_RUN*i/25
        z=FLOOR-(FLOOR-COURT)*i/25
        b.beam((-1.13,y,z+.0006),(1.13,y,z+.0006),.017,.002,'Stone.Granite')
    return b.data('教学 · 浅石缓坡与双侧挡坎')

def approaches(title,edge,s,v,j,end):
    """同一段放样同时生成实体、导航三角面和侧挡。两内院共四条坡。"""
    def gx(u):return edge+s*u
    nav.deck(title+'架空层','teachingFloor',rect(gx((8.8+end)/2),v,end-8.8,2*LANDING),FLOOR)
    for t in (-1,1):
        y=v+t*LANDING
        rot=pi if t<0 else 0
        name=title+('南侧' if t<0 else '北侧')
        spans=[(8.8,end)]
        if 0<=j+t<=2:
            x=gx(RAMP_U)
            half=RAMP_WIDTH/2
            spans=[(INNER_FOOT,RAMP_U-half-KERB),(RAMP_U+half+KERB,end)]
            place(slope(),name+'小坡',x,y,0,rot)
            foot=y+t*RAMP_RUN
            nav.surface(name+'小坡','ramp',[[(x-half,y,FLOOR),(x+half,y,FLOOR),
                                            (x+half,foot,COURT),(x-half,foot,COURT)]])
            for k in (-1,1):
                nav.block(name+'坡边石坎',x+k*(half+KERB/2),(foot+y)/2,KERB,RAMP_RUN,.012,FLOOR+.093)
            nav.opening(name+'坡口',(x-half,v+t*6.32),(x+half,v+t*6.32),FLOOR,BASE-.664-FLOOR)
        faces=[]
        for a,c in spans:
            x=gx((a+c)/2)
            place(steps(c-a),name+'踏步',x,y,0,rot)
            for k in range(2):
                p=rect(x,y+t*(k+.5)*TREAD,c-a,TREAD)
                faces.append([pt(q,FLOOR-(k+1)*RISE) for q in p])
        nav.surface(name+'踏步','stairs',faces)
    # 原外廊尽端在端墙与末柱间仍然敞开。长翼侧向踏步贴外梯塔北墙，
    # 入口中心错开北柱内缘，通到架空层东西向通道。
    lo,hi=(3.81,6.214) if not j else (4.721,LANDING)
    y=v+(lo+hi)/2
    name=title+'外廊侧踏步'
    place(steps(hi-lo),name,gx(end),y,0,-s*pi/2)
    faces=[]
    for k in range(2):
        p=rect(gx(end+(k+.5)*TREAD),y,TREAD,hi-lo)
        faces.append([pt(q,FLOOR-(k+1)*RISE) for q in p])
    nav.surface(name,'stairs',faces)
    x=gx(end-.123)
    clear_hi=D-1.012 if s<0 else hi
    nav.opening(title+'外廊侧口',(x,v+lo),(x,v+clear_hi),FLOOR,BASE-.664-FLOOR)
    through=v+(lo+clear_hi)/2
    ROUTES[title+'外廊侧入']=[(gx(end+1.68),through),(gx(end-1.61),through),(gx(end-1.61),v+3.97)]

@lru_cache(None)
def sign_frame():
    # 6527 北廊栏板右侧有一组四联酒红竖肋。号字外为圆环，线脚有真实进深。
    b=Mesh()
    for k in range(4):
        x=-5.479+(k-1.5)*.327
        top=BASE+3*H
        b.box(x,D+.243,top/2,.115,.416,top,'Red.Grille')
        b.box(x,D+.458,top/2,.061,.031,top,'Red.Rib')
    def p(j):
        a=2*pi*j/32
        return -4.209+.316*cos(a),D+.038,BASE+H+.491+.316*sin(a)
    for i in range(32):
        b.tube(p(i),p(i+1),.022,'Gold.Letters',6)
    return b.data('教学 · 北廊圈号及四联红肋')

def balcony_sign(label,title,x,v,j):
    place(sign_frame(),title+' · 圈号与外廊肋',x,v)
    nav.block(title+'北廊四联竖肋',x-5.479,v+D+.254,1.102,.443,-.1,BASE+3*H)
    y,z=v+D+.038,BASE+H+.491
    # +Y 立面从东向西排字，沿用端墙归一化字模。
    for i,char in enumerate(label):
        lettering(char,x-1.532-i*.884,y,z,.653,.689,.102,angle=pi)
    lettering(str(j+1),x-4.209,y,z,.271,.413,.096,font='simkai.ttf',angle=pi)

def end_stairs(title,x,v,s,long):
    """端塔内净空留给两跑，短翼沿用原山墙作外皮。局部 y 向北。"""
    b=Mesh()
    tag=title+'端头'
    wall,steel='Wall.SchoolLime','Steel.Brushed'
    h=x+s*2.6
    def point(dx,y):return h+dx,v+y
    def solid(name,dx,y,w,d,lo,hi,mat):
        b.box(dx,y,(lo+hi)/2,w,d,hi-lo,mat)
        nav.block(tag+name,h+dx,v+y,w,d,lo,hi)
    shift=-1.84
    head,turn=HEAD+shift,TURN+shift
    back=-5.02
    front=4.01 if long else 3.68
    solid('内侧墙',-s*2.46,(head+back)/2,.28,head-back,FLOOR,BASE,'Brick.Slate')
    solid('上层侧墙',-s*2.46,(2.98+back)/2,.28,2.98-back,BASE,ROOF,wall)
    solid('梯井外壁',s*2.42,(back+front)/2,.26,front-back,FLOOR,ROOF,wall)
    solid('外廊端壁',s*2.42,(front+6.5)/2,.26,6.5-front,BASE,ROOF,wall)
    if long:
        b.box(0,5.49,ROOF-.03,5.35,2.38,.25,'Tile.Grey')
        nav.block(tag+'塔芯',x+s*7,v-.55,3.6,10.28,0,ROOF)
        nav.block(tag+'北窗',h,v+4.32,5.2,.56,0,BASE)
    else:
        solid('北墙',0,front+.06,5.2,.12,FLOOR,BASE,'Brick.Slate')
        solid('山墙转角',0,-5.74,5.2,1.44,0,BASE-.7,'Wall.Sand')
        b.box(0,0,ROOF+.04,5.44,13.44,.26,'Tile.Grey')
        b.box(0,-6.48,1.81,5.2,.16,3.62,'Brick.Slate')
    nav.block(tag+'后壁',h,v+back-.06,5.2,.12,FLOOR,ROOF)
    stair_windows(b,back,-5.656 if long else -6.42,5.2,FLOOR)
    posters(h,v+back)
    screen(b,0,6.673,5.12,16)
    screen(b,0,-5.832 if long else -6.615,5.12,16)
    nav.block(tag+'北格栅',h,v+6.673,5.12,.263,BASE,ROOF)
    nav.block(tag+'南格栅',h,v+(-5.832 if long else -6.615),5.12,.263,BASE,ROOF)
    b.box(0,(front+back)/2,FLOOR/2,5.2,front-back,FLOOR,'Paving.School')
    for k in range(-3,4):
        b.flat(rect(k*TILE,(front+head)/2,.005,front-head),FLOOR+.002,'Paving.Joint')
    for k in range(1,4):
        b.flat(rect(0,head+k*TILE,5.2,.005),FLOOR+.002,'Paving.Joint')
    nav.deck(tag+'梯脚','teachingFloor',rect(h,v+(front+head)/2,5.2,front-head),FLOOR)
    nav.opening(tag+'架空层入口',(x,v+head),(x,v+front),FLOOR,BASE-FLOOR-.32)
    b.box(-s*2.48,(head+front)/2,BASE-.26,.26,front-head,.32,'Brick.Slate')
    nav.block(tag+'中扶手',h,v+(head+turn)/2,.25,head-turn,FLOOR,ROOF)
    path=[(x-s*1.15,v+2.61),point(-AXIS,2.61)]
    for floor,(z,top) in enumerate(zip(STAIR_LEVELS,STAIR_LEVELS[1:]),2):
        name=tag+'双跑梯%d层'%floor
        mid=(z+top)/2
        rise=(mid-z)/HALF_STEPS
        for a,c,level,suffix in ((back,turn,mid,'半层平台'),(head,6.5,top,'楼层平台')):
            y=(a+c)/2
            b.box(0,y,level-.11,5.2,c-a,.22,wall)
            b.flat(rect(0,y,5.2,c-a),level+.002,'Tile.Ivory')
            b.box(0,y,level-.263,1.22,.15,.08,'Light.Room')
            nav.upper_deck(name+suffix,'landing',rect(h,v+y,5.2,c-a),level)
        landing_trim(b,back,turn,mid,2.29)
        solid('北护栏',0,6.32,5.2,.32,top,top+1.1,'Wall.Sand')
        b.box(0,6.32,top+1.11,5.23,.39,.085,'Tile.Grey')
        nav.opening(name+'外廊口',(x,v+3.12),(x,v+5.92),top,H-.45)
        faces=[]
        for side in (-1,1):
            for i,(dx,y,t) in enumerate(flight(z,top,side)):
                y+=shift
                p=rect(dx,y,WIDTH,GOING)
                b.prism(p,t-rise-.13,t,'Stone.Pearl')
                b.flat(p,t+.002,'Tile.Stair')
                for d in (.042,.071):
                    b.flat(rect(dx,y-side*(GOING/2-d),WIDTH-.024,.012),t+.004,'Stone.Slate')
                faces.append([pt(q,t) for q in rect(h+dx,v+y,WIDTH,GOING)])
            rail_run(b,z,top,side,shift,2.29)
        b.box(0,turn,mid+1.+rise/2,.25,.068,.065,steel)
        b.box(0,head,top+1.+rise/2,.25,.068,.065,steel)
        nav.upper_surface(name,'stairs',faces)
        path.extend([point(-AXIS,SWITCH+shift),point(AXIS,SWITCH+shift),point(AXIS,2.61)])
        route=path+[point(AXIS,rooms.HALL),(x-s*1.02,v+rooms.HALL)]
        ROUTES[name+'上外廊']=route
        nav.upper_routes({name+'返回架空层':route[::-1]},top)
        path.append(point(-AXIS,2.61))
    solid('五层洞口护栏',-AXIS,head,2.3,.13,top,top+1.13,wall)
    b.box(0,0,ROOF-.122,5.2,13,.244,wall)
    b.link(tag+' · 折返梯与平台',h,v)

def build_wing(label,edge,s,v,j):
    n=4 if j==0 else 6
    def gx(u):return edge+s*u
    title=label+' · '+'南中北'[j]+'翼'
    end=START+n*PITCH
    approaches(title,edge,s,v,j,end)
    # 北廊与梯厅同标高。板面止于栏板，以首间为样板，二层连续开放两间。
    for f,z in enumerate(STAIR_LEVELS[1:]):
        tag=title+'%d层'%(f+2)
        nav.upper_deck(tag+'外廊','gallery',rect(gx((end+START)/2),v+4.5705,end-START,3.871),z)
        for i in range(n):
            u,pitch=centres(j,i)
            for a,c in ((-pitch/2,rooms.CX-rooms.D/2),(rooms.CX+rooms.D/2,pitch/2)):
                nav.block(tag+'门侧垛',gx(u)+(a+c)/2,v+rooms.FRONT_WALL+.12,c-a,.244,z,z+H-.236)
        spans=[(START,end)] if j==2 else [(START,LINK_U-LINK_W/2)]
        if j==1:spans.append((LINK_U+LINK_W/2,end))
        for a,c in spans:
            nav.block(tag+'外栏',gx((a+c)/2),v+D-.169,c-a,.362,z,z+1.16)


        nav.upper_routes({tag+'沿廊通至翼端':[(gx(11.25)+AXIS,v+EXIT_Y),
            (gx(START),v+EXIT_Y),(gx(START+1.18),v+rooms.HALL),
            (gx(end-1.02),v+rooms.HALL)]},z)
    if j==1:
        h=gx(11.25)
        nav.teleport(label+'大楼梯北口',(h-AXIS,v+8.32,FLOOR),(h-AXIS,v+1.12,FLOOR+2.14))
        nav.teleport(label+'大楼梯南口',(h+AXIS,v-8.32,FLOOR),(h+AXIS,v-4.55,FLOOR+1.53))
    for i in range(n):
        u,pitch=centres(j,i)
        x=gx(u)
        for f,z in enumerate(STAIR_LEVELS[1:]):
            room=title+'%d%02d教室'%(f+2,i+1)
            opened=i==0 or (i==1 and f==0)
            rooms.install(room,x,v,z,rooms.CEILING,opened)
            if opened and j==1:
                a,b=x+rooms.CX,v+rooms.CY
                nav.teleport(room+'后排',(a+rooms.REAR,b,z),(a-5.03,b,z+1.716))
                if i==0:
                    nav.teleport(title+'%d层外廊'%(f+2),(a+rooms.FRONT,v+rooms.HALL,z),
                                 (a+rooms.FRONT,b+1.51,z+1.421))
        cut_side=s if j==0 and i==3 else 0
        ratio=pitch/PITCH
        for dx in NORTH_COLS:
            if cut_side and dx*s>PITCH/2-LINK_W-.21:continue
            nav.block(title+'外廊柱',x+dx*ratio,v+D-.16,.412*ratio,.36,BASE,ROOF)
        place(classroom((i+j)%3,cut_side),'教学开间 · '+label,x,v,scale=(ratio,1,1))
        if i==0:balcony_sign(label,title,x,v,j)
        if j>0 and i==2:
            school_name(label,j,x-3.946*ratio,v-D-.104,7.756,size=.434,dz=.63)
        nav.block(title+'四联竖肋',x-5.093*ratio,v-D-.127,1.429*ratio,.501,BASE,ROOF)
        x=gx(START+(i+.5)*PITCH)
        place(undercroft(),title+' · 架空开间',x,v)
        for dx in (-4.167,4.32):
            for k in (-1,1):
                lettering('土族' if i==0 and dx<0 else '56个民族',x+dx+k*.33,v+1.223,2.603,.214,.061,.008,'Metal.White',angle=k*pi/2)
        if not i:
            guide=Mesh()
            guide.tube((0,-.28,2.27),(0,-.317,2.27),.215,'Red.Wine',28)
            guide.link(title+' · 首层层牌',x+4.32,v+1.223)
            lettering('1F↑',x+4.32,v+.896,2.27,.318,.129,.009,'Metal.White',font='simkai.ttf')

        nav.info.setdefault('schoolLights',[]).extend(nav.xyz((x+u,v+y,z)) for u,y,z in TUBES)
        for dx,dy,w,d,side in PIERS:
            nav.block(title+('南内北'[side+1]+'柱'),x+dx,v+dy,w,d,-.1,BASE)
        nav.block(title+'四联竖肋',x-5.093,v-D-.127,1.429,.501,-.1,BASE)
    place(roof(n),title+' · 设备槽与坡瓦',gx((end+8.8)*.5),v)
    if j:place(crosshall(j==2),title+' · 连廊过厅',gx(LINK_U),v)
    open_stairs(title,gx(11.25),v,s,j)
    place(notice_wall(),title+' · 公告栏',gx(11.25+2.435),v,0,s*pi/2)
    nav.block(title+'公告墙',gx(13.70),v,.032,9.76,FLOOR,BASE-.32)
    nav.block(title+'消防箱',gx(13.766),v-1.05*s,.104,.804,FLOOR+.208,FLOOR+1.916)
    nav.block(title+'公告栏',gx(13.766),v+1.85*s,.104,4.61,FLOOR+.989,FLOOR+2.445)
    # 每院两座对望塔，北、中两长翼另有外端梯塔。
    for i in range(1 if not j else 2):
        u=4.4 if not i else end+4.4
        direction=s if i else -s
        x=gx(u); y=v-.546
        limit=LOTS['教学东'][2]-x-.015 if i and label=='立德楼' else None
        flat=direction==1 and label in ('立德楼','启德楼') and j>0
        place(tower(direction,j==0,j==1,i==0,limit,flat),title+(' · 平顶梯塔' if flat else ' · 重檐梯塔'),x,y)
        if not i:
            nav.block(title+'梯塔',x,y,8.942,10.286,-.1,BASE)
            rooms.washrooms(title,x,v,s,STAIR_LEVELS[1:],H)
            if label=='立德楼':
                lines=(('党的教育方针','  教育必须为社会主','义现代化建设服务，为','人民服务，必须与生','产劳动和社会实践相','结合，培养德智体美','劳全面发展的社会主','义建设者和接班人。')
                       if j==0 else ('社会主义核心价值观','富强民主文明和谐','自由平等公正法治','爱国敬业诚信友善'))
                for col,line in enumerate(lines):
                    vertical(line,x-4.502,y-(-.309 if j==0 else 2.92)+.376*col,3.357,-pi/2,.205 if col else .261,.265,'Red.Ceremony')
        if not i or j==2 or label=='立德楼':
            school_name(label,j,x+direction*4.505,y+(-1.72 if flat else (1.547*direction if j==1 else 0)),13.003,direction*pi/2,.969,1.64)
    end_stairs(title,gx(end),v,s,j>0)
    if j==0:
        x=gx(end+5.726)
        if label=='立德楼':
            cap=Mesh()
            flat_cap(cap,gx(end+3.116),v-.02,ROOF+.178,6.31,12.99)
            cap.link(title+' · 东端平顶双挑檐')
        place(endwall(s),title+' · 宽埠端墙',x,v-1.371,0,s*pi/2)
        school_name(label,j,x+s*.549,v-3.416,11.768,s*pi/2,.976,1.497)
        nav.block(title+'外端墙',x,v-1.371,1.174,10.27,-.1,ROOF)
        nav.block(title+'外廊端柱',x,v+6.448,.496,.432,-.1,BASE)
    # 柱列间保留真实南北穿行通道。宽度与最窄的中柱间距一同校核。
    for k in range(n):
        u=START+(k+.5)*PITCH+2.50
        x=gx(u)
        for t in (-1,1):
            nav.opening(title+('南口' if t<0 else '北口')+str(k+1),(x-1.32,v+t*6.32),(x+1.32,v+t*6.32),FLOOR,BASE-.664-FLOOR)
        if k!=1:    # 第二跨沿用原连续三翼路线，其余逐跨实走两侧踏步与柱间。
            ROUTES[title+'第%d跨南北踏步'%(k+1)]=[(x,v-8.17),(x,v+8.17)]
    ROUTES[title+'东西穿廊']=[(gx(14.928),v-2.49),(gx(end-1.184),v-2.49)]
    nav.info.setdefault('teaching',[]).append(dict(name=title,floors=5,sections=n,number=WING_NUMBERS[j],
        classrooms=n*4,samples=5,stairEntrances=nav.path3([(gx(11.25)-t*AXIS,v+t*8.32,FLOOR if 0<=j+t<=2 else COURT) for t in (-1,1)]),levels=[
        nav.metric(z) for z in (FLOOR,BASE,BASE+H,BASE+2*H,BASE+3*H,ROOF)],outline=nav.path2(
        rect(gx((end+(6.3 if not j else 8.8))/2),v,end+(6.3 if not j else 8.8),2*D))))

@lru_cache(None)
def planter(length,side):
    """6527 深灰小砌块、薄石盖沿及低于盖沿的草坪。斜角与 U19 一致。"""
    b=Mesh()
    d=2.13
    points=[(0,side*d),(.56,-side*.723),(3.176,-side*d),
            (length-2.567,-side*d),(length-.084,-side*.627),(length,side*d)]
    outer=ccw(points)
    center=(length/2,0)
    # 池墙按等宽放线。绿地只稍高于院落，保留架空层至草面的 335 mm 落差。
    inner=offset(outer,.192,True)
    b.prism(inner,.013,LAWN,'Grass.Sun')
    for i,p in enumerate(outer):
        k=(i+1)%len(outer)
        band=[p,outer[k],inner[k],inner[i]]
        b.prism(band,.013,CAP-.044,'Brick.SchoolSplit')
        masonry(b,p,outer[k],COURT,CAP-.044,.114,.401)
        b.prism(band,CAP-.044,CAP,'Stone.Granite')
    rng=Random(6329)
    for j in range(24):
        u=1.73+j*(length-3.46)/23
        cluster(b,rng,(u,-side*.231,LAWN+.283),.48,.332,'Leaf.Moss','Leaf.Spring',False)
    for j in range(3):
        x=2.994+(length-6.23)*j/2
        y=.52*side
        for k in range(3):
            a=2*pi*k/3+j
            b.tube((x+.89*cos(a),y+.89*sin(a),LAWN-.014),
                   (x+.107*cos(a),y+.107*sin(a),LAWN+1.82),.035,'Wood.Shadow',6)
        b.cyl(x,y,LAWN+1.747,.134,.071,'Metal.Iron',8)
    for p,q in zip(points,points[1:]):
        b.beam(pt(mix(p,center,-.073),.029),pt(mix(q,center,-.073),.029),.082,.012,'Paving.Edge')
    return b.data('教学 · 深灰砖斜角花池 %.3f %d'%(length,side)),outer

def garden(label,edge,s,v,index):
    # 绿岛向院心退让，靠翼楼一侧为连续的步道。纵向巷道保留两线踏步与坡道。
    rng=Random(100+index)
    for t in (-1,1):
        y=v+t*6.04
        for a,c in ((19.66,27.3),(38.44,52.28 if t==1 else 55.915)):
            left,right=sorted([edge+s*a,edge+s*c])
            data,outline=planter(c-a,t)
            place(data,label+' · 斜缘植池',left,y)
            nav.poly(label+'斜角花池',[(left+dx,y+dy) for dx,dy in outline],.013,CAP)
            for j in range(3):
                u=left+2.994+(right-left-6.23)*j/2
                tree(u,y+.52*t,LAWN,rng.uniform(.825,1.036),j+index+t,False)
            for j in range(6):
                u=left+2.069+j*(right-left-4.621)/5
                tint=('Leaf.Moss','Leaf.Olive','Leaf.Wine','Leaf.Wine','Leaf.Olive','Leaf.Moss')[j]
                place(bush(tint),'院内修剪小乔',u,y-t*(.946-.288*cos(j)),LAWN-.014,rng.random()*5,(1.30,1.12,1.67))
            lamp(edge+s*(a+.364),y-t*2.742,.024,.26*t,.823)

@lru_cache(None)
def crosshall(closed):
    # 结构板与相邻房间分离，南窗墙、窗台、设备、廊柱均止于洞外。
    b=Mesh()
    for z in STAIR_LEVELS[1:]:
        b.box(0,0,z+H-.118,LINK_W,2*D,.236,'Wall.Ivory')
        b.flat(rect(0,0,LINK_W,2*D),z+.004,'Tile.Ivory')
        for side in (-1,1):
            b.box(side*(LINK_W/2-.095),-1.83,z+1.84,.19,9.34,3.68,'Wall.SchoolLime')
            b.box(side*(LINK_W/2-.185),-1.83,z+.082,.044,9.34,.164,'Stone.Slate')
            b.box(side*(LINK_W/2-.101),-6.42,z+H/2,.214,.36,H,'Wall.Sand')
        b.box(0,-6.34,z+H-.355,LINK_W,.4,.26,'Wall.Sand')
        tray(b,5.481,z+3.221,z+H-.236,LINK_W)
        b.box(0,-1.96,z+H-.294,1.23,.132,.07,'Light.Room')
        if closed:
            b.box(0,D-.155,z+.522,LINK_W,.31,1.044,'Wall.Sand')
            b.box(0,D-.155,z+1.082,LINK_W,.368,.088,'Tile.Grey')
    # 桥口两边布栅，中央通道与横向外廊均留空。
    for side in (-1,1):
        for k in range(6):
            b.box(side*1.934,-6.828-k*.297,(BASE+ROOF)/2,.247,.092,ROOF-BASE,'Metal.School')
    if closed:screen(b,0,D+.194,LINK_W,12)
    return b.data('教学 · 南桥过厅'+('北端' if closed else '双向'))

def bridge_room(tag,x,y,s):
    """北段两排桥柱嵌入前后墙，向院心挑出露台，桥中轴下留通道。"""
    b=Mesh()
    name=tag+'桥下空教室'
    terrace=tag+'二层大露台'
    white='Wall.SchoolLime'
    a,c=2.062,8.47
    cy=(a+c)/2
    left,right=sorted((-s*8.08,s*2.09))
    cx=(left+right)/2
    w=right-left
    z=COURT+.036
    ceiling=BASE-.24
    def wall(u,v,width,depth):
        b.box(u,v,(ceiling+z)/2,width,depth,ceiling-z,white)
        b.box(u,v,z+.078,width+.024,depth+.024,.156,'Stone.Slate')
        nav.block(name+'墙',x+u,y+v,width,depth,COURT,BASE)
    wall(cx,c,w,.22)
    wall(s*1.98,cy,.22,c-a)
    door=-s*3.54
    for lo,hi in ((-8.08,-7.79),(-4.64,-4.35),(-2.73,-2.45),(1.363,2.09)):
        wall(s*(lo+hi)/2,a,hi-lo,.22)
    for u,width in ((-6.215,3.15),(-.5435,3.813)):
        dx=s*u
        b.box(dx,a,z+.429,width,.22,.858,'Brick.Slate')
        pane(b,dx,a-.01,z+.858,width,2.41,4,'Glass.Study')
        b.box(dx,a,(ceiling+z+3.268)/2,width,.22,ceiling-z-3.268,'Wall.Sand')
        nav.block(name+'采光窗',x+dx,y+a,width,.22,z,BASE)
    # 向院内的连续黑框大窗，五列，灰砖裙与深灰挑檐。
    side=Mesh()
    for i in range(5):
        u=(i-2)*(c-a)/5
        side.box(u,0,z+.425,1.283,.22,.85,'Brick.Slate')
        pane(side,u,-.019,z+.85,1.145,2.418,2,'Glass.Study')
        side.box(u,0,(ceiling+z+3.268)/2,1.283,.22,ceiling-z-3.268,'Wall.Sand')
    for i in range(6):side.box((i-2.5)*(c-a)/5,0,2.11,.137,.231,4.1,'Brick.Slate')
    side.link(name+' · 五列采光窗',x-s*7.97,y+cy,0,-s*pi/2)
    nav.block(name+'侧窗',x-s*7.97,y+cy,.231,c-a,z,BASE)
    b.box(cx,cy,BASE-.235,w+.86,c-a+.86,.176,'Stone.Slate')
    b.box(door,a,(ceiling+z+2.58)/2,1.62,.22,ceiling-z-2.58,white)
    for t in (-1,1):
        b.box(door+t*.765,a,z+1.29,.09,.27,2.58,'Red.Wine')
    b.box(door,a,z+2.54,1.62,.28,.08,'Red.Wine')
    b.box(door-s*.749,a+.819,z+1.228,.075,1.477,2.443,'Door.Chestnut')
    b.box(door-s*.706,a+1.14,z+1.683,.022,.211,.78,'Glass.School')
    nav.block(name+'平开门',x+door-s*.749,y+a+.819,.075,1.477,z,z+2.45)
    b.box(cx,cy,z-.02,w,c-a,.04,'Paving.Joint')
    for i in range(12):
        for j in range(11):
            b.flat(rect(left+(i+.5)*w/12,a+(j+.5)*(c-a)/11,w/12-.005,(c-a)/11-.005),z+.002,'Paving.School')
    for u in (-s*3.55,0):
        for v in (3.68,6.86):
            b.box(u,v,BASE-.55,1.34,.18,.086,'Light.Room')
            for t in (-1,1):b.box(u+t*.54,v,BASE-.38,.024,.024,.31,'Metal.Frame')
    nav.deck(name,'classroom',rect(x+cx,y+cy,w,c-a+.32),z)
    nav.opening(name+'红门',(x+door-.72,y+a),(x+door+.72,y+a),z,2.5)
    ROUTES[name+'入室']=[(x,y),(x+door,y),(x+door,y+cy),(x,y+cy)]
    # 原桥板保留，外扩部分与缺口共边。
    u=-s*5.285
    b.box(u,cy,BASE-.12,6.39,c-a,.24,white)
    b.flat(rect(u,cy,6.39,c-a),BASE+.002,'Tile.Ivory')
    nav.upper_deck(terrace,'gallery',rect(x+u,y+cy,6.39,c-a),BASE)
    for dx,dy,wd,dp in ((-s*8.405,cy,.15,c-a),(u,a,6.39,.15),(u,c,6.39,.15)):
        b.box(dx,dy,BASE+.46,wd,dp,.92,'Wall.Sand')
        b.box(dx,dy,BASE+.94,wd+.052,dp+.052,.08,'Tile.Grey')
        b.box(dx,dy,BASE+1.143,wd,dp,.066,'Steel.Brushed')
        for i in range(6):
            t=i/5-.5
            b.box(dx+t*(wd-.15),dy+t*(dp-.15),BASE+1.04,.044,.044,.18,'Steel.Brushed')
        nav.block(terrace+'护栏',x+dx,y+dy,wd,dp,BASE,BASE+1.18)
    nav.opening(terrace+'开口',(x-s*1.921,y+a+.25),(x-s*1.921,y+c-.26),BASE,H-.51)
    nav.upper_routes({terrace+'从连廊进入':[(x,y),(x,y+cy),(x-s*5.18,y+cy)]},BASE)
    b.link(name+'与露台',x,y)

def connect_wings(tag,edge,s,x,y):
    south,north=y-SPACE/2,y+SPACE/2
    hall=rooms.HALL
    arrival=edge+s*11.25+AXIS
    for f,z in enumerate(STAIR_LEVELS[1:],2):
        name=tag+str(f)+'层跨楼连廊'
        nav.upper_deck(name,'gallery',rect(x,y,4.18,SPACE-2*D),z)
        nav.upper_deck(name+'北过厅','gallery',rect(x,north,LINK_W,2*D),z)
        for side in (-1,1):
            spans=[(D-SPACE/2,SPACE/2-D)]
            if f==2 and side==-s:spans=[(D-SPACE/2,2.22),(8.242,SPACE/2-D)]
            for a,c in spans:
                nav.block(name+'侧护栏',x+side*1.921,y+(a+c)/2,.404,c-a,z,z+H)
            nav.block(name+'过厅侧墙',x+side*(LINK_W/2-.095),north-1.83,.23,9.34,z,z+H)
        for end,v in (('南口',south+D),('北口',north-D)):
            nav.opening(name+end,(x-1.66,v),(x+1.66,v),z,H-.49)
        path=[(arrival,south+EXIT_Y),(edge+s*START,south+hall),
              (x,south+hall),(x,north+hall),(edge+s*START,north+hall),(arrival,north+EXIT_Y)]
        nav.upper_routes({name:path},z)
        nav.teleport(name,(x,south+hall,z),(x,north-D,z+1.52))

def portal(tag,edge,s,v):
    # 高台贯通两侧原梯厅入口。院内坡铺满两翼间净距，第一跨取消被覆盖的两级踏步。
    b=Mesh()
    span=SPACE/2-LANDING
    def gx(u):return edge+s*u
    x=gx((PORTAL_TOP+PORTAL_END)/2)
    w=PORTAL_END-PORTAL_TOP
    b.box(x,v,(FLOOR+.012)/2,w,2*span,FLOOR-.012,'Stone.Portal')
    nav.deck(tag+'门亭平台','teachingFloor',rect(x,v,w,2*span),FLOOR)
    for j in range(1,14):
        b.flat(rect(gx(PORTAL_TOP+j*w/14),v,.005,2*span),FLOOR+.001,'Stone.Pearl')
    for j in range(-18,19):
        b.flat(rect(x,v+j*.6,w,.005),FLOOR+.0012,'Stone.Pearl')
    for key,a,c,half in (('广场缓坡',PORTAL_FOOT,PORTAL_TOP,PORTAL_HALF),
                         ('内院缓坡',INNER_FOOT,PORTAL_END,span)):
        left,right=sorted((gx(a),gx(c)))
        def height(u):return COURT+(FLOOR-COURT)*(u-gx(a))/(gx(c)-gx(a))
        p=rect((left+right)/2,v,right-left,2*half)
        top=[(u,y,height(u)) for u,y in p]
        b.loft([pt(q,.009) for q in p],top,'Stone.Portal')
        nav.surface(tag+key,'ramp',[top])
        for j in range(1,11):
            u=left+(right-left)*j/11
            b.box(u,v,height(u)+.0004,.005,2*half,.001,'Stone.Granite')
        for j in range(1,round(2*half/.6)):
            y=v-half+j*.6
            b.beam((left,y,height(left)),(right,y,height(right)),.005,.002,'Stone.Granite')
    # 坡侧随坡升起的青灰收边，入口不设横向槛。
    for t in (-1,1):
        y=v+t*(PORTAL_HALF+.076)
        left,right=sorted((gx(PORTAL_FOOT),gx(PORTAL_TOP)))
        p=rect((left+right)/2,y,right-left,.152)
        b.loft([pt(q,.009) for q in p],
               [(u,yy,COURT+.047+(FLOOR-COURT)*(u-gx(PORTAL_FOOT))/(s*(PORTAL_TOP-PORTAL_FOOT)))
                for u,yy in p],'Stone.Granite')
        nav.block(tag+'坡缘',(left+right)/2,y,right-left,.152,COURT,FLOOR+.047)
        # 接下方塔墙，封住横栏末端与架空层之间的侧缝。
        y=v+t*(span+1.1)
        b.box(gx(7.166),y,(FLOOR+.012)/2,3.268,2.2,FLOOR-.012,'Stone.Portal')
        nav.deck(tag+'侧台','teachingFloor',rect(gx(7.166),y,3.268,2.2),FLOOR)
        nav.block(tag+'侧台收边',gx(PORTAL_TOP),y,.16,2.2,COURT,FLOOR+.13)
        b.box(gx(PORTAL_TOP),y,FLOOR+.065,.16,2.2,.13,'Stone.Slate')
        inside=gx(11.25+t*AXIS*s)
        ROUTES[tag+'门亭缓坡至'+('北' if t>0 else '南')+'翼架空层']=[
            (gx(-.61),v),(gx(9.46),v),(gx(9.46),v+t*8.61),
            (inside,v+t*8.61),(inside,v+t*(SPACE/2-4.41))]
    b.link(tag+' · 浅灰石缓坡及齐平门厅')
    nav.teleport(tag+'门亭缓坡',(gx(PORTAL_FOOT),v,COURT),(gx(9.46),v,FLOOR+1.35))

def courtyard(label,x,s,v,i):
    tag=label+('南院' if i==0 else '北院')
    portal(tag,x,s,v)
    u=x+s*PORTAL_TOP
    single=label=='启德楼'
    place(kiosk(single),tag+(' · 单檐门亭' if single else ' · 双檐门亭'),u,v)
    if not single:court_inscriptions(label,u,v,s,label=='明德楼' and i==0)
    for t in (-1,1):
        for k in (-1,1):
            nav.block(tag+'门柱',u+2.74*k,v+t*3.419,.804,.781,-.1,4.333)
        nav.block(tag+'横栏',u,v+t*7.611,.19,7.66,-.1,FLOOR+1.173)
    nav.opening(tag+'入口',(u,v-3.003),(u,v+3.003),FLOOR,3.44)
    bx=x+s*LINK_U
    connect_wings(tag,x,s,bx,v)
    bridge_room(tag,bx,v,s)
    place(skywalk(s,label=='启德楼'),tag+' · 四层跨楼连廊',bx,v)
    for t in (-1,1):
        for oy in (-8.47,-2.062,2.062,8.47):
            nav.block(tag+'连桥柱',bx+t*1.834,v+oy,.524,.619,-.1,BASE)
    nav.opening(tag+'桥下',(bx,v-1.726),(bx,v+1.726),.021,3.793)
    garden(tag,x,s,v,i)
    nav.teleport(tag,(x+s*19.46,v,.021),(x+s*43.29,v+9.81,8.731))
    ROUTES[tag+'穿院门过连桥']=[(x-s*4.681,v),(x+s*99.27,v)]
    if not i:
        # U23 端墙外另有小树池与遮阴带。
        for r in (69.73,79.03,88.33):
            tree(x+s*r,v-1.78,.022,.946,int(r))
        for r in (72.53,79.03,88.33):
            tree(x+s*r,v-19.39,.022,1.046,int(r)+1)

def geography():
    # G3 北侧草带，止于西区北支以南。曲径两侧白座模型。
    b=Mesh()
    b.flat(rect(-210,95.5,86,10.2),.038,'Grass.Sun')
    path=[]
    for j in range(321):
        x=-252+j*.26
        y=95.49+1.75*sin(j*.041)
        path.append((x,y))
        if j:
            p,q=path[-2:]
            b.flat([(p[0],p[1]-.949),(q[0]-.005,q[1]-.949),
                    (q[0]-.005,q[1]+.949),(p[0],p[1]+.949)],.056,'Paving.Fired')
            for side in (-1,1):
                b.beam(pt((p[0],p[1]+side),.05),pt((q[0],q[1]+side),.05),.108,.058,'Stone.Granite')
    ROUTES['启德楼G3地理园曲径']=path
    nav.deck('启德楼地理园','courtPaving',rect(-210,95.5,86,10.2),.041)
    for j in range(11):
        x,y=path[22+j*26]
        y+=3.16 if y<95.5 else -3.16
        b.box(x,y,.253,2.384,1.83,.445,'Wall.SchoolLime')
        b.box(x,y,.484,2.24,1.69,.057,'Metal.Teal' if j%3==0 else 'Grass.Lawn')
        for k in range(3):
            u=x+(k-1)*.57
            h=.34+.16*cos(j+k)
            b.ball(u,y+.213*sin(k+j),.51,.556,('Leaf.Fresh','Stone.Silt','Grass.Hill')[j%3],
                   10,6,(.942,.887,h))
            if j%3:
                b.tube((u,y,.533),(u+.124,y+.024,.55+h),.41,'Stone.Silt' if j%3==1 else 'Leaf.Moss',7,.089)
        nav.block('启德楼地貌白座',x,y,2.384,1.83,0,1.09)
    x,y=-180.46,91.65
    bronze='Lake.Bronze'
    b.box(x,y,.134,2.5,2.22,.258,'Stone.Marble')
    b.box(x,y,.324,2.11,1.86,.134,bronze)
    for i in range(3):
        a=2*pi*i/3
        u,v=x+.876*cos(a),y+.876*sin(a)
        b.cyl(u,v,.523,.113,.253,bronze)
        for j in range(10):
            def leg(t):
                r=.92+.189*sin(t*pi*2)
                return (x+r*cos(a),y+r*sin(a),.578+1.224*t)
            b.tube(leg(j/10),leg((j+1)/10),.072,bronze,8)
        b.ball(*leg(1),.129,bronze)
    for r,tilt,az in ((1.122,0,0),(.977,pi/2,0),(.904,pi/2,pi/2),(.802,.482,.73),(.757,1.937,.74)):
        def arm(t):
            u,v=r*cos(t),r*sin(t)*cos(tilt)
            return x+u*cos(az)-v*sin(az),y+v*cos(az)+u*sin(az),1.773+r*sin(t)*sin(tilt)
        for j in range(52):b.tube(arm(j*pi/26),arm((j+1)*pi/26),.041,bronze,7)
    b.tube((x-.621,y,1.009),(x+.621,y,2.537),.038,bronze)
    b.ball(x,y,1.773,.226,'Gold.Bronze',16)
    nav.block('启德楼浑天仪',x,y,2.5,2.22,0,2.81)
    b.link('启德楼 · G3浑天仪与地貌园')

def covered_walk():
    b=Mesh()
    x=-245.4
    y=10.65+SPACE/2
    d=SPACE-2*D
    b.box(x,y,4.15,4.483,d,.329,'Wall.SchoolLime')
    b.box(x,y,4.342,4.639,d,.113,'Tile.Grey')
    b.flat(rect(x,y,4.42,d),.049,'Tile.Ivory')
    for k in range(6):
        v=y+d*(k/5-.5)
        for side in (-1,1):
            u=x+side*1.797
            b.box(u,v,2.01,.466,.492,4.02,'Brick.Slate')
            poly=rect(u,v,.466,.492)
            for a,c in zip(poly,poly[1:]+poly[:1]):masonry(b,a,c,.078,3.718,.105,.291)
            nav.block('启德楼风雨廊柱',u,v,.466,.492,0,4.02)
        b.box(x,v,3.84,4.139,.44,.325,'Wall.Ivory')
        if k<5:
            b.cyl(x,v+d/10,3.973,.174,.062,'Steel.Brushed')
            b.cyl(x,v+d/10,3.935,.155,.026,'Light.Room')
    for u in (-1,1):
        b.box(x+u*1.822,y,3.831,.494,d,.321,'Wall.Ivory')
        b.flat(rect(x+u*5.828,y,7.214,d-2.4),.042,'Grass.Lawn')
    b.link('启德楼 · 灰砖柱单层风雨廊')
    nav.deck('启德楼风雨廊','courtPaving',rect(x,y,4.42,d),.049)
    ROUTES['启德楼单层风雨廊']=[(x,y-d/2+.28),(x,y+d/2-.28)]

@lru_cache(None)
def grass_bay():
    b=Mesh()
    b.flat(rect(0,0,2.494,4.88),.047,'Grass.Lawn')
    for j in range(11):b.flat(rect((j-5)*.245,0,.054,4.88),.05,'Paving.Edge')
    for j in range(20):b.flat(rect(0,(j-9.5)*.25,2.492,.061),.051,'Paving.Edge')
    b.flat(rect(-1.2,0,.083,4.88),.053,'Metal.White')
    return b.data('立德 · 植草砖车位')

def school_edges():
    for j in range(22):place(grass_bay(),'立德楼 · 南车位',61.1+j*2.5,33.28)
    for j in range(8):place(grass_bay(),'立德楼 · 东车位',127.3,38.7+j*2.5,0,pi/2)
    b=Mesh()
    rng=Random(90)
    for i in range(52):
        x,y=122.9+rng.uniform(-.633,.633),41.47+rng.uniform(-2.27,2.27)
        h=rng.uniform(3.7,6.45)
        b.tube((x,y,.027),(x,y,h),.036,'Leaf.Olive',6,.017)
        for j in range(12):
            a=i+j*2.4
            p=(x,y,h*.527+j*h*.041)
            q=(x+.616*cos(a),y+.616*sin(a),p[2]+.213)
            b.tube(p,q,.012,'Leaf.Olive',5)
            for k in (-1,1):
                b.patch([q,(q[0]-.12*sin(a)*k,q[1]+.12*cos(a)*k,q[2]+.13),
                        (q[0]+.42*cos(a+k*.42),q[1]+.42*sin(a+k*.42),q[2]-.282)],'Leaf.Fresh')
    nav.block('立德楼南苑侧竹丛',122.9,41.47,1.46,4.55,0,5)
    b.link('立德楼 · 竹丛')

def street_beds():
    # 复用沿街乔木位置，不叠加树冠。
    b=Mesh()
    for x,y0,step,n in ((-158.838,13.008,7.7938,10),(-141.219,35.28,7.572,8)):
        for i in range(n):
            y=y0+step*i
            if x<-150 and i==2:continue
            b.flat(rect(x,y,2.03,2.03),.084,'Grass.Shade')
            for t in (-1,1):
                b.box(x+t*1.066,y,.11,.154,2.282,.213,'Stone.Slate')
                b.box(x,y+t*1.066,.11,1.988,.154,.213,'Stone.Slate')
            nav.block('启德楼明德楼间树池',x,y,2.28,2.28,0,.217)
    b.link('启德明德间 · 方石树池列阵')

def build():
    school_materials()
    for site,name,x,s,y in SITES:
        group('12 教学 · '+site+name)
        pavement(name,x,s,y)
        if name=='启德楼':
            geography()
            covered_walk()
            street_beds()
        if name=='立德楼':school_edges()
        for j in range(3): build_wing(name,x,s,y+j*SPACE,j)
        for j in range(2):courtyard(name,x,s,y+(j+.5)*SPACE,j)
        u=x+s*PASS_U
        ROUTES[name+'连续穿三排架空层']=[(u,y-9.34),(u,y+2*SPACE+9.52)]
        if name=='明德楼':
            # 北翼出廊后沿栏杆南方的人行带向西，再经地库口外侧接礼仪横街。
            ROUTES[name+'连续穿三排架空层']=[(u,y-9.34),(u,125.026),(-94.2,125.026),
                                       (-98.56,129.533),(-101.87,138.39)]
        next(zone for zone in nav.info['zones'] if zone['name']==site)['title']=name
        r=x+s*RAMP_U
        ROUTES[name+'两院四坡穿三翼']=[(r,y-8.52),(r,y+2*SPACE+8.52)]
    # 六个原院落落点在前，后加可实走踏步和坡道的院内低位起点。
    for site,name,x,s,y in SITES:
        v=y+SPACE
        for suffix,axis,d in (('踏步',PASS_U,8.83),('小坡',RAMP_U,12.72)):
            u=x+s*axis
            nav.teleport(name+'中翼'+suffix,(u,v-d,COURT),(u,v-4.95,1.26))
    eye,target,_=VIEWS['明德楼架空层']
    nav.teleport('明德楼架空层',pt(eye,FLOOR),target)
    nav.routes(ROUTES)
