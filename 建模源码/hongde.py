"""弘德楼。B/#151–157、159–160 南面，C/#030、精选 #29 北面。
首层以四级花岗岩阶定标，剧场按 §3.1 保留原布局、排距和层间高差。
"""
from functools import lru_cache
from math import sin, cos, pi, atan
from kit import Mesh, place, group, rect, pt, lettering, material
from details import recess, hip, layered_cap
from ornament import wash, circle_xz
import navdata as nav

LIGHT, WHITE = 'Wall.Light', 'Wall.Ivory'
CENTER, FRONT = 93., 166.7
PAVING = .043
LEVEL = PAVING + 4*.15
TOP = LEVEL-.008
BRICK, BLACK = 'Wall.Hongde', 'Metal.Black'
DOORS = (90.15,92.05,93.95,95.85)
FRAME, STONE, GLASS = 'Metal.Frame', 'Brick.Slate', 'Glass.Hall'
REAR = LEVEL + 14*.15
BALCONY = LEVEL + 48*.16
WASH = [(x,161.19,LEVEL+.98) for x in (85.6,100.4)]
SIGN_LIGHTS = [((x,159.67,10.91),(x,161.29,9.02)) for x in (90.15,93.,95.85)]
VIEWS = {
    '弘德楼门廊': ((114.4,130.8,11.9),(93,168.3,12.1),20.5),
    '弘德楼正门四级': ((93,146,1.62),(93,163,5.47),24),
    '弘德楼北立面': ((111,259,13.8),(93,212.6,12.5),31),
    '弘德楼北坡道': ((113,221,2.55),(104.4,213,1.7),23),
    '弘德楼屋面': ((142.8,123.5,67.1),(93,189,11.8),33.5),
    '弘德楼金字': ((87.3,149.71,3.14),(93.12,162.01,8.79),21.5),
    '弘德楼长阶': ((97.8,144.25,1.74),(92.66,163.62,7.28),21.1),
    '弘德楼前厅': ((91.18,169.31,2.315),(93.93,184.4,6.36),19.6),
    '弘德楼二层楼座': ((93,206.3,2.955),(93,188.3,7.91),16.2),
    '弘德楼报告厅': ((99.45,205.14,2.665),(91.6,189.22,7.36),15.4),
    '弘德楼楼座望台': ((93,192.89,9.395),(93,207.85,6.16),17.5),
}
ROUTES = {
    '弘德楼上阶入门厅': [(93,141.5),(92.05,164),(92.05,168),(93,172.5)],
    '弘德楼长阶斜穿': [(82.23,150.12),(87.46,157.56),(90.15,161.87),(90.15,168),(91.3,172.9)],
    '弘德楼北坡道入东廊': [(96.3,217),(96.3,214),(106.6,214),(106.6,210.82),(111,210.82),(111,189)],
    '弘德楼北短梯接坡道': [(113,214),(96.3,214)],
    '弘德楼南廊': [(59.8,155.4),(118,155.4),(131.4,155.4)],
    '弘德楼纵穿东廊': [(93,141.5),(93.95,164),(93.95,168),(93,177),(111,177),(111,210.82),(93,210.82),(93,224.91)],
    '弘德楼东西门穿前厅': [(59.73,188),(74.9,188),(74.9,177),(111,177),(111,189),(128.64,189)],
    '弘德楼东南门到前厅': [(129.5,177),(93,177),(93,171)],
    '弘德楼报告厅中道': [(92.05,FRONT),(92.05,168),(93,170),(93,204.35)],
    '弘德楼报告厅西走道': [(74.9,188),(74.9,204.35),(93,204.35)],
    '弘德楼报告厅东走道': [(111,189),(111,204.35),(93,204.35)],
}

for i,x in enumerate(DOORS,1):
    ROUTES[f'弘德楼正门第{i}对入前厅']=[(x,157),(x,169.5),(93,172.5)]

for side,tag in ((-1,'西'),(1,'东')):
    x=93+side*11.9
    ROUTES['弘德楼'+tag+'梯上楼座']=[(93,171),(93,169.12),(93+side*8.51,169.12),
        (93+side*8.51,168.27),(x,168.27),(x,187.02),(93,187.02),(93,193.31)]


@lru_cache(None)
def bay(style):
    """五米模数，共用实墙高侧窗、通高明窗和双梃开间。"""
    b = Mesh()
    b.box(0,.217,1.31,5,.47,2.62,STONE)
    for i in range(1,16):
        b.box(0,-.024,i*.157,4.99,.014,.009,'Brick.Joint')
    b.box(0,.155,1.73,5,.66,.13,'Stone.Granite')
    b.box(0,.208,2.57,5,.59,.134,'Stone.Pearl')
    for s in (-1,1):
        b.box(s*2.153,.232,6.37,.694,.53,7.86,'Wall.Sand')
        b.box(s*2.179,-.067,6.33,.49,.113,7.37,'Wall.Honey')
        b.box(s*2.179,-.103,9.833,.604,.218,.149,'Wall.Light')
    if style==1:
        b.box(0,.258,4.86,3.623,.508,4.642,'Wall.Sand')
        recess(b,0,.017,7.18,3.592,2.063,5,GLASS,'Wall.Honey',.306)
        for x in (-1.59,1.59):
            b.box(x,-.031,4.823,.095,.108,4.14,'Wall.Honey')
    elif style==2:
        b.box(0,.24,5.937,1.152,.476,6.635,'Wall.Sand')
        for x in (-1.18,1.18):
            recess(b,x,.021,2.63,1.151,6.611,2,'Glass.Span','Wall.Honey',.325)
            for j in range(1,5):
                b.box(x,.224,2.63+j*1.32,1.176,.148,.063,FRAME)
    else:
        recess(b,0,.021,2.63,3.57,6.61,4,GLASS,'Wall.Honey',.305)
        b.box(0,.206,5.616,3.63,.318,.207,FRAME)
        for x in (-.89,.89):
            b.box(x,.071,5.946,.102,.417,6.633,'Wall.Light')
    b.box(0,.22,9.774,5,.53,1.078,'Wall.Sand')
    b.box(0,-.032,10.041,5,.335,.138,'Tile.Grey')
    b.box(0,.03,10.203,5,.692,.193,'Wall.Ivory')
    return b.data('报告厅 · '+('挑空明窗','高侧窗','双梃灯窗')[style])


