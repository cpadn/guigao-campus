"""南苑食堂 17 组。西面以教学楼间视线为准，北面朝尚德园前球场。
沿用原有轴网和两座梯井。局部坐标 u 沿墙向右，v 内正外负，尺寸为米。
两张补图定开窗数、层间比例、挑檐与相邻关系，原图册 A26 复核细部。
"""
from math import radians
from kit import Mesh, material, lettering
from details import hip
from refectory import (_Face, _colonnade, F, WEST, NORTH, EAST, LIGHT, WHITE,
                       CEILING, FRAME, SLATE, STEEL, LAMP)
import navdata as nav

WALL='Wall.Nanyuan'
TRIM='Ref.Champagne'
WINE='Ref.Blade'
JADE='Ref.Patina'
RUBY='Tile.Clay.Cinnabar'
BLK='Metal.Iron'
SILL='Clay.Sill'
W=24.96   # 西墙自北角向南
N=24.12   # 北墙自东向西
TOP=10.15
BASE=4.07
Z0,Z1=5.72,8.88
X0,Y0=163.66,111.64

def palette():
    for spec in ((WALL,'cd9671',.74,0,46),(TRIM,'d5c5ae',.43,.24),
                 (WINE,'6e3047',.39,.38),('Ref.FinEdge','ad637b',.41,.36),
                 (JADE,'6c9e9a',.37,.32),('Ref.Seam','a1bfba',.35,.42),
                 (RUBY,'bc4634',.53,.06,38),('Ref.RoofEdge','943c32',.41,.29),
                 ('Ref.Ink','bf1520',.41,.20),('Ref.Oxide','5e4542',.45,.32)):
        material(*spec)

def west(b):
    return _Face(b,X0+.44,Y0,WEST)

def north(b):
    return _Face(b,X0+N,Y0-.44,NORTH)

def _pier(f,u,width,tag,depth=.86,notice=False):
    f.box(u,.045,(BASE+.345)*.5,width,depth,BASE-.345,WALL)
    f.box(u,.045,.2525,width+.022,depth+.024,.185,'Stone.Granite')
    f.box(u,.045,.348,width+.014,depth+.016,.048,SILL)
    nav.block(tag+'面砖柱',*f.xy(u,.045),width+.022,depth+.024,F,BASE,f.a)
    if notice:
        # 西门两根柱上的竖版红边公告牌。小字不可辨，仅表现版式。
        v=.045-depth/2
        f.box(u,v-.021,2.03,.95,.053,3.36,'Metal.Aluminium')
        f.box(u,v-.055,2.03,.897,.027,3.31,WHITE)
        for z,h in ((3.525,.296),(.619,.43)):
            f.box(u,v-.078,z,.902,.022,h,'Ref.Ink')
        for i in range(6):
            f.box(u+(i-2.5)*.131,v-.076,2.091,.009,.014,2.28,'Wall.Seam')
        for i in range(16):
            f.box(u,v-.077,1.01+i*.143,.726,.009,.008,'Wall.Seam')
        for j in range(5):
            f.box(u+(j-2)*.13,v-.096,3.528,.075,.012,.065,WHITE)

def _bay(f,tag,i,a,c):
    # 明确登记柱间实开口。外圈灯具不与入厅净空重合。
    f.opening(tag+'柱间'+str(i),(a+c)/2,0,c-a,BASE-F)
    f.box((a+c)/2,.98,4.198,1.26,.247,.092,'Metal.White')
    f.box((a+c)/2,.98,4.146,1.135,.173,.023,LAMP)
    f.box((a+c)/2,2.72,4.123,.279,4.68,.25,CEILING)

def _bands(f,a,c,sill,head):
    # 砖腰、压顶和微挑的瓷质滴水，不跨过连续转角重复铺面。
    u=(a+c)*.5
    w=c-a
    f.box(u,-.11,(BASE+sill)/2,w,.66,sill-BASE,WALL)
    f.box(u,-.11,(head+TOP)/2,w,.66,TOP-head,WALL)
    f.box(u,-.11,TOP+.027,w,.714,.054,TRIM)
    f.box(u,-.05,BASE-.064,w,.84,.128,TRIM)
    f.box(u,-.481,BASE-.028,w,.032,.044,SILL)
    f.box(u,.16,BASE-.133,w,.057,.018,BLK)

