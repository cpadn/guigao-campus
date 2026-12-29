"""教学翼标准课室。局部原点为室内地面中心，西讲台、南外窗、北外廊。
原 8.10 × 10.60 米课室扩至 8.42 × 11 米。南窗内衬减薄，北廊柱外移。
"""
from functools import lru_cache
from math import atan2, cos, sin, pi
from kit import Mesh, place, rect, lettering
import navdata as nav

W,D,CEILING=8.42,11.,3.85
CX,CY=0.,-5.785+W/2
FRONT_WALL=CY+W/2
ROWS=tuple(-2.68+i*.90 for i in range(8))
PAIRS=(-3.105,-1.035,1.035,3.105)
FRONT,REAR=-3.73,4.78
DOORS=((FRONT,1.38),(REAR,1.30))
HALL=4.55
WOOD,STEEL,WHITE='Wood.Birch','Steel.Brushed','Metal.White'
INK='Metal.Frame'
COVERS=('Metal.Blue','Red.Grille','Board.Green','Wall.Honey','Metal.Teal','Door.Vermilion')
LIGHTS=tuple((x,y,3.186) for y in (-3.10,.18,3.10) for x in (-3.59,-1.21,1.19,3.55))

def sash(b,x,y,z,w,h,n,glass):
    """推拉窗下扇收向边框，亮子保留反光玻璃，中部开扇能直接看进室内。"""
    band=h*.736
    for j in range(n+1):
        b.box(x+w*(j/n-.5),y,z+h/2,.055 if j in (0,n) else .038,.102,h,INK)
    for k in (.03,band,h-.03):
        b.box(x,y,z+k,w,.112,.056,INK)
    b.box(x,y,z+(band+h)*.5,w-.056,.024,h-band-.052,glass)
    for side in (-1,1):
        # 左右叠扇双轨与扣手
        a=x+side*(w*.5-w/n)
        b.box(a-side*.067,y+.044,z+band*.5,.035,.058,band-.035,INK)
        b.box(a-side*.098,y+.092,z+.77,.021,.039,.182,STEEL)
    b.box(x,y,z-.027,w+.066,.309,.062,'Stone.Granite')

def curtain(b,x,y,w):
    bands=((.47,1.59),(1.59,3.429))
    for i in range(12):
        def edge(k,z):
            spread=.85+.15*abs(z-1.59)/1.84
            return (x+(k/12-.5)*w*spread,y+(.047 if k%2 else -.047)*spread,z)
        for za,zb in bands:
            p=[edge(i,za),edge(i+1,za),edge(i+1,zb),edge(i,zb)]
            b.loft(p,[(u,v-.012,h) for u,v,h in p],'Fabric.Khaki')

def banner(b):
    # 国旗以三十乘二十格放样。小星各有一角指向大星。
    b.box(-5.258,0,3.132,.042,1.11,.74,'Red.Silk')
    for u,v,r in ((5,5,3),(10,2,1),(12,4,1),(12,7,1),(10,9,1)):
        y,z=(u-15)*.037,3.132+(10-v)*.037
        a=pi/2 if r==3 else atan2(v-5,5-u)
        pts=[(-5.233,y+.037*r*t*cos(a+i*pi/5),z+.037*r*t*sin(a+i*pi/5))
             for i,t in enumerate((1,.382)*5)]
        for i,p in enumerate(pts):
            b.patch([(-5.233,y,z),p,pts[(i+1)%10]],'Gold.Star')