def _wall(x,y,angle,length,n,style):
    # 转角朝向消除浮点尾差，墙体阻挡与开间正反面、挑檐分开。
    c,s = round(cos(angle)),round(sin(angle))
    pitch = length/n
    for i in range(n):
        u = (i+.5)*pitch
        place(bay(style),'弘德楼 · 厅窗',x+c*u,y+s*u,0,angle,(pitch/5,1,1))
    nav.block('弘德楼外墙',x+c*length/2-s*.19,y+s*length/2+c*.19,length,.64,0,10.4,angle)


def _portal(b,name,x,y,a=0,width=5.2,main=False):
    """原点在门槛，局部向里为 +Y，踏面轮廓同时喂给网格与导航。"""
    c,s = round(cos(a)),round(sin(a))
    def pos(u,v):
        return (x+c*u-s*v, y+s*u+c*v)
    def slab(u,v,w,d):
        return rect(*pos(u,v),w,d,a)
    def box(u,v,z,w,d,h,m):
        b.box(*pos(u,v),z,w,d,h,m,a)
    def solid(tag,u,v,w,d,lo,hi,mat):
        box(u,v,(lo+hi)*.5,w,d,hi-lo,mat)
        nav.block(name+tag,*pos(u,v),w,d,lo,hi,a)
    def tube(u,v,z,w,t,h,r):
        b.tube((*pos(u,v),z),(*pos(w,t),h),r,'Metal.Zinc',8)
    foot = -8.1 if main else -4.4
    run = .365 if main else .289
    top = foot+4*run
    stair = []
    for j in range(4):
        v = foot+j*run
        h = PAVING+(LEVEL-PAVING)*(j+1)/4
        p = slab(0,v+run/2,width,run)
        b.prism(p,0,h,'Stone.Granite')
        for k in (.054,.087):
            b.flat(slab(0,v+k,width-.04,.017),h+.0025,'Stone.Slate')
        stair.append([pt(q,h) for q in p])
    nav.surface('弘德楼大台阶' if main else name+'踏步','step',stair)
    edge = -3.3 if main else 0.
    p = slab(0,(top+edge)*.5,width,edge-top)
    b.prism(p,0,LEVEL,'Stone.Pearl')
    nav.deck(name+'平台','landing',p,LEVEL)
    if main:
        _front_doors(b)
        return
    for d in (-1,1):
        u = d*(width*.5+.061)
        b.beam((*pos(u,foot),.268),(*pos(u,top),LEVEL+.221),.24,.432,'Stone.Slate')
        b.beam((*pos(u,foot),.515),(*pos(u,top),LEVEL+.468),.336,.086,'Stone.Granite')
        for j in range(6):
            k = j/5
            v = foot+4*run*k
            z = PAVING+k*(LEVEL-PAVING)
            tube(u,v,z+.473,u,v,z+1.116,.037)
        tube(u,foot,PAVING+1.116,u,top,LEVEL+1.116,.044)
        box(u,(top+edge)*.5,LEVEL*.5+.204,.26,edge-top,LEVEL+.408,'Stone.Slate')
        box(u,(top+edge)*.5,LEVEL+.458,.334,edge-top,.1,'Stone.Granite')
        tube(u,top,LEVEL+1.116,u,edge,LEVEL+1.116,.044)
        tube(u,edge,LEVEL+.458,u,edge,LEVEL+1.116,.037)
        nav.barrier(name+'扶栏',[pos(u,foot),pos(u,edge)],.168,.01,LEVEL+1.163)
    # 开扇、拉手与固定扇分开。连续的门楣以上为独立玻璃横亮。
    entries = (0,)
    half = 1.4
    end = width/2
    gaps = [-end]+[u+k for u in entries for k in (-half,half)]+[end]
    for lo,hi in zip(gaps[::2],gaps[1::2]):
        mid = (lo+hi)/2
        solid('固定扇',mid,0,hi-lo,.089,LEVEL,3.766,GLASS)
        for u in (lo,mid,hi):
            solid('门梃',u,0,.088,.18,LEVEL,3.803,FRAME)
        box(mid,-.04,LEVEL+.095,hi-lo,.163,.19,FRAME)
        box(mid,-.065,1.605,hi-lo,.068,.066,'Metal.Aluminium')
    for u in entries:
        tag = name+('左扇' if u<0 else '右扇' if u>0 else '')
        nav.opening(tag,pos(u-1.296,0),pos(u+1.296,0),LEVEL,3.01)
        b.flat(slab(u,0,2.65,.42),LEVEL+.011,'Stone.Granite')
        for d in (-1,1):
            k = u+1.368*d
            box(k,.693,2.177,.058,1.343,3.012,GLASS)
            for z in (LEVEL+.096,3.603):
                box(k,.692,z,.091,1.353,.138,FRAME)
            box(k,1.344,2.145,.087,.088,3.013,FRAME)
            tube(k-d*.098,1.153,1.449,k-d*.098,1.153,2.484,.027)
            for z in (1.515,2.415):
                tube(k,1.153,z,k-d*.098,1.153,z,.022)
            nav.block(tag+'开启门扇',*pos(k-d*.042,.691),.178,1.412,LEVEL,3.71,a)
    box(0,0,3.734,end*2,.235,.135,FRAME)
    cap = 6.28
    box(0,0,(3.801+cap)/2,end*2,.081,cap-3.801,GLASS)
    count = 4
    for j in range(count+1):
        box((j/count-.5)*2*end,0,(3.801+cap)/2,.094,.186,cap-3.801,FRAME)
    for z in (5.033,cap-.049):
        box(0,-.062,z,end*2,.145,.089,FRAME)
    if a!=pi:  # 北门上部由连续的北墙封口
        box(0,.161,8.31,width,.554,4.06,'Wall.Sand')
    box(0,-.777,5.341,width+.42,2.351,.274,'Wall.Light')
    box(0,-1.911,5.531,width+.63,.33,.172,'Tile.Grey')
    box(0,-1.31,5.172,1.64,.185,.062,'Light.Cornice')
    nav.block(name+'横楣',*pos(0,0),width,.243,3.666,10.32,a)