def _sign(f,u,span):
    # 行楷转实体，标记沿墙局部法线外移。图版未提供小牌文字。
    lettering('南苑食堂',*f.xy(u,-.539),4.864,span,.985,.119,'Ref.Ink',
              spacing=2.35,angle=f.a)
    edge=u+span*.5+.63
    f.b.tube((*f.xy(edge,-.442),4.67),(*f.xy(edge,-.518),4.67),.189,'Metal.Teal',24)
    f.b.tube((*f.xy(edge,-.52),4.67),(*f.xy(edge,-.533),4.67),.092,WHITE,18)
    f.box(edge+1.072,-.486,4.685,1.615,.092,.30,'Metal.Aluminium')
    for j in range(2):
        f.box(edge+1.061,-.54,4.618+j*.114,1.45-.19*j,.022,.052,'Metal.Blue')

def _sash(f,u,j):
    """三节窄窗，黑色铝合金四边框、中梃及向外开启的上悬扇。"""
    width=.966
    h=Z1-Z0
    z=(Z1+Z0)/2
    y=-.246
    for side in (-1,1):
        f.box(u+side*(width/2-.031),y,z,.062,.129,h,BLK)
        f.box(u+side*(width/2-.074),y-.032,z,.024,.068,h-.115,FRAME)
    levels=(Z0+.032,Z0+1.137,Z0+2.176,Z1-.032)
    for level in levels:
        f.box(u,y-.008,level,width-.116,.126,.064,BLK)
    for k,(lo,hi) in enumerate(zip(levels,levels[1:])):
        v=(lo+hi)/2
        m=('Glass.Study','Glass.Study','Glass.Recess','Glass.Shade','Glass.Study',
           'Glass.Shade','Glass.Recess','Glass.Study','Glass.Shade','Glass.Window')[j]
        if k==2: m='Glass.Shade'
        elif k==0 and j in (0,1,2,9):m='Glass.Window'
        if k==1 and j in (4,7):
            def pt3(dx,y,z):return (*f.xy(u+dx,y),z)
            t=hi-.032
            bottom=lo+.057
            outer=y-.185
            f.b.loft([pt3(x,depth,z0) for x,depth,z0 in
                      ((-.409,outer,bottom),(.409,outer,bottom),(.409,y,t),(-.409,y,t))],
                     [pt3(x,depth+.024,z0) for x,depth,z0 in
                      ((-.409,outer,bottom),(.409,outer,bottom),(.409,y,t),(-.409,y,t))],m)
            for s in (-1,1):
                f.b.tube(pt3(.41*s,outer,bottom),pt3(.41*s,y,t),.027,BLK,6)
            f.box(u,outer,bottom,.855,.083,.054,BLK)
        else:
            f.box(u,y+.028,v,.849,.041,hi-lo-.044,m)
    f.box(u,-.151,Z0-.032,width+.09,.714,.069,SILL)
    f.box(u,-.478,Z0-.079,width+.099,.076,.035,FRAME)
    f.box(u,-.361,Z1-.024,width,.128,.048,BLK)