def boards(b):
    start=len(b.v)
    lamp=len(b.fixtures)
    banner(b)
    # 面西就座时左手为南。保留原后墙，前墙两块独立边框和粉笔槽。
    b.box(5.242,0,1.83,.115,5.68,1.683,STEEL)
    b.box(5.167,0,1.83,.046,5.57,1.566,'Board.Green')
    b.box(5.125,0,.974,.183,5.72,.052,INK)
    for y,w,m in ((-1.58,2.53,'Tile.SchoolWhite'),(1.31,3.08,'Board.Green')):
        b.box(-5.24,y,1.83,.12,w,1.68,INK)
        b.box(-5.168,y,1.83,.032,w-.096,1.58,m)
        b.box(-5.125,y,.974,.183,w+.014,.052,STEEL)
    b.box(-5.25,-1.58,3.13,.10,.23,.32,STEEL)
    b.box(-4.78,-1.58,3.18,.92,.088,.085,WHITE)
    b.box(-4.36,-1.58,3.06,.08,.083,.19,STEEL)
    b.box(-4.36,-1.58,2.963,.309,.414,.133,WHITE)
    b.tube((-4.43,-1.58,2.91),(-4.48,-1.58,2.878),.052,INK,12)
    b.box(-5.141,-3.19,3.22,.32,1.29,.397,'HVAC.White')
    b.box(-4.976,-3.19,3.107,.023,1.163,.075,INK)
    b.box(-4.958,-3.19,3.096,.044,1.156,.031,WHITE)
    b.box(-4.974,-2.69,3.238,.025,.074,.026,'Metal.Teal')
    for i in range(4):
        b.box(-5.107,.47+i*.098,1.012,.016,.073,.017,WHITE)
    b.box(-5.104,1.71,1.034,.093,.204,.064,'Wood.Shadow')
    for y in (-2.07,2.07):
        b.box(-5.152,y,3.218,.26,.333,.343,INK)
        b.box(-5.014,y,3.218,.027,.276,.284,'Metal.Black')
    for y in (-1.62,0,1.62):
        for d in (-.51,.51):
            b.beam((-5.3,y+d,2.995),(-4.745,y+d,2.836),.025,.021,STEEL)
        b.box(-4.745,y,2.834,.113,1.406,.085,WHITE)
        b.box(-4.745,y,2.781,.106,1.35,.024,'Light.Room')
    for x,r,mat in ((-5.233,.235,INK),(-5.184,.214,'Tile.Ivory')):
        b.tube((x-.039,3.15,2.64),(x,3.15,2.64),r,mat,24)
    for dy,dz in ((-.071,.078),(.16,.04)):
        b.tube((-5.175,3.15,2.64),(-5.175,3.15+dy,2.64+dz),.009,INK,5)
    # 后墙学习园地与分格书柜，深度控制在 250 mm。
    for i in range(5):
        y=(i-2)*.898
        b.box(5.126,y,1.717,.026,.775,1.018,'Tile.SchoolWhite')
        b.box(5.106,y,2.109,.016,.61,.101,COVERS[i])
        for j in range(6):
            b.box(5.106,y,1.936-.106*j,.012,.514+.09*sin(j+i),.026,'Stone.Granite')
        b.box(5.186,y*1.4,.45,.22,1.233,.834,WOOD)
        b.box(5.062,y*1.4,.442,.028,1.11,.677,'Wood.Shadow')
        b.box(5.042,y*1.4,.43,.027,1.135,.038,WOOD)
        for j in range(6):
            h=.19+.054*sin(j+i)
            b.box(5.036,y*1.4-.445+j*.074,.452+h/2,.038,.062,h,COVERS[(i+j)%6])

    def at_wall(x,y,z):
        return x+(.2 if x>0 else -.2),y,z
    b.v[start:]=[at_wall(*v) for v in b.v[start:]]
    b.fixtures[lamp:]=[(m,*at_wall(x,y,z)) for m,x,y,z in b.fixtures[lamp:]]