def _front_doors(b):
    # B151 黑框四联双扇，门扇向内开，门轴分置于共用梃两侧。
    for sign in (-1,1):
        x=CENTER+sign*5.65
        b.box(x,FRONT,4.275,3.7,.38,7.35,BRICK)
        _stone_base(b,x,FRONT-.21,3.7,.12)
        nav.block('弘德楼正门退墙',x,FRONT,3.7,.54,0,7.95)
    b.box(CENTER,FRONT,6.805,7.6,.38,2.29,BRICK)
    for i in range(5):
        x=89.2+1.9*i
        b.box(x,FRONT,LEVEL+2.52,.082,.145,5.04,BLACK)
        nav.block('弘德楼正门门梃',x,FRONT,.09,.15,LEVEL,5.69)
    for z in (LEVEL+3.06,LEVEL+4.03,LEVEL+5):
        b.box(CENTER,FRONT,z,7.64,.15,.082,BLACK)
    for i,x in enumerate(DOORS,1):
        name='弘德楼正门'+('' if i==2 else f'第{i}对')
        nav.opening(name,(x-.73,FRONT),(x+.73,FRONT),LEVEL,3.01)
        b.box(x,FRONT,LEVEL+4.03,1.84,.055,1.94,GLASS)
        for d in (-1,1):
            u=x+d*.864
            b.box(u,FRONT+.48,LEVEL+1.54,.035,.82,2.87,GLASS)
            for y in (.09,.88):
                b.box(u,FRONT+y,LEVEL+1.54,.075,.078,2.97,BLACK)
            for z in (.108,2.98):
                b.box(u,FRONT+.48,LEVEL+z,.08,.86,.103,BLACK)
            grip=u-d*.094
            b.tube((grip,FRONT+.73,LEVEL+1),(grip,FRONT+.73,LEVEL+1.89),.021,'Metal.Zinc',8)
            for z in (1.05,1.84):
                b.tube((u,FRONT+.73,LEVEL+z),(grip,FRONT+.73,LEVEL+z),.017,'Metal.Zinc',8)
            nav.block(name+'开启门扇',u-d*.04,FRONT+.49,.18,.9,LEVEL,LEVEL+3)


def _stone_base(b,x,y,w,d):
    # 五皮错缝蘑菇石，正面收边形成凹缝与斜肩。
    b.box(x,y,LEVEL+.45,w,d,.9,'Stone.Slate')
    for j in range(5):
        for k in range(-1,int(w/.39)+1):
            lo=max(0,k*.39+.195*(j%2))
            hi=min(w,(k+1)*.39+.195*(j%2))
            if hi-lo<.02:
                continue
            u=x-w/2+(lo+hi)/2
            v=y-d/2
            z=LEVEL+.09+.18*j
            def face(y,a,h):
                return [(u-a,y,z-h),(u+a,y,z-h),(u+a,y,z+h),(u-a,y,z+h)]
            b.loft(face(v+.003,(hi-lo)/2-.004,.086),
                   face(v-.036-.006*((k+j)%3),(hi-lo)/2-.022,.069),'Stone.Granite')


def portico():
    b = Mesh()
    _portal(b,'弘德楼正门',CENTER,FRONT,width=16.8,main=True)
    for name,x,y,a in [('西门',72,188,-pi/2), ('东南门',114,177,pi/2),
                       ('东门',114,189,pi/2), ('北门',93,212.6,pi)]:
        _portal(b,'弘德楼'+name,x,y,a)
    # B151、152 横缝浅灰条砖，退墙在正立面后约 5.4 m。
    for x,y,z in WASH:
        b.box(x,162.56,4.72,1.76,2.46,6.42,'Stone.Pearl')
        _stone_base(b,x,162.56,1.88,2.58)
        for j in range(43):
            b.box(x,161.326,LEVEL+.91+j*.149,1.754,.014,.009,'Stone.Granite')
        wash(b,x,y,z)
        nav.block('弘德楼门廊柱',x,162.56,1.88,2.58,TOP,8.05)
    for sign in (-1,1):
        x=CENTER+sign*7.95
        b.box(x,165.17,4.275,.90,3.69,7.35,BRICK)
        b.box(x,165.17,LEVEL+.45,.96,3.69,.9,'Stone.Granite')
        nav.block('弘德楼门廊侧壁',x,165.17,.96,3.69,LEVEL,7.95)
    b.box(93,164.14,9.018,16.96,5.634,2.222,'Stone.Pearl')
    for j in range(15):
        b.box(93,161.319,8.045+j*.139,16.86,.015,.009,'Stone.Granite')
    for x in (89,97):
        b.box(x,164.21,7.749,.31,5.52,.333,WHITE)
        b.box(x,163.68,7.571,.118,2.48,.032,'Light.Room')
    b.box(93,164,10.19,17.32,5.84,.18,'Stone.Granite')
    b.box(93,166.64,10.72,16.8,.39,.96,BRICK)
    for x in (85.65,89.4,96.6,100.35):
        b.box(x,161.9,10.74,1.15,1.08,.96,'Stone.Pearl')
    b.box(93,162.75,11.189,20.96,7.452,.29,WHITE)
    hip(b,93,162.75,11.44,21.24,7.65,.83,1.96,ribs=.19)
    for pos,_ in SIGN_LIGHTS:
        b.box(pos[0],pos[1],11.009,.54,.271,.107,FRAME)
        b.box(*pos,.456,.212,.092,'Light.Wash')
    lettering('弘德楼',93,161.203,9.02,7.218,1.543,.206,spacing=1.83)
    # 原片只可辨认绿底圆章与白色书页，按可见轮廓概括。
    x,z=98.16,8.691
    b.tube((x,161.325,z),(x,161.199,z),.455,'Lotus.Green',40)
    circle_xz(b,x,161.191,z,.434,.036,WHITE)
    circle_xz(b,x,161.19,z,.337,.012,WHITE)
    for s in (-1,1):
        for h in (-.123,-.061):
            b.beam((x,161.171,z+h),(x+s*.222,161.171,z+h+.092),.031,.041,WHITE)
        b.tube((x,161.157,z),(x+.091*s,161.157,z+.176),.042,WHITE,7,.016)
    lettering('贵港市高级中学',100.,161.255,8.693,2.462,.319,.071,WHITE)
    b.link('弘德楼 · 四级花岗岩阶与四联双扇门廊')