def _west_face():
    b=Mesh()
    f=west(b)
    _bands(f,0,W,Z0,Z1)
    # 首扇与末扇按图一留不等宽端墙。十扇窗的实际洞口贯通砖墙。
    centres=[1.924+2.396*j for j in range(10)]
    left=0.
    for r in centres:
        right=r-.483
        f.box((left+right)/2,-.11,(Z0+Z1)*.5,right-left,.66,Z1-Z0,WALL)
        left=r+.483
    f.box((W+left)/2,-.11,(Z0+Z1)/2,W-left,.66,Z1-Z0,WALL)
    nav.block('南苑西门十窗外墙',*f.xy(W/2,-.11),W,.66,BASE-.13,TOP,f.a)
    # 共享转角柱。与西北入口及厅内通道错位。
    posts=[(.612,1.224),(4.00,1.18),(10.94,1.235),(18.09,1.24),(24.5,.92)]
    for i,(u,w) in enumerate(posts):
        _pier(f,u,w,'南苑西门',.886,i in (1,3))
        if i:
            a,l=posts[i-1]
            _bay(f,'南苑西门',i,a+l*.5,u-w*.5)
    _sign(f,11.77,8.34)
    # 台阶边线嵌入既有门廊台基，避免在三维漫游中制造额外门槛。
    for u in (2.67,7.25,14.48,21.1):
        f.box(u,-.642,.1615,2.86,.036,.004,'Stone.Granite')
    b.link('南苑 · 西门砖墙与架空门廊')
    for i,u in enumerate(centres):
        win=Mesh()
        _sash(west(win),u,i)
        win.link(f'南苑 · 西窗 {i+1:02d}'+(' · 上悬开启' if i in (4,7) else ''))

def _north_face():
    b=Mesh()
    f=north(b)
    lo,hi=5.50,8.972
    end=N-.66
    _bands(f,0,end,lo,hi)
    for u,w in ((.46,.92),(end-.23,.46)):
        f.box(u,-.11,(lo+hi)*.5,w,.66,hi-lo,WALL)
    nav.block('南苑北门外格栅',*f.xy(end/2,-.11),end,.66,BASE-.13,TOP,f.a)
    posts=[(.53,1.06),(7.12,1.21),(13.72,1.21),(20.31,1.21)]
    for i,(u,w) in enumerate(posts):
        _pier(f,u,w,'南苑北门',.864)
        nxt=posts[i+1][0]-posts[i+1][1]/2 if i<3 else N-.953
        _bay(f,'南苑北门',i+1,u+w/2,nxt)
    _sign(f,12.14,8.08)
    b.link('南苑 · 北门面砖及柱列')
    # 内侧通透。以独立铝片、内压条和横向龙骨形成遮阳层，保留外廊。
    b=Mesh()
    f=north(b)
    start,stop=.92,end-.46
    w=stop-start
    mid=(start+stop)/2
    for z in (lo+.052,hi-.052,(lo+hi)/2):
        f.box(mid,-.139,z,w,.104,.089,'Ref.Oxide')
    f.box(mid,-.377,hi+.048,w+.114,.341,.094,'Metal.Aluminium')
    f.box(mid,-.373,lo+.008,w+.018,.28,.051,SILL)
    for i in range(116):
        u=start+(i+.5)*w/116
        b.box(*f.xy(u,-.313),(hi+lo)/2,.067,.233,hi-lo-.04,WINE,f.a+radians(-11))
        b.box(*f.xy(u-.021,-.423),(hi+lo)/2,.064,.021,hi-lo-.054,'Ref.FinEdge',f.a+radians(-11))
    # 遮阳片上口的内挡板挡住吊灯直射，下部保持通风。
    for i in range(8):
        f.box(mid,.164,7.634+.168*i,w,.151,.114,'Ref.Oxide')
    for i in range(7):
        f.box(start+i*w/6,.005,(lo+hi)*.5,.079,.21,hi-lo,'Ref.Oxide')
    # 低护墙与不锈钢扶手在格栅后。
    f.box(mid,.045,5.447,w,.178,.132,SILL)
    f.box(mid,.097,5.876,w,.072,.061,STEEL)
    for i in range(19):
        f.box(start+i*w/18,.097,5.667,.039,.073,.431,STEEL)
    # C005 酒红片后有黑框内窗，四组之间用白墙垛收口。
    for j in range(4):
        u=start+(j+.5)*w/4
        span=w/4-.52
        f.box(u,.329,7.233,span,.071,3.472,'Glass.Hall')
        for k in range(5):
            f.box(u+span*(k/4-.5),.349,7.233,.069,.124,3.472,BLK)
        for z in (lo,6.17,8.24,hi):
            f.box(u,.349,z,span,.124,.061,BLK)
    for j in range(5):
        f.box(start+j*w/4,.38,7.233,.52,.26,3.472,WHITE)
    b.link('南苑 · 北门 116 片酒红遮阳百叶与四组内窗')