def podium(b):
    # 讲台适当向学生区前移并加宽，讲桌与黑板间留足约 0.85 m 教师站立与板书空间
    b.box(-4.36,0,.064,1.88,3.96,.128,WOOD)
    b.box(-4.36,0,.136,1.88,3.96,.016,'Stone.Marble')
    b.box(-3.43,0,.129,.02,3.964,.042,'Gold.Bronze')
    b.box(-3.84,0,.573,.615,1.667,.858,STEEL)
    b.box(-3.521,0,.596,.03,1.51,.708,'Metal.White')
    for y in (-.735,.735):
        b.box(-3.489,y,.596,.041,.048,.708,STEEL)
    # 斜面朝教师，屏嵌入台面。
    def lid(x,y,w,d,z,h,m):
        p=[(u,v,z+.19*(u+3.83)) for u,v in rect(x,y,w,d)]
        b.loft(p,[(u,v,k+h) for u,v,k in p],m)
    lid(-3.83,0,.765,1.808,1.012,.084,WHITE)
    lid(-3.83,-.223,.476,.814,1.097,.015,INK)
    lid(-3.83,-.223,.419,.729,1.113,.005,'Glass.Recess')
    for i in range(6):
        b.box(-3.499,0,.74-i*.042,.025,.69,.018,STEEL)

def overhead(b,ceiling):
    for x in (-2.4,2.384):
        b.box(x,0,ceiling-.109,.22,W,.219,'Wall.SchoolLime')
    for x,y,z in LIGHTS:
        for s in (-1,1):
            b.box(x+s*.48,y,(ceiling+z)/2,.015,.015,ceiling-z,STEEL)
            b.box(x,y+s*.042,z,1.19,.048,.037,'Light.Room')
        b.box(x,y,z+.054,1.24,.162,.072,WHITE)
    for x in (-2.47,.314,2.974):
        for y in (-1.51,1.51):
            b.cyl(x,y,(ceiling+3)/2,.018,ceiling-3,STEEL,6)
            b.cyl(x,y,3,.132,.113,WHITE,12,.096)
            b.cyl(x,y,2.928,.071,.051,STEEL,8)
            for j in range(3):
                a=j*2*pi/3+y+.157*x
                b.box(x+.405*cos(a),y+.405*sin(a),2.992,.619,.121,.018,STEEL,a)

def pile(b,x,y,z,n,k):
    for j in range(n):
        a=.052*sin(j+k)
        b.box(x,y,z+.013,.245,.172,.026,'Tile.Ivory',a)
        b.box(x,y,z+.029,.252,.181,.008,COVERS[(k+j)%6],a)
        z+=.033

def furniture(b):
    # 单桌钢制 T 形底架、抽屉槽、桦木面板，单椅有独立座背和可调立柱。
    for i,x in enumerate(ROWS):
        for k,y in enumerate(PAIRS):
            for s in (-1,1):
                u=y+s*.306
                b.box(x,u,.744,.432,.582,.044,WOOD)
                b.box(x-.032,u,.645,.318,.506,.144,STEEL)
                b.box(x+.13,u,.645,.013,.452,.095,INK)
                for t in (-.234,.234):
                    b.box(x,u+t,.315,.048,.036,.592,STEEL)
                    b.box(x,u+t,.026,.376,.044,.052,INK)
                a=x+.419
                b.box(a,u,.439,.35,.382,.042,WOOD)
                b.box(a,u,.224,.066,.06,.412,STEEL)
                b.box(a,u,.036,.063,.37,.047,STEEL)
                for t in (-.161,.161):
                    b.box(a,u+t,.023,.329,.034,.039,INK)
                b.box(a+.154,u,.573,.036,.061,.318,STEEL)
                b.box(a+.174,u,.743,.042,.399,.17,WOOD)
                if (i+k+s)%3==0:
                    pile(b,x-.041,u+.12*s,.767,2,i+k)