def _tower():
    """一套方塔，两幅相邻外墙朝南及西，内侧留空给首层通廊。"""
    b=Mesh()
    for a in (0,-pi/2):
        c,s=round(cos(a)),round(sin(a))
        def box(u,v,z,w,d,h,m):
            b.box(c*u-s*v,s*u+c*v,z,w,d,h,m,a)
        box(0,-3.98,1.36,8.36,.41,2.72,STONE)
        box(0,-4.021,2.652,8.43,.52,.164,'Stone.Pearl')
        for side in (-1,1):
            box(side*3.16,-3.946,11.336,2.04,.51,17.29,'Wall.Sand')
            box(side*2.27,-4.205,11.34,.25,.26,17.32,'Wall.Honey')
        box(0,-3.872,11.32,4.34,.142,17.24,'Glass.Span')
        for i in range(-2,3):
            box(i*1.047,-3.989,11.328,.089,.193,17.216,FRAME)
        for i in range(10):
            box(0,-3.997,2.816+i*1.891,4.28,.157,.085,FRAME)
        box(0,-4.029,19.94,8.43,.591,.72,LIGHT)
        box(0,-4.053,21.25,8.29,.375,1.952,'Stone.Slate')
        box(0,-4.275,21.317,3.47,.191,1.406,WHITE)
        for j in range(-6,7):
            box(j*.192,-4.387,21.317,.096,.071,1.071,'Wall.Light')
    b.box(0,0,16.24,7.63,7.63,12.07,'Wall.Sand')
    for z,w,h,m in ((19.428,8.64,.182,WHITE),(20.231,8.97,.31,'Tile.Grey'),(22.11,8.91,.264,LIGHT)):
        b.box(0,0,z,w,w,h,m)
    layered_cap(b,0,0,22.194,8.53,8.53,.65)
    hip(b,0,0,23.014,9.98,9.98,1.233,1.58,ribs=.195)
    b.box(0,0,24.362,6.89,6.89,.38,'Tile.Grey')
    hip(b,0,0,24.586,7.42,7.42,1.937,ribs=.194)
    return b.data('弘德楼 · 通高竖窗重檐攒尖方塔')


def _north(b):
    # C030 由东北望西南。留原北门，东端坡道接片中可见的小门。
    for lo,hi in ((72,90.4),(95.6,105.5),(107.7,114)):
        x=(lo+hi)/2
        b.box(x,212.29,3.42,hi-lo,.5,6.84,'Stone.Granite')
        b.box(x,212.34,.48,hi-lo,.55,.96,STONE)
        nav.block('弘德楼北外墙',x,212.29,hi-lo,.55,0,6.84)
    b.box(106.6,212.29,5.15,2.2,.5,3.38,'Stone.Granite')
    b.box(106.6,212.6,3.49,2.28,.26,.12,BLACK)
    for x in (105.56,107.64):
        b.box(x,212.61,2.06,.09,.16,2.84,BLACK)
        b.box(x,212.09,2.06,.08,1,2.84,BLACK)
        b.box(x,212.09,2.06,.09,.85,2.57,GLASS)
        nav.block('弘德楼北侧门扇',x,212.09,.12,1.15,LEVEL,3.5)
    nav.opening('弘德楼北坡道门',(105.67,212.6),(107.53,212.6),LEVEL,2.78)
    b.box(93,212.28,12.39,42,.52,11.1,BRICK)
    b.box(93,212.28,19.1,42,.63,2.32,'Stone.Granite')
    b.box(93,212.63,17.97,42,.24,.11,'Stone.Pearl')
    b.box(93,212.31,6.55,5.2,.49,.58,'Stone.Granite')
    def window(x,z,w,h,n,rows):
        b.box(x,212.61,z+h/2,w,.1,h,'Glass.Study')
        for i in range(n+1):
            b.box(x+(i/n-.5)*w,212.69,z+h/2,.057,.115,h,BLACK)
        for i in range(rows+1):
            b.box(x,212.7,z+h*i/rows,w+.06,.12,.064,BLACK)
    for d in (-1,1):
        for u in (13.3,16.43):
            window(93+d*u,6.96,1.29,9.95,2,12)
        b.box(93+d*16.3,212.69,6.83,9.4,.62,.18,'Stone.Pearl')
        for z in (11.03,14.76):
            window(93+d*1.88,z,2.51,2.51,3,3)
        for z,h in ((7.97,1.82),(11.03,2.15),(14.76,2.51)):
            window(93+d*7.81,z,.72,h,1,3)
        for u,w in ((4.66,2.61),(7.81,.79),(10.16,2.6),(16.43,1.29)):
            window(93+d*u,2.26,w,1.94,2 if w<2 else 3,2)
    # 平台向西落坡，东侧四级短梯，与北门独立。
    p=rect(107.1,213.84,5,2.48)
    b.prism(p,0,LEVEL,'Stone.Granite')
    nav.deck('弘德楼北侧平台','landing',p,LEVEL)
    p=rect(100.85,213.84,7.5,2.48)
    face=[pt(q,PAVING if q[0]<101 else LEVEL) for q in p]
    b.loft([pt(q,0) for q in p],face,'Stone.Granite')
    nav.surface('弘德楼北侧坡道','ramp',[face])
    steps=[]
    for i in range(4):
        p=rect(109.8+.4*i,213.84,.4,2.48)
        z=LEVEL-.15*i
        b.prism(p,0,z,'Stone.Pearl')
        steps.append([pt(q,z) for q in p])
    nav.surface('弘德楼北侧短梯','step',steps)
    for a,c,lo,hi,n in ((97.1,104.6,PAVING,LEVEL,7),(104.6,109.6,LEVEL,LEVEL,5),
                        (109.6,111.2,LEVEL,PAVING,2)):
        for i in range(n+1):
            x=a+(c-a)*i/n
            h=lo+(hi-lo)*i/n
            b.tube((x,215,h-.03),(x,215,h+.99),.027,'Metal.Zinc',8)
        for dz in (.36,.67,.99):
            b.tube((a,215,lo+dz),(c,215,hi+dz),.032,'Metal.Zinc',8)
    nav.barrier('弘德楼北坡道扶手',[(97.1,215),(111.2,215)],.046,0,LEVEL+1.04)