def _stairs():
    # 南苑西梯。西边开口通向原有的西侧入口，二层以上以白竖向构件连续收边。
    b=Mesh()
    f=_Face(b,164.10,86.68,WEST)
    # V19/V06 西南连续大窗、两处小挑棚。V07 靠北的西梯保留白竖片。
    edges=(47.6,50.86,54.01,58.51,61.52,64.34,67.28,70.17,73.06,77.49,82.08,86.68)
    for i,(l,r) in enumerate(zip(edges,edges[1:])):
        u=86.68-(l+r)/2
        w=r-l-.62
        for base in (F,4.64):
            opening=base==F and i in (2,8,9,10)
            if opening:
                _bay(f,'南苑西南门',i,86.68-r+.31,86.68-l-.31)
                continue
            if base>F or i!=0:
                f.box(u,-.18,base+.326,w,.43,.652,WALL)
                f.box(u,-.24,base+.653,w,.51,.086,TRIM)
            f.box(u,-.2,base+3.986,w,.47,.287,TRIM)
            if i>=8:
                for k in range(10):
                    f.box(u+(k-4.5)*w/10,-.237,base+2.242,.105,.216,3.19,'Metal.White')
                nav.block('南苑西梯白栅',*f.xy(u,-.18),w,.43,base,base+4.09,f.a)
                continue
            if base==F and i==0:
                # 小雨棚下封闭玻璃门，不开放后厨。
                f.box(u,-.24,1.986,w,.079,3.622,'Glass.Hall')
                f.box(u,-.302,1.986,.065,.134,3.622,BLK)
                f.box(u,-.324,3.11,w,.122,.058,BLK)
                for s in (-1,1):
                    f.box(u+s*.116,-.37,1.36,.039,.079,.567,STEEL)
                nav.block('南苑西南小门',*f.xy(u,-.18),w,.43,F,4.25,f.a)
                continue
            f.box(u,-.152,base+2.242,w,.075,3.187,'Glass.Hall' if base==F else 'Glass.Study')
            if base>F:
                for k in range(25):
                    f.box(u,-.12,base+.734+.123*k,w-.071,.062,.043,'Metal.Zinc')
            for j in range(4):
                f.box(u+(j/3-.5)*w,-.214,base+2.242,.051,.103,3.19,BLK)
            for z in (.677,3.12,3.832):
                f.box(u,-.214,base+z,w,.095,.055,BLK)
            nav.block('南苑西大窗',*f.xy(u,-.18),w,.43,base,base+4.09,f.a)
        if i in (0,2):
            f.box(u,-1.25,3.55,w+.37,2.14,.17,WALL)
            f.box(u,-1.25,3.667,w+.43,2.2,.071,TRIM)
            for s in (-1,1):
                b.beam((*f.xy(u+s*w*.35,-.4),3.02),(*f.xy(u+s*w*.35,-1.82),3.46),.06,.08,STEEL)
    for z in (1.05,1.86,2.67,5.84):
        f.box(13.62,-.588,z,.785,.402,.612,'Metal.White')
        for j in range(8):
            f.box(13.62,-.797,z-.213+j*.061,.679,.033,.02,'Metal.Zinc')
    nav.block('南苑西窗外机',163.50,73.06,.44,.81,.7,3.04)
    for u in (1.52,4.12,8.71,12.57):
        nav.block('南苑西梯门侧白栅',*f.xy(u+.42,-.28),.93,.188,F,4.06,f.a)
        for k in range(4):
            f.box(u+.28*k,-.28,2.174,.088,.186,3.742,'Metal.White')
    for y in edges:
        u=86.68-y
        f.solid('南苑西窗柱',u,0,.62,.82,F,9.67,WALL)
        f.box(u,0,.35,.69,.87,.38,SLATE)
        f.box(u,-.42,6.58,.091,.071,3.98,TRIM)
    f.box(19.54,.01,4.456,39.08,.768,.376,WALL)
    f.box(19.54,.01,9.27,39.08,.768,.83,WALL)
    f.box(19.54,-.42,8.888,39.08,.125,.117,LIGHT)
    f.box(19.54,-.51,9.568,39.08,.75,.181,LIGHT)
    b.link('南苑 · 西南两层大开间窗与双小雨棚')
    b=Mesh()
    # 北侧梯间向东延展。浅绿斜棚由外墙、白柱和三角托架共同支承。
    f=_Face(b,206.5,111.2,NORTH)
    length=206.5-187.78
    cuts=(0.,5.23,11.946,length)
    for j,(l,r) in enumerate(zip(cuts,cuts[1:])):
        mid=(l+r)*.5
        if j:
            low=F
            f.box(mid,-.153,.35,r-l,.47,.38,SLATE)
            nav.block('南苑北梯白色竖栅',*f.xy(mid,-.204),r-l,.338,F,9.68,f.a)
        else:
            low=BASE
            f.box(mid,0,4.583,r-l,.734,1.026,WALL)
            _bay(f,'南苑东北侧廊',1,.465,4.77)
            nav.block('南苑东北廊二层护栏',*f.xy(mid),r-l,.734,BASE,9.68,f.a)
        n=round((r-l-.78)/.472)
        for k in range(n):
            u=l+.39+(k+.5)*(r-l-.78)/n
            z0=.504 if j else 5.082
            f.box(u,-.314,(z0+5.94)/2,.135,.207,5.94-z0,'Metal.White')
        for z in (4.593,5.89):
            f.box(mid,-.182,z,r-l,.375,.173,WHITE)
        f.box(mid,.087,7.84,r-l,.41,3.683,WALL)
        f.box(mid,-.252,5.97,r-l,.33,.146,TRIM)
        f.box(mid,-.253,8.96,r-l,.367,.174,TRIM)
    for j,u in enumerate(cuts[:-1]):
        f.solid('南苑北梯边柱',u,0,.815,.825,F,9.685,WALL)
        f.box(u,-.011,4.59,.853,.843,.284,WHITE)
        f.box(u,0,.324,.849,.873,.328,SLATE)
        f.box(u,-.441,7.336,.138,.156,2.842,'Metal.White')
    # 北梯尽头与格栅的衔接墩，底层缩入大柱内。
    f.box(length-.41,.045,3.041,.817,.86,5.761,WALL)
    nav.block('南苑北梯转角墩',*f.xy(length-.41,.045),.82,.857,F,5.93,f.a)
    f.box(length-.41,.003,.345,.872,.972,.37,SLATE)
    f.box(length-.41,-.064,6.022,.94,1.14,.211,TRIM)
    # 东北角首层外廊开口上方的金属雨棚底板与悬臂锚点。
    f.box(length/2,-.033,9.721,length,.829,.127,TRIM)
    for u in (1.08,4.87,9.36,14.11,18.24):
        f.box(u,-.41,7.29,.21,.24,.168,'Metal.White')
    b.link('南苑 · 北梯透空白栅与转角墩')
    b=Mesh()
    f=_Face(b,206.5,111.2,NORTH)
    def p(u,d):return (*f.xy(u,-d),9.206-.241*d)
    for u in (-.176,4.587,9.35,14.113,18.56):
        b.beam(p(u,.03),p(u,2.493),.092,.124,'Metal.White')
        b.beam((*f.xy(u,-.382),7.266),p(u,2.18),.064,.067,'Metal.White')
        f.box(u,-.313,7.745,.132,.168,1.944,'Metal.White')
    for d in (.13,1.29,2.439):
        b.beam(p(-.54,d),p(18.64,d),.085,.126,'Bridge.Curb')
    for i in range(24):
        a=-.54+i*.799
        b.beam(tuple(z+(.116 if j==2 else 0) for j,z in enumerate(p(a+.3995,-.015))),
               tuple(z+(.116 if j==2 else 0) for j,z in enumerate(p(a+.3995,2.592))),.798,.077,JADE)
        b.beam((*f.xy(a,.015),9.394),(*f.xy(a,-2.593),8.766),.046,.055,'Ref.Seam')
    f.box(9.055,-2.593,8.681,19.26,.104,.142,'Ref.Seam')
    b.link('南苑 · 北阶青碧色悬挑雨棚')
    b=Mesh()
    _colonnade(_Face(b,206.5,82.09,EAST),'南苑东廊',58.22,7,'rail')
    b.link('南苑 · 东廊栏板')