@lru_cache(None)
def kit_room(ceiling):
    b=Mesh()
    # 上层结构板沿用翼楼。饰面压在结构板上 4 mm，灰缝低 2 mm。
    b.flat(rect(0,0,D,W),.002,'Paving.Joint')
    def cuts(length):
        # 对称裁边。让边砖大于半砖，整砖节距 600 mm，缝 4 mm。
        n=int(length/.6)-1
        return [-length/2]+[(i-n/2)*.6 for i in range(n+1)]+[length/2]
    xs,ys=cuts(D),cuts(W)
    for x,u in zip(xs,xs[1:]):
        for y,v in zip(ys,ys[1:]):
            b.flat(rect((x+u)/2,(y+v)/2,u-x-.004,v-y-.004),.004,'Tile.Ivory')
    for s in (-1,1):
        b.box(s*(D/2+.098),0,ceiling/2,.196,W,ceiling,'Wall.SchoolLime')
        b.box(s*(D/2-.018),0,.077,.036,W,.154,'Stone.Slate')
        b.box(s*(D/2-.02),0,.81,.04,W,1.266,'Tile.SchoolWhite')
        b.box(0,s*4.055,3.429,D,.042,.043,STEEL)
        for x in (-4.94,0,4.94):
            b.box(x,s*4.055,(3.429+ceiling)/2,.024,.024,ceiling-3.429,STEEL)
    b.box(0,-4.17,.076,D,.08,.149,'Stone.Slate')
    for x,w in ((-4.77,.96),(-.69,.91),(.98,.81),(2.19,.77),(4.99,.90)):
        curtain(b,x,-4.05,w)
    for x in (-2.59,.57,3.55):
        curtain(b,x,4.05,.47)
    boards(b)
    start=len(b.v)
    podium(b)
    b.v[start:]=[(x-.2,y,z) for x,y,z in b.v[start:]]
    overhead(b,ceiling)
    furniture(b)
    return b.data('教学 · 共享课室 8排32组64座与讲台灯扇')

@lru_cache(None)
def study_materials():
    """样板间附加书立、竖排教材、练习册、保温杯。独立于标准教室模板。"""
    b=Mesh()
    for i,x in enumerate(ROWS):
        for k,y in enumerate(PAIRS):
            for s in (-1,1):
                u=y+s*.306
                pick=i+2*k+(s+1)//2
                if (i+k+s)%3:
                    pile(b,x-.041,u+.12*s,.767,3+pick%5,pick)
                b.box(x+.046,u-.119*s,.772,.246,.187,.01,'Tile.SchoolWhite',.12*sin(pick))
                b.box(x+.048,u-.096*s,.784,.151,.013,.013,COVERS[pick%6],.31)
                if pick%2:
                    b.box(x-.152,u-.116*s,.777,.125,.217,.021,INK)
                    for j in range(5):
                        h=.195+.058*sin(j+pick)
                        a=u-.116*s+.036*(j-2)
                        b.box(x-.148,a,.788+h/2,.127,.033,h,COVERS[(pick+j)%6])
                        b.box(x-.081,a,.822,.008,.024,.027,WHITE)
                elif pick%4==0:
                    b.cyl(x-.135,u-.193*s,.875,.044,.217,COVERS[pick%6],8)
                    b.cyl(x-.135,u-.193*s,.998,.037,.031,STEEL,8)
    return b.data('教学 · 样板课室书立教材与水杯')