def _facades(b):
    tower=_tower()
    for i,(x,y) in enumerate(((75.22,166.51),(110.78,166.51))):
        a=i*pi/2
        place(tower,'弘德楼 · 角塔',x,y,0,a)
        for t in (a,a-pi/2):
            nav.block('弘德楼塔基',x+sin(t)*3.99,y-cos(t)*3.99,8.44,.52,0,22.3,t)
    for s in (-1,1):
        # 竖向构件分置门洞两侧，三处侧门均保持全宽。
        for y in (163.91,169.28,173.62,180.42,184.67,192.56,198.72,205.14,212.08):
            x=93+s*21.64
            b.box(x,y,10.053,1.132,1.318,20.106,'Wall.Honey')
            b.box(x+s*.573,y,11.319,.102,1.035,16.871,'Wall.Light')
            b.box(x,y,1.42,1.274,1.414,2.84,STONE)
            b.box(x,y,19.592,1.49,1.54,.704,LIGHT)
            nav.block('弘德楼通高壁柱',x,y,1.274,1.414,0,20.4)
        for i in range(8):
            y=188+(i-3.5)*5.48
            place(_upper_bay(),'弘德楼 · 侧墙高窗',93+s*21,y,0,s*pi/2,(5.48/5,1,1))
        x=93+s*11.55
        recess(b,x,163.064,2.713,4.871,15.982,4,'Glass.Span','Wall.Honey',.20)
        for j in range(1,8):
            b.box(x,163.189,2.713+j*1.997,4.89,.139,.091,FRAME)
        b.box(x,163.641,15.183,6.3,.533,9.77,'Wall.Sand')
    _north(b)
    # B155/160 两排横窗，每排为短、长、短三组。
    b.box(93,163.775,13.16,16.89,.712,5.96,BRICK)
    b.box(93,163.775,18.19,16.89,.712,4.1,'Stone.Granite')
    for z in (12.58,16.12):
        for dx,w,n in ((-5.97,3.04,5),(0,7.85,12),(5.97,3.04,5)):
            recess(b,93+dx,163.012,z,w,2.09,n,'Glass.Study',BRICK,.26)
    b.box(93,162.62,19.43,21,3.65,.23,WHITE)
    hip(b,93,162.62,19.66,21.1,3.76,.59)
    for y in (163.4,212.6):
        b.box(93,y,19.948,42.5,1.257,1.108,LIGHT)
    for x in (72,114):
        b.box(x,188,19.948,1.252,49.211,1.108,LIGHT)


@lru_cache(None)
def _upper_bay():
    b=Mesh()
    b.box(0,.31,15.099,5,.49,9.643,'Wall.Sand')
    recess(b,0,-.281,11.723,3.236,6.998,3,'Glass.Span','Wall.Honey',.208)
    for j in range(1,4):
        b.box(0,-.132,11.72+j*1.75,3.26,.135,.077,FRAME)
    return b.data('弘德楼 · 上层深窗')


def shell():
    b=Mesh()
    ext = rect(93,188,42,49.2)
    b.prism(ext,0,TOP,STONE)
    b.flat(ext,LEVEL,'Stone.Marble')
    nav.deck('弘德楼门廊与前厅','landing',ext,LEVEL)
    # 四面实墙在门洞处断开；南廊向里退 3.3 m。
    _wall(72,163.4,0,12.6,3,2)
    _wall(101.4,163.4,0,12.6,3,2)
    for y,d,n,k in ((163.4,11,2,2),(179.6,6.8,1,0),(191.6,21,4,1)):
        _wall(114,y,pi/2,d,n,k)
    _wall(72,212.6,-pi/2,22,4,1)
    _wall(72,185.4,-pi/2,22,4,2)
    _facades(b)
    # 门厅吊顶只覆盖中跨，边梯全程挑空。两侧横廊从第二跑下穿。
    b.box(93,174.32,10.603,18.96,18.98,.347,WHITE)
    for i in range(-9,10):
        b.flat(rect(93+i*1.03,173.55,.011,13.69),LEVEL+.003,'Stone.Granite')
    for i in range(13):
        b.flat(rect(93,167.1+i*1.068,19.3,.011),LEVEL+.005,'Stone.Granite')
    for y in (168.53,171.87,175.21,178.55,181.89):
        b.box(93,y,10.232,18.93,.22,.397,'Wood.Cedar')
        for x in (86.41,90.8,95.2,99.59):
            b.box(x,y,10.012,2.54,.177,.06,'Light.Hall')
    b.link('弘德楼 · 九跨壁柱与挑高前厅')


@lru_cache(None)
def _seats():
    # 面朝 +Y 的四联翻板椅共用一本体，扶手、椅背曲面与支脚有厚度。
    b=Mesh()
    for i in range(4):
        x=(i-1.5)*.606
        b.box(x,0,.47,.533,.477,.107,'Red.Grille')
        b.box(x,0,.401,.523,.445,.046,'Wood.Shadow')
        b.loft([pt(p,.374) for p in rect(x,-.193,.516,.129)],
               [pt(p,1.037) for p in rect(x,-.289,.533,.136)],'Red.Grille')
        b.box(x,-.351,.917,.496,.036,.104,'Wood.Cedar')
    for i in range(5):
        x=(i-2)*.606
        b.box(x,0,.334,.049,.18,.668,FRAME)
        b.box(x,0,.655,.066,.493,.054,'Wood.Rail')
        b.box(x,0,.026,.077,.354,.052,FRAME)
    return b.data('报告厅 · 四联座椅')


def _slab(b,name,p,z,thick):
    b.prism(p,z-thick,z,WHITE)
    nav.upper_deck(name,'landing',p,z)
    nav.poly(name+'底板',p,z-thick,z-.373)