def rim(b,x0,y0,x1,y1,z0,z1,mat):
    # 退台的四边与高窗下口内缘对齐。
    for l,d,r,t in ((x0,y0,x1,89.01),(x0,109.37,x1,y1),
                    (x0,89.01,166.57,109.37),(200.53,89.01,x1,109.37)):
        b.box((l+r)/2,(d+t)/2,(z0+z1)/2,r-l,t-d,z1-z0,mat)


def _clerestory():
    # 连续高侧窗环绕四面，窗洞在每段收头处有完整的实墙和挑梁。
    b=Mesh()
    cx,cy=183.55,99.19
    w,d=34.29,20.69
    # 把高窗和原有天花之间的退台作为独立屋面封闭，保留排水收边。
    rim(b,164.1,86.25,206.5,111.2,9.67,9.77,'Stone.Pearl')
    rim(b,166.405,88.845,200.695,109.535,9.77,10.312,WALL)
    for x in (177.01,181.2,191.31):
        b.box(x,95.04,10.,.424,.424,2.59,CEILING)
        b.box(x,99.19,11.13,.424,20.43,.29,CEILING)
    for x in (173.62,180.75,188.16,196.23):
        for j in (7,8,9):
            y=55.02+j*5.11
            b.cyl(x,y,9.921,.015,2.707,STEEL,6)
    b.box(cx,cy,11.432,w,d,.314,LIGHT)
    for x,y,a,length,n in ((cx,cy+d/2,NORTH,w,9),(cx-w/2,cy,WEST,d,6),
                           (cx,cy-d/2,0,w,9),(cx+w/2,cy,EAST,d,6)):
        f=_Face(b,x,y,a)
        f.box(0,0,10.192,length,.336,.40,WALL)
        f.box(0,0,11.392,length,.378,.367,WALL)
        pitch=length/n
        for j in range(n):
            u=(j+.5-n/2)*pitch
            slot=pitch-.594
            f.box(u-pitch/2,0,10.795,.594,.327,.852,WALL)
            f.box(u-pitch/2,-.947,11.431,.186,2.116,.293,LIGHT)
            for k in range(4):
                f.box(u+(k-1.5)*slot/4,-.038,10.801,slot/4-.028,.053,.787,
                      'Glass.Hall')
            for k in range(5):
                f.box(u+(k-2)*slot/4,-.079,10.801,.04,.08,.834,BLK)
            for z in (10.414,11.178):
                f.box(u,-.093,z,slot,.085,.048,BLK)
            f.box(u,-.136,10.378,slot+.065,.159,.056,SILL)
    b.link('南苑 · 环厅 30 组高侧窗与承檐梁')