# 北侧门窗在局部 y=W/2。样板门绕边铰向北廊开启 90 度。
WALLS=tuple(zip([-D/2]+[x+w/2 for x,w in DOORS],[x-w/2 for x,w in DOORS]+[D/2]))
@lru_cache(None)
def hall_side(ceiling,opened):
    b=Mesh()
    for a,c in WALLS:
        x=(a+c)/2
        if c-a<2:
            b.box(x,4.17,ceiling/2,c-a,.24,ceiling,'Wall.Ivory')
        else:
            b.box(x,4.17,.511,c-a,.24,1.022,'Tile.SchoolWhite')
            b.box(x,4.17,(ceiling+2.93)/2,c-a,.24,ceiling-2.93,'Wall.Ivory')
            for u in (a+.148,x,c-.148):
                b.box(u,4.17,1.976,.296,.24,1.908,'Wall.Ivory')
            for u in ((a+x)/2+.074,(c+x)/2-.074):
                sash(b,u,4.177,1.022,(c-a)*.5-.444,1.908,4,'Glass.Study')
        b.box(x,4.042,.075,c-a,.034,.15,'Stone.Slate')
    for i,(x,w) in enumerate(DOORS):
        s=1 if not i else -1
        b.box(x,4.17,(ceiling+2.72)*.5,w,.24,ceiling-2.72,'Wall.Ivory')
        for a in (-1,1):
            b.box(x+a*(w-.072)*.5,4.17,1.36,.072,.285,2.72,'Red.Wine')
        b.box(x,4.172,2.53,w-.143,.048,.357,'Glass.Span')
        b.box(x,4.237,2.354,w,.286,.105,'Red.Wine')
        # 开启态与闭合态共用扇芯，视窗处留真洞。
        leaf=w-.15
        pivot=x-s*(w-.144)/2
        for h in (.25,1.13,2.069):
            b.cyl(pivot,4.283,h,.023,.138,STEEL,8)
        k=len(b.v)
        for lo,hi in ((0,leaf-.37),(leaf-.16,leaf)):
            b.box((lo+hi)/2,0,1.15,hi-lo,.068,2.286,'Door.Chestnut')
        u=leaf-.265
        for lo,hi in ((.007,1.18),(2.06,2.293)):
            b.box(u,0,(lo+hi)/2,.21,.068,hi-lo,'Door.Chestnut')
        b.box(u,0,1.62,.21,.021,.88,'Glass.School')
        for a in (-1,1):
            b.box(u+a*.101,0,1.62,.018,.078,.903,INK)
            b.box(u,0,1.62+a*.44,.201,.078,.018,INK)
            b.box(leaf-.09,a*.042,1.026,.067,.026,.214,STEEL)
            b.box(leaf-.09,a*.074,1.061,.033,.058,.034,STEEL)
            b.box(leaf-.147,a*.106,1.061,.149,.03,.033,STEEL)
        # 局部正向保持右手系，避免反转法线。
        b.v[k:]=[(pivot-v,4.283+u,h) if opened else
                 (pivot+s*u,4.283+s*v,h) for u,v,h in b.v[k:]]
        b.box(x,4.322,3.022,.69,.071,.239,'Sign.Navy')
        for k in range(4):
            b.box(x-.21+k*.134,4.364,3.022,.066,.022,.123,WHITE)
    b.v=[(x,y+W/2-4.05,z) for x,y,z in b.v]
    return b.data('教学 · 北廊窗与单扇平开门'+('开启' if opened else '闭合'))

def install(title,x,v,z,ceiling,opened):
    x,y=x+CX,v+CY
    place(kit_room(ceiling),title+' · 标准课室',x,y,z)
    place(hall_side(ceiling,opened),title+' · 前后门',x,y,z)
    north=y+W/2
    if not opened:
        nav.block(title+'闭门',x,north+.2,D,.44,z,z+ceiling)
        return
    place(study_materials(),title+' · 课本',x,y,z)
    lettering('学习园地',x+5.326,y,z+2.443,1.88,.181,.013,mat=WHITE,angle=-pi/2)
    nav.upper_deck(title,'classroom',rect(x,y,D,W),z)
    for a,c in WALLS:
        nav.block(title+'北窗与门扇',x+(a+c)/2,north+.178,c-a,.473,z,z+ceiling)
    for s in (-1,1):
        nav.block(title+'板墙',x+s*5.416,y,.432,W,z,z+ceiling)
    nav.block(title+'外窗',x,y-W/2-.012,D,.255,z,z+ceiling)
    lo,hi=ROWS[0]-.216,ROWS[-1]+.614
    for u in PAIRS:
        nav.block(title+'课桌椅',x+(lo+hi)/2,y+u,hi-lo,1.196,z,z+1.17)
    nav.block(title+'讲桌',x-4.03,y,.777,1.829,z,z+1.251)
    nav.upper_deck(title+'讲台','podium',rect(x-4.56,y,1.88,3.96),z+.144)
    for i,(dx,w) in enumerate(DOORS):
        hinge=dx+(-1 if not i else 1)*(w-.144)/2
        nav.block(title+'开启门扇',x+hinge,north+.233+(w-.15)/2,.074,w-.15,z,z+2.293)
        nav.opening(title+('前门' if not i else '后门'),(x+dx-w/2+.072,north+.12),
                    (x+dx+w/2-.072,north+.12),z,2.301)
    nav.info.setdefault('classrooms',[]).append(dict(name=title,center=nav.xyz((x,y,z)),
        doors=[nav.xyz((x+u,north+.12,z)) for u,w in DOORS],seats=64))
    paths={}
    for lane,tag in ((0,'中'),(-2.07,'窗侧'),(2.07,'廊侧')):
        # 讲桌与第一排之间净宽 0.7455 m，避开旧路径穿过讲桌的直段。
        approach=[(x+FRONT,v+HALL),(x+FRONT,y+2.07)]
        if lane<2:approach.extend([(x-3.27,y+1.58),(x-3.27,y+lane)])
        paths[title+'前门经'+tag+'过道出后门']=approach+[(x+REAR,y+lane),(x+REAR,v+HALL)]
    paths[title+'登讲台']=[(x+FRONT,v+HALL),(x+FRONT,y+2.07),(x-4.78,y+1.45),(x-4.78,y)]
    nav.upper_routes(paths,z)