def _flights(b):
    """两侧三跑直梯。高处按踏板底标高阻挡，横通道净空留在第二跑下面。"""
    for side,tag in ((-1,'西'),(1,'东')):
        x=93+side*11.9
        name='弘德楼'+tag+'梯'
        y=169.2
        faces=[]
        rail=[]
        for i in range(48):
            d=1.41 if i in (15,31) else .29
            z=LEVEL+(i+1)*.16
            p=rect(x,y+d/2,3.12,d)
            b.prism(p,z-.426,z,'Stone.Pearl')
            b.flat(rect(x,y+.034,3.04,.024),z+.003,FRAME)
            faces.append([pt(k,z) for k in p])
            if i in (15,31):
                b.box(x,y+d/2,z-.453,2.8,.116,.069,'Light.Room')
            # 高于脚面约 2 m 后才能下穿。底板止于踏面下方，防止半径触及下两级。
            if 2<=i<=15:
                # 首跑侧墙完全随踏步收边，封底实体不高过任一踏板。
                b.prism(p,LEVEL,z-.426,'Wood.Rose')
                nav.poly(name+'梯基',p,LEVEL,z-.366)
            else:
                nav.poly(name+'梯梁',p,z-.426,z-.366)
            rail.append((y+.076,z))
            if d>1:
                rail.append((y+d-.076,z))
            y+=d
        nav.upper_surface(name+'三段踏面','step',faces)
        for s in (-1,1):
            xx=x+s*1.507
            rail_path=rail+[(185.36,BALCONY)]
            for (v,h),(vv,hh) in zip(rail_path,rail_path[1:]):
                b.box(xx,v,h+.507,.044,.05,1.016,'Steel.Brushed')
                b.beam((xx,v,h+.09),(xx,vv,hh+.09),.137,.179,WHITE)
                b.tube((xx,v,h+1.028),(xx,vv,hh+1.028),.044,'Wood.Rail',7)
                b.beam((xx,v,h+.594),(xx,vv,hh+.594),.038,.057,FRAME)
                nav.barrier(name+'扶手',[(xx,v),(xx,vv)],.074,h-.28,hh+1.071)
        nav.opening(name+'起步',(x-1.39,168.69),(x+1.39,168.69),LEVEL,6.42)
    # 池座后入口，短梯抬升到最后一排，前排逐级回到首层标高。
    steps=[]
    for i in range(14):
        z=LEVEL+(i+1)*.15
        p=rect(93,180.55+i*.3,19.64,.3)
        b.prism(p,LEVEL,z,'Stone.Pearl')
        b.flat(rect(93,180.435+i*.3,19.55,.027),z+.004,'Gold.Bronze')
        steps.append([pt(q,z) for q in p])
    nav.surface('弘德楼池座入口阶','step',steps)
    for side in (-1,1):
        x=93+side*9.79
        b.beam((x,180.4,LEVEL+1.09),(x,184.6,REAR+1.09),.086,.093,'Wood.Rail')
        nav.barrier('池座扶手',[(x,180.4),(x,184.6)],.086,LEVEL,REAR+1.13)
        for i in range(14):
            b.box(x,180.55+i*.3,LEVEL+.15*i+.618,.053,.056,.993,FRAME)
        nav.block('弘德楼池座后挡墙',93+side*12.7,184.69,5.82,.18,LEVEL,REAR)
    _slab(b,'弘德楼楼座入口',rect(93,185.88,31.2,1.04),BALCONY,.42)
    for x,w in ((78.7,2.8),(93,20.68),(107.3,2.8)):
        b.box(x,185.51,14.3675,w,.3,12.173,'Wood.Cedar')
        nav.block('弘德楼楼座后墙',x,185.51,w,.3,BALCONY,20.47)
    # 后墙控制室观察窗与吸声板。用通长灯槽勾出二层边界。
    for j in range(-2,3):
        x=93+j*3.66
        b.box(x,185.698,LEVEL+9.944,3.31,.121,1.932,FRAME)
        b.box(x,185.772,LEVEL+9.944,3.142,.048,1.748,'Glass.Span')
        b.box(x,185.822,LEVEL+9.944,.078,.089,1.758,FRAME)
        b.box(x,185.818,LEVEL+8.911,3.419,.241,.114,'Wood.Rail')
    for j in range(-10,11):
        x=93+1.461*j
        b.box(x,185.74,LEVEL+13.807,1.4,.273,4.315,'Wall.Light' if j%4 else 'Wall.Sand')
        b.box(x,185.935,LEVEL+11.583,1.43,.159,.084,'Light.Room')
    for x,tag in ((81.1,'西'),(104.9,'东')):
        b.box(x,185.51,16.0145,3.12,.3,8.859,'Wood.Rose')
        b.box(x,185.71,LEVEL+11.139,.738,.128,.224,'Light.Room')
        nav.opening('弘德楼楼座'+tag+'门',(x-1.44,185.95),(x+1.44,185.95),BALCONY,3.25)


def _tiers(b,upper):
    """弧形排按四联椅分弦，通道、排架、前沿栏板均从同一组弦端点放样。"""
    name='弘德楼'+('楼座' if upper else '池座')
    base,count,rise=(BALCONY,6,.16) if upper else (REAR,14,.15)
    pitch=1.015
    faces=[]
    for side in (-1,1):
        # 把中道分给第一片，边道分给最后一片。
        stations=[0,3.68,6.16,8.64,11.12,13.60,15.6]
        for k,(l,r) in enumerate(zip(stations,stations[1:])):
            x,u=93+side*l,93+side*r
            a,c=187.76+.0054*l*l,187.76+.0054*r*r
            start=186.4 if upper else 184.6
            p=[(x,start),(u,start),(u,c),(x,a)]
            if upper:
                _slab(b,name+'后通道',p,base,.435)
            else:
                b.prism(p,TOP,base,'Wood.Shadow')
                nav.deck(name+'后通道','landing',p,base)
            angle=atan((c-a)/(u-x))
            for i in range(count):
                v,t=a+i*pitch,c+i*pitch
                z=base-(i+1)*rise
                p=[(x,v),(u,t),(u,t+pitch),(x,v+pitch)]
                if upper:
                    b.prism(p,z-.473,z,'Wood.Cedar')
                    nav.poly(name+'排架',p,z-.473,z-.377)
                    if i%2==0:
                        # 梁底与每段弧形楼板同坡，避免直梁上穿楼座。
                        b.beam((x,v+.51,z-.593),(u,t+.51,z-.593),.374,.246,'Wood.Rose')
                        b.beam((x,v+.51,z-.743),(u,t+.51,z-.743),.154,.058,'Light.Hall')
                elif i<count-1:
                    b.prism(p,TOP,z,'Wood.Cedar')
                b.flat(p,z+.009,'Wood.Shadow')
                faces.append([pt(q,z) for q in p])
                if k in (0,5):
                    b.beam((x,v+.036,z+.013),(u,t+.036,z+.013),.032,.014,'Gold.Bronze')
                # 靠近舞台收掉最外一组，四联椅随弦转向台口。
                if k>=5 or (not upper and k==4 and i>=9):
                    continue
                mid=1.2 if k==0 else l
                cx=93+side*(mid+r)*.5
                cy=v+(t-v)*((mid+r)/2-l)/(r-l)+.545
                place(_seats(),name+'座排',cx,cy,z+.011,angle)
                nav.block(name+'座排',cx+sin(angle)*.055,cy-cos(angle)*.055,
                          2.49,.643,z-.009,z+1.078,angle)
            if upper:
                # 封闭楼座弧形前缘。玻璃护栏上沿压木扶手，下口藏灯。
                v,t=v+pitch,t+pitch
                for dz,w,h,m in ((-.334,.22,.754,'Wood.Rose'),(.145,.175,.311,'Wood.Rail'),
                                  (.678,.046,.81,GLASS),(1.097,.105,.079,'Gold.Bronze'),
                                  (-.63,.258,.052,'Light.Room')):
                    b.beam((x,v,z+dz),(u,t,z+dz),w,h,m)
                b.box(x,v,z+.683,.066,.072,.803,FRAME)
                nav.barrier('弘德楼楼座弧栏',[(x,v),(u,t)],.11,z-.724,z+1.14)
    (nav.upper_surface if upper else nav.surface)(name+'扇形踏面','step',faces)