def _fascia(b,x,y,z,w,d,deep):
    for offset,bottom,top,m in ((.0,-.213,-.093,'Ref.RoofEdge'),
                                 (-.035,-.256,-.194,SLATE),
                                 (-.064,-.256-deep,-.246,LIGHT),
                                 (-.252,-.281-deep,-.256-deep,WHITE)):
        b.box(x,y,z+(top+bottom)/2,w+offset,d+offset,top-bottom,m)
    b.box(x,y,z-.257-deep,w-.135,d-.135,.044,TRIM)

def _roof():
    """下檐为截顶四坡，退台内设暗色通风带，第二重檐独立放坡到长正脊。"""
    b=Mesh()
    cx,cy=183.55,99.19
    w,d=41.92,25.67
    z=11.963
    _fascia(b,cx,cy,z,w,d,.248)
    hip(b,cx,cy,z,w,d,1.347,inset=5.20,mat=RUBY,ribs=.179,well=True)
    b.box(cx,cy,13.444,w-10.45,d-10.45,.784,'Ref.Oxide')
    for s in (-1,1):
        for high in (13.364,13.485,13.606):
            b.box(cx,cy+s*(d/2-5.18),high,w-10.35,.118,.055,'Red.Wine')
            b.box(cx+s*(w/2-5.18),cy,high,.118,d-10.35,.055,'Red.Wine')
        for i in range(8):
            b.box(cx+(i-3.5)*4.36,cy+s*(d/2-5.166),13.501,.164,.181,.464,LIGHT)
        for j in range(4):
            b.box(cx+s*(w/2-5.166),cy+(j-1.5)*4.884,13.501,.183,.164,.464,LIGHT)
    b.link('南苑 · 下重檐红瓦与层间通风带')
    b=Mesh()
    _fascia(b,cx,cy,13.978,w-8.136,d-8.136,.135)
    hip(b,cx,cy,13.978,w-8.136,d-8.136,1.866,mat=RUBY,ribs=.168,top=.22)
    # 北坡的两处窄排气帽，在上层瓦垄之间做压边和四面开口。
    for x in (cx-4.65,cx+6.87):
        y=cy+3.766
        b.box(x,y,14.929,.83,.698,.373,'Ref.RoofEdge')
        b.box(x,y,15.195,.743,.624,.643,WHITE)
        b.box(x,y,15.622,.718,.61,.243,FRAME)
        for i in (-1,1):
            for j in (-1,1):
                b.box(x+i*.325,y+j*.268,15.638,.088,.091,.26,WHITE)
        b.box(x,y,15.803,.913,.745,.104,TRIM)
        b.box(x,y,15.877,.946,.79,.065,'Ref.RoofEdge')
    b.link('南苑 · 上重檐红瓦与双通风帽')
    b=Mesh()
    _fascia(b,167.862,72.164,10.288,10.883,27.848,.194)
    hip(b,167.862,72.164,10.288,10.883,27.848,1.185,mat=RUBY,ribs=.187,top=.209)
    b.link('南苑 · 西梯厅低坡瓦檐')