# 近广场塔楼腾空作卫生间。局部 y 仍以教学翼中线为零，楼梯侧接北廊。
STALLS=(.78,2.02,3.26)
WC_Y=2.82

@lru_cache(None)
def facilities():
    from dorm_room import squat_pan
    b=Mesh()
    b.box(0,.43,-.112,8.80,12.1,.224,'Wall.Ivory')
    b.flat(rect(0,.39,8.22,11.96),.004,'Tile.Ivory')
    b.box(0,-1.08,1.844,.18,7.96,3.688,'Tile.SchoolWhite')
    b.box(0,-5.025,.86,7.91,.16,1.72,'Tile.SchoolWhite')
    b.box(0,-5.025,2.697,7.91,.112,1.954,'Glass.Study')
    for i in range(-6,7):
        b.flat(rect(i*.6,-1.01,.005,7.8),.006,'Paving.Joint')
        b.flat(rect(0,-1.01+i*.6,7.81,.005),.006,'Paving.Joint')
    for side in (-1,1):
        m='Sign.Navy' if side<0 else 'Red.Grille'
        for a,c in ((.09,1.29),(2.75,3.96)):
            b.box(side*(a+c)/2,WC_Y,1.84,c-a,.19,3.68,'Tile.SchoolWhite')
        b.box(side*2.02,WC_Y,3.09,1.46,.19,1.18,'Wall.Ivory')
        b.box(side*2.02,2.935,2.88,1.24,.082,.412,m)
        for x in (1.315,2.725):
            b.box(x*side,WC_Y,1.25,.05,.213,2.50,STEEL)
        b.box(side*2.02,WC_Y,2.46,1.45,.21,.08,STEEL)
        b.box(side*3.89,-1.07,1.843,.11,8.,3.686,'Tile.SchoolWhite')
        for y in (-2.0,1.44):
            b.box(side*2.,y,3.603,1.48,.145,.065,'Light.Room')
        # 隔间满深 2.2 m，三扇门分别内折靠边，保留各自门后的净落脚面。
        for x in (.16,1.4,2.64,3.88):
            b.box(x*side,-3.83,1.14,.068,2.22,2.28,'Stone.Pearl')
        for u in STALLS:
            x=side*u
            for k in (-1,1):
                b.box(x+k*.548,-2.74,1.154,.14,.098,2.308,'Metal.Aluminium')
            b.box(x,-2.74,2.278,1.24,.083,.094,STEEL)
            b.box(x+side*.495,-3.236,1.132,.043,.94,2.072,'Wall.Honey')
            b.box(x+side*.454,-3.58,1.006,.057,.16,.039,STEEL)
            b.box(x,-4.81,.988,.451,.197,.48,WHITE)
            b.cyl(x,-4.828,.439,.033,.845,STEEL,8)
            squat_pan(b,x,-4.24)
        # 镜前灯、托板、台下盆和墙出水嘴。
        b.box(side*.124,.48,1.672,.054,3.29,1.226,'Mirror.Silver')
        b.box(side*.178,.48,2.358,.147,3.27,.061,'Light.Room')
        b.box(side*.208,.48,1.019,.226,3.29,.04,STEEL)
        b.box(side*.39,.48,.784,.598,3.32,.121,'Stone.Marble')
        for y in (-.58,.48,1.54):
            b.box(side*.425,y,.848,.39,.66,.026,'Stone.Pearl')
            b.cyl(side*.423,y,.865,.031,.01,STEEL,10)
            b.box(side*.32,y,.967,.406,.04,.041,STEEL)
            b.box(side*.495,y,.932,.042,.042,.072,STEEL)
            b.cyl(side*.425,y,.46,.038,.571,STEEL,8)
    for y in (-1.,.04,1.08):
        b.box(-3.687,y,.745,.299,.406,.792,WHITE)
        b.box(-3.49,y,.484,.29,.41,.214,WHITE)
        b.box(-3.511,y,1.021,.045,.133,.168,STEEL)
        b.box(-3.542,y+.52,.936,.591,.05,1.174,'Stone.Pearl')
    return b.data('教学 · 旗侧男女卫生间与六隔间')