def _hall():
    b=Mesh()
    def wall(tag,x,y,w,d,lo,hi,mat):
        b.box(x,y,(lo+hi)/2,w,d,hi-lo,mat)
        nav.block('弘德楼'+tag,x,y,w,d,lo,hi)
    _flights(b)
    _tiers(b,False)
    _tiers(b,True)
    # 后墙分池座和楼座开门，台口两侧另留平进的疏散门。
    for x,w in ((78.75,2.7),(87.6,7.72),(98.4,7.72),(107.25,2.7)):
        wall('池座隔墙',x,185.68,w,.29,REAR,LEVEL+7.246,'Wood.Rose')
        for i in range(round(w/.211)):
            b.box(x-w/2+.109+i*.211,185.49,LEVEL+4.603,.076,.14,4.895,'Wood.Rail')
    for x in (81.92,93,104.08):
        # 中门接迎宾阶，左右观察窗面向池座。
        if x!=93:
            wall('池座侧墙',x,185.68,3.64,.298,REAR,LEVEL+7.246,'Wood.Cedar')
            b.box(x,185.842,LEVEL+4.982,2.814,.104,1.578,'Glass.Span')
            continue
        b.box(x,185.68,LEVEL+6.228,3.08,.301,2.035,'Wood.Rose')
        nav.opening('弘德楼报告厅中门',(x-1.45,185.68),(x+1.45,185.68),REAR,3.095)
        b.box(x,185.411,LEVEL+6.235,4.688,.211,1.205,'Wood.Shadow')
        lettering('报告厅',x,185.239,LEVEL+6.235,3.427,.818,.116)
    for s in (-1,1):
        x=93+s*15.764
        wall('厅侧墙',x,193.97,.328,18.2,LEVEL,20.315,'Wood.Rose')
        wall('厅侧墙',x,207.584,.328,3.947,LEVEL,20.315,'Wood.Rose')
        b.box(x,204.34,12.4375,.328,2.56,15.755,'Wood.Rose')
        nav.opening('弘德楼报告厅'+('西' if s<0 else '东')+'门',(x,203.14),(x,205.52),LEVEL,3.9)
        b.box(x-s*.207,204.34,LEVEL+4.187,.151,.77,.237,'Light.Room')
        for j in range(11):
            y=185.78+j*1.62
            b.box(x-s*.19,y,LEVEL+9.142,.128,1.571,14.16,'Wood.Cedar')
            b.box(x-s*.281,y,LEVEL+13.162,.142,1.568,4.306,'Wall.Light')
            if j%2==0:
                b.box(x-s*.35,y,LEVEL+13.148,.091,.083,4.271,'Light.Room')
                b.box(x-s*.291,y,LEVEL+4.422,.078,.089,3.429,'Light.Cornice')
    wall('舞台后墙',93,209.292,31.61,.348,LEVEL,20.315,'Wood.Rose')
    wall('舞台',93,207.418,30.97,3.534,LEVEL,LEVEL+0.745,'Wood.Cedar')
    b.box(93,207.418,LEVEL+0.763,31.02,3.58,.05,'Wood.Rail')
    b.box(93,205.63,LEVEL+0.535,30.81,.061,.057,'Gold.Bronze')
    b.box(93,208.901,LEVEL+6.066,16.575,.38,9.416,'Metal.Black')
    b.box(93,208.667,LEVEL+6.066,16.16,.103,9.09,'Stone.Marble')
    b.box(93,207.356,LEVEL+12.884,31.13,2.34,3.624,'Red.Wine')
    b.box(93,206.41,LEVEL+11.027,16.107,.281,.069,'Light.Hall')
    for s in (-1,1):
        for i in range(19):
            x=93+s*(8.605+i*.368)
            b.cyl(x,207.465+.101*(i%2),LEVEL+6.001,.237,10.483,'Red.Grille',9,.201)
        for i in range(5):
            b.cyl(93+s*(13.839+i*.367),206.178,LEVEL+6.001,.24,10.483,'Red.Wine',8,.205)
        # 台口两侧悬挂线阵扬声器。
        b.box(93+s*11.93,206.742,LEVEL+10.595,.141,1.549,.122,FRAME)
        for j in range(5):
            b.box(93+s*11.93,206.092+j*.32,LEVEL+10.422-j*.1765,.094,.117,.349+j*.353,FRAME)
        b.box(93+s*11.93,206.884,LEVEL+10.881,.147,.154,.512,FRAME)
        for j in range(5):
            b.box(93+s*11.93,206.092+j*.32,LEVEL+10.125-j*.353,.682,.408,.335,'Metal.Black')
    b.box(85.1,206.558,LEVEL+1.385,1.17,.64,1.186,'Wood.Rose')
    b.box(85.1,206.558,LEVEL+2.016,1.39,.791,.09,'Wood.Rail')
    for s in (-1,1):
        b.tube((85.1+.42*s,206.614,LEVEL+2.057),(85.1+.21*s,206.735,LEVEL+2.428),.021,FRAME,6)
    # 吸声板之间露出横向桁架与嵌灯。
    for i in range(7):
        y=186.64+3.457*i
        for z in (17.73,19.098):
            b.box(93,y,z,31.4,.198,.194,FRAME)
        for j in range(16):
            x=77.4+j*1.95
            b.beam((x,y,17.73+1.368*(j%2)),(x+1.95,y,19.098-1.368*(j%2)),.118,.139,FRAME)
        for x in (81.72,89.24,96.76,104.28):
            b.box(x,y,17.574,5.813,.251,.127,'Light.Hall')
            if i<6:
                b.box(x,y+1.728,19.448,7.402,3.299,.282,WHITE)
    b.link('弘德楼 · 报告厅与台口、扇形迎宾阶及楼座')