def build():
    palette()
    _west_face()
    _north_face()
    _stairs()
    _clerestory()
    _roof()

    
def viewpoints():
    """保留原校园相机，并将独立的南苑相机写入工程。"""
    import bpy
    from mathutils import Vector
    from plan import S
    from compositions import NANYUAN
    s=bpy.context.scene
    album=bpy.data.collections.new('南苑与东苑 · 实景复核相机')
    s.collection.children.link(album)
    for name,(eye,target,lens,_,_) in NANYUAN.items():
        data=bpy.data.cameras.new(name)
        data.lens=lens
        data.sensor_width=36
        data.clip_start=.06
        data.clip_end=2000
        obj=bpy.data.objects.new(name,data)
        album.objects.link(obj)
        obj.location=Vector(eye)*S
        obj.rotation_euler=(Vector(target)*S-obj.location).to_track_quat('-Z','Y').to_euler()
        data.display_size=.34
    # 首次打开先看到东苑东立面，校园全景机位仍留在原场景中。
    s.camera=obj
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D': continue
            space=area.spaces.active
            space.clip_end=2500
            space.camera=obj
            space.overlay.show_overlays=False
            space.shading.color_type='MATERIAL'
            view=space.region_3d
            view.view_location=Vector(target)*S
            view.view_distance=(obj.location-view.view_location).length
            view.view_rotation=obj.rotation_euler.to_quaternion()
            view.view_perspective='CAMERA'
            view.view_camera_zoom=9