def washrooms(title,x,v,s,levels,h):
    for f,z in enumerate(levels,2):
        tag=title+str(f)+'层'
        place(facilities(),tag+' · 男女卫生间',x,v,z)
        def wall(name,dx,dy,w,d):
            nav.block(tag+name,x+dx,v+dy,w,d,z,z+h-.22)
        nav.upper_deck(tag+'卫生间及前厅','washroom',rect(x,v+.43,8.8,12.10),z)
        wall('梯塔端墙',-s*4.182,.41,.454,11.85)
        wall('梯塔内墙',s*4.182,-1.08,.454,7.98)
        wall('卫生间外窗',0,-5.17,8.81,.46)
        wall('卫生间北窗',0,6.078,8.80,.476)
        wall('卫生间中墙',0,-1.08,.18,7.96)
        wall('小便斗',-3.6,.04,.56,3.21)
        for side in (-1,1):
            label='男卫生间' if side<0 else '女卫生间'
            name=tag+label
            dx=side*2.02
            lettering(label,x+dx,v+2.994,z+2.88,.934,.24,.027,mat=WHITE,angle=pi)
            for a,c in ((.09,1.34),(2.70,3.96)):
                wall('卫生间门框',side*(a+c)/2,WC_Y,c-a,.214)
            wall('镜台',side*.39,.48,.61,3.33)
            wall('卫生间内衬',side*3.89,-1.07,.11,8.)
            nav.opening(name+'入口',(x+dx-.68,v+WC_Y),(x+dx+.68,v+WC_Y),z,2.42)
            lobby=(x+dx,v+4.44)
            entry=[(x+s*6.85+1.13,v+4.41),lobby,(x+dx,v-1.98)]
            nav.upper_routes({name:entry+[ (x+side*1.24,v-1.98),(x+side*1.24,v+.48)]},z)
            nav.teleport(name,(*lobby,z),(x+dx,v-2.42,z+1.43))
            for u in (.16,1.4,2.64,3.88):wall("隔间边板",side*u,-3.83,.068,2.22)
            for k,u in enumerate(STALLS,1):
                q=side*u
                stall=name+str(k)+'号隔间'
                for a in (-1,1):
                    wall('隔间门框',q+a*.548,-2.74,.14,.098)
                wall('隔间门扇',q+side*.488,-3.236,.073,.94)
                wall('蹲位与水箱',q,-4.395,.52,1.07)
                nav.opening(stall,(x+q-.45,v-2.74),(x+q+.45,v-2.74),z,2.23)
                nav.upper_routes({stall:[entry[-1],(x+q,v-1.98),(x+q,v-3.35)] if u!=2.02
                                  else [entry[-1],(x+q,v-3.35)]},z)