@lru_cache(None)
def _chiller():
    b=Mesh()
    for x in (-.91,.91):
        b.box(x,0,.141,.178,3.04,.282,'Stone.Slate')
    b.box(0,0,.913,2.605,2.779,1.276,'HVAC.White')
    for s in (-1,1):
        b.box(0,s*1.403,.956,2.24,.042,.914,'HVAC.Fan')
        for j in range(7):
            b.box(0,s*1.457,.571+j*.127,2.328,.081,.038,'Metal.Zinc')
    b.cyl(0,0,1.627,1.044,.151,'HVAC.Fan',20)
    for j in range(-5,6):
        b.box(0,.176*j,1.711,2*(1-(.176*j)**2)**.5,.038,.032,'Metal.Zinc')
    return b.data('弘德楼 · 后场风冷机组')


def _hall_roof(b):
    layered_cap(b,93,188,20.081,42.65,49.89,.841)
    # 环坡留空的内缘落在封闭设备平台上，不穿透主厅顶板。
    # 北段抬檐露出设备层，白色框架与瓦坡分开，保留原机位。
    hip(b,93,184.9,20.914,44.52,45.42,1.19,2.49,ribs=.219,well=True)
    for j in range(-3,4):
        x=93+j*6.57
        b.box(x,212.23,22.02,1.39,.94,2.48,'Stone.Pearl')
    b.box(93,212.21,23.19,42.3,1.17,.28,WHITE)
    hip(b,93,211.76,23.48,44.36,4.32,1.09,1.22,ribs=.21,well=True)
    for j in range(-6,7):
        b.box(93+j*3.29,211.76,24.63,.18,2.04,.23,WHITE)
    for y in (210.82,212.70):
        b.box(93,y,24.68,40.28,.24,.35,WHITE)
    b.box(93,188,21.367,39.65,46.79,1.45,'Stone.Pearl')
    b.box(93,186.825,22.623,32.62,36.118,1.102,'Wall.Reveal')
    b.box(93,186.825,23.192,33.08,36.617,.164,'Tile.Grey')
    # 低拱站缝板屋顶，按折线放样，脊线和纵向压条同坡。
    for s in (-1,1):
        a=[(93,168.445,24.035),(93+s*16.59,168.445,23.31)]
        c=[(x,205.205,z) for x,y,z in a]
        b.patch([a[0],a[1],c[1],c[0]][::s],'Clay.Trim')
        for p,q in (a,c):
            b.patch([p,q,(q[0],q[1],23.247),(p[0],p[1],23.247)],'Wall.Reveal')
        for i in range(1,15):
            b.box(93+s*i*1.178,186.825,24.051-.05147*i,.065,36.76,.096,'Wall.Sand')
    b.box(93,186.825,24.052,.197,36.82,.168,'Wall.Sand')
    b.box(93,205.883,22.33,31.6,.529,.475,'Metal.Zinc')
    for j in range(-4,5):
        x=93+3.56*j
        place(_chiller(),'弘德楼 · 风冷机组',x,208.056,22.092)
        b.box(x,206.269,22.468,.415,1.036,.391,'Metal.Aluminium')


def build():
    from refectory import hall_lighting
    hall_lighting()
    material(BRICK,"d59464",.77,0,52)
    group('13 弘德楼 · 报告厅')
    shell()
    portico()
    _hall()
    roof=Mesh()
    _hall_roof(roof)
    roof.link('弘德楼 · 四合双层红瓦与挑高厅屋面')
    b=Mesh()
    p=rect(92.51,188.485,52.02,61.97)
    b.prism(p,-.017,PAVING,'Stone.Pearl')
    nav.deck('弘德楼环廊','paving',p,PAVING)
    for i in range(-13,14):
        b.flat(rect(93+i*1.89,188.485,.013,61.96),PAVING+.002,'Paving.Joint')
    for j in range(-16,17):
        b.flat(rect(92.51,188+j*1.845,52,.014),PAVING+.003,'Paving.Joint')
    b.link('弘德楼 · 外廊石材铺地')
    nav.teleport('弘德楼报告厅',(93,141.5,0),(93,161.29,9.02))
    nav.teleport('弘德楼报告厅中道',(93,204.35,LEVEL),(93,188,7.42))
    nav.teleport('弘德楼二层楼座',(93,187.02,BALCONY),(93,207.65,6.93))
    nav.routes(ROUTES)
    # 逐排跨过扇形池座两侧独立边道；中道已由报告厅纵贯线覆盖。
    nav.upper_routes({'弘德楼池座'+side+'侧逐排下阶':[(x,187.1),(x,203.78)]
                      for x,side in ((78.62,'西'),(107.38,'东'))},REAR)
    nav.upper_routes({
        '弘德楼楼座后通道':[(81.1,187.02),(104.9,187.02)],
        '弘德楼楼座下行观演':[(93,187.02),(93,193.31)],
        '弘德楼楼座西侧至前栏':[(78.62,187.02),(78.62,194.1)],
        '弘德楼楼座东侧至前栏':[(107.38,187.02),(107.38,194.1)],
    },BALCONY)
    nav.upper_routes({'弘德楼楼座下'+tag+'梯':ROUTES['弘德楼'+tag+'梯上楼座'][-2::-1]
                      for tag in ('西','东')},BALCONY)
    nav.info['hongde']={'steps':4,'landing':nav.metric(LEVEL),
                        'mainDoor':nav.xyz((DOORS[1],FRONT,LEVEL)),
                        'mainDoors':[nav.xyz((x,FRONT,LEVEL)) for x in DOORS],
                        'auditorium':nav.xyz((93,204.35,LEVEL)),
                        'balcony':nav.xyz((93,187.02,BALCONY)),
                        'rows':[14,6],'balconySteps':48,
                        'stairs':[nav.xyz((x,168.27,LEVEL)) for x in (81.1,104.9)]}
