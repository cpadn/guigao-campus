"""中轴广场。IMG_6715 石球、双环火炬与荷花冠，U26 圆坪及旗台。"""
from math import pi,sin,cos,hypot,atan2
from random import Random
from kit import Mesh,place,group,pt,ring,rect,material,rgb,lettering
from plan import arc,GATE_Y,GATE_EDGE,GATE_BACK,SHOULDER
from terrain import height_at
from gate import flying_flag,STONE,STONE_STOP,VIEWS as GATE_VIEWS
from details import lamp
from foliage import tree
import navdata as nav

BALL_Y=round(GATE_EDGE+.45,2)
BALL_X=tuple(range(-17,18,2))
BALL_RADIUS=.192                        # 最宽处是圆座，球体本身直径 370 mm
BED_Y=65.5
BED_RADIUS=13.27
PLINTH=1.053
FLAG_Y=119.8
VIEWS={
    **GATE_VIEWS,
    '19_题名石与雕塑':((-12.65,7.54,4.97),(0,43.4,2.57),29.7),
    '20_花坛雕塑':((-6.45,46.1,1.9),(0,BED_Y,4.02),41.4),
    '广场石球与双环':((-8.27,8.36,1.24),(1.7,36.4,2.56),19.8),
    '双环火炬荷花冠':((7.41,54.05,3.48),(0,BED_Y,4.59),37.2),
    '石球至中轴题名石':((0,5.9,3.98),(*STONE,2.54),27.5),
    '南门内路肩与石球':((-16,7,1.56),(0,15,.6),26.),
    '中轴双语铭牌':((-.9,46.2,3.65),(0,BED_Y,3.1),36.),
}
# 供 illumination.rigs 接入，沿用 Light.Wash 发光面。单位为八道底图米。
PLAZA_LIGHTS=tuple(((side*1.56,BED_Y+sgn*1.68,1.278),(side*1.03,BED_Y,4.27))
                   for sgn in (-1,1) for side in (-1,1))

def bollards():
    """6715 逐帧可见细灰岩球、截平球根和薄双阶圆座。中央和两侧均留穿行间隔。"""
    granite=material('Stone.Pepper','92989d',.36,.044,135)
    ramp=next(n for n in granite.node_tree.nodes if n.type=='VALTORGB')
    low,high=ramp.color_ramp.elements
    low.position=.372;low.color=rgb('29313b')
    high.position=.627;high.color=rgb('dde0dc')
    b=Mesh()
    b.cyl(0,0,.019,BALL_RADIUS,.038,'Stone.Slate',32)
    b.cyl(0,0,.042,BALL_RADIUS,.01,'Stone.Granite',32,.183)
    b.cyl(0,0,.054,.183,.014,'Stone.Pearl',32,.159)
    b.cyl(0,0,.082,.147,.052,'Stone.Pepper',32,.106)
    b.ball(0,0,.244,.185,'Stone.Pepper',28,16)
    data=b.data('广场 · 灰花岗岩阻车石球')
    for i,x in enumerate(BALL_X):
        z=height_at(x,BALL_Y)
        assert abs(z-SHOULDER)<1.e-5, '请先用 pave.py 更新南门路肩'
        place(data,'广场阻车石球',x,BALL_Y,z)
        nav.disk('广场阻车石球',x,BALL_Y,BALL_RADIUS,z,z+.429)
        if i:
            nav.opening('石球间通道 %02d'%i,(BALL_X[i-1]+BALL_RADIUS,BALL_Y),
                        (x-BALL_RADIUS,BALL_Y),height_at(x-1,BALL_Y),20.)
    nav.teleport('南门石球路肩',(0,BALL_Y,SHOULDER),(*STONE,2.1))

def paving():
    b=Mesh()
    rng=Random(862)
    # 石材有独立缝宽、错缝和每隔六米的深色导向带。保留车行道。
    # 石球排后缘已平顺退坡，两侧门前保留全宽平坡。车行道上不留底板或横向嵌条。
    north=133.2
    for x in (-27.,27.):
        b.flat(rect(x,(GATE_EDGE+GATE_BACK)/2,10.8,GATE_BACK-GATE_EDGE),.004,'Paving.Light')
    b.flat(rect(0,(GATE_BACK+north)/2,64.72,north-GATE_BACK),.002,'Paving.Joint')
    for row in range(round((north-GATE_BACK)/.8)):
        y=GATE_BACK+(row+.5)*.8
        for k in range(-27,27):
            x=(k+.5)*1.2
            m=rng.choices(['Paving.Light','Paving.Ground','Paving.Warm'],[12,6,1])[0]
            if k in (-26,-19,18,25):m='Stone.Pearl'
            b.flat(rect(x,y,1.182,.786),.006,m)
    for x in (-30.6,-22.2,-14.4,14.4,22.2,30.6):
        for dx,w,m in [(0,.31,'Stone.Granite'),(-.209,.057,'Paving.Edge'),(.209,.057,'Paving.Edge')]:
            b.flat(rect(x+dx,(GATE_BACK+north)/2,w,north-GATE_BACK-.08),.012,m)
    for i in range(1,9):
        y=10.3+i*15.0
        b.flat(rect(0,y,64.58,.141),.014,'Stone.Granite')
        for x in (-30.6,-22.2,-14.4,14.4,22.2,30.6):
            for k,m,z in [(1.18,'Stone.Slate',.016),(.99,'Paving.Edge',.018),(.57,'Stone.Granite',.02)]:
                b.flat(rect(x,y,k,k,pi/4 if k<.7 else 0),z,m)
    # 南门两侧横向步行广场
    for side in (-1,1):
        for y in (14.45,21.7,26.38):
            b.flat(rect(side*82.25,y,99.6,.36),.013,'Stone.Granite')
        for j in range(12):
            x=side*(34.7+8.6*j)
            b.flat(rect(x,20.55,.17,14.68),.009,'Stone.Pearl')
    # B025、112、187：浅灰圆坪与外围铺地齐平，盖住原方格导向带。
    material('Stone.Plaza','d6d7d4',.64,.02,86)
    edge=ring(0,BED_Y,BED_RADIUS,128)
    b.flat(edge,.022,'Stone.Pearl')
    nav.deck('德风广场花岗岩圆坪','ground',edge,.025)
    # 同心铺石，半缝内收，边界共用 128 等分。
    for i in range(16):
        r,R=BED_RADIUS*i/16+.005,BED_RADIUS*(i+1)/16-.005
        n=16 if i<3 else 32 if i<6 else 64 if i<11 else 128
        for j in range(n):
            a=j*2*pi/n+.004/R
            c=(j+1)*2*pi/n-.004/R
            b.flat([(d*cos(q),BED_Y+d*sin(q)) for d,q in ((r,a),(R,a),(R,c),(r,c))],
                   .025,'Stone.Plaza')
    b.link('礼仪广场 · 错缝花岗岩与放射嵌条')

def ribbon(b,path,paint,edge,trim=None):
    """沿 XZ 轮廓扫掠有厚度的弧面金属板。控制点含前后错位、半宽、半厚，折边随板转向。"""
    # 截面序为 x,z,y,w,d。负 Y 朝向南门。圆角边条与正背面共边，端部封口。
    curve=arc(path,.113)
    section=[(-.82,-.97),(-.60,-1),(.61,-1),(.84,-.97),(1,-.79),(1,.79),
             (.84,.97),(.61,1),(-.6,1),(-.82,.97),(-1,.79),(-1,-.79)]
    count=len(section)
    base=len(b.v)
    for i,(x,z,y,w,d) in enumerate(curve):
        a,c=curve[max(0,i-1)],curve[min(i+1,len(curve)-1)]
        dx,dz=c[0]-a[0],c[1]-a[1]
        step=w/hypot(dx,dz)
        b.v.extend((x+u*dz*step,y+v*d,z-u*dx*step) for u,v in section)
        if not i:continue
        for j in range(count):
            p=base+(i-1)*count+j
            q=p+1 if j+1<count else p+1-count
            m=edge if j in (4,10) else paint
            if trim and x>.71 and j in (0,9,10,11):m=trim
            b.face((p,q,q+count,p+count),m,True)
    b.face(tuple(range(base+count-1,base-1,-1)),edge)
    b.face(tuple(range(len(b.v)-count,len(b.v))),edge)

def crown(b):
    """前后两层卷边花冠，花口外翻，折脊尖端高低错开。"""
    for inner,n in ((False,7),(True,5)):
        for j in range(n):
            a=j*2*pi/n+(.17 if inner else -.39)
            u,v=cos(a),sin(a)
            height=1.56+.092*cos(a*3) if inner else 1.28+.128*sin(a*2+.27)
            start=len(b.v)
            for i in range(12):
                t=i/11
                r=(.105+.23*t+.245*t**3 if inner else .188+.369*t+.695*t**3)
                w=(.085+.24*sin(pi*t*.89)+.147*t)*(.61 if inner else 1.)
                z=6.01+height*(1-(1-t)**1.59)
                # 钢板沿瓣中线折起，两侧收窄；底端插入环带的颈部。
                for q,f in [(-1,1),(0,1),(1,1),(1,-1),(0,-1),(-1,-1)]:
                    d=r+.044*f+(.094-.182*abs(q))*t
                    b.v.append((d*u-w*q*v,d*v+w*q*u,z+(.10-.192*abs(q))*t**2))
                if not i:continue
                for k in range(6):
                    p=start+(i-1)*6+k
                    h=start+(i-1)*6+(k+1)%6
                    b.face((p,h,h+6,p+6),'Red.Rib' if k in (2,5) else 'Red.Ceremony',True)
            for ids in ((0,1,4,5),(1,2,3,4)):
                b.face(tuple(start+i for i in reversed(ids)),'Red.Rib')
                b.face(tuple(len(b.v)-6+i for i in ids),'Red.Ceremony')

def sculpture():
    b=Mesh()
    # 6715：主环从右下向左翻卷到花冠，白环从颈下穿入，右上留缺口；
    # 从南门可透过环腹看见远处楼廊。右侧窄金边及绿色回折面按斜视帧取色。
    ribbon(b,[(2.00,2.74,-.22,.037,.061),(1.45,2.16,-.29,.163,.20),
              (.74,1.82,-.31,.347,.316),(-.06,1.69,-.28,.495,.405),
              (-.96,1.91,-.22,.622,.456),(-1.64,2.55,-.147,.684,.49),
              (-1.945,3.36,-.095,.616,.421),(-1.89,4.16,-.039,.493,.369),
              (-1.53,4.91,.064,.364,.278),(-.90,5.48,.118,.283,.239),
              (-.39,5.949,.093,.252,.245),(-.19,6.38,.054,.255,.235),
              (-.24,6.83,.06,.105,.145)],'Red.Ceremony','Red.Rib')
    band_start=len(b.f)
    ribbon(b,[(.105,6.57,.162,.121,.109),(-.047,5.951,.159,.196,.167),
              (-.575,5.233,.137,.194,.154),(-1.077,4.62,.203,.207,.164),
              (-1.321,3.69,.297,.215,.168),(-1.066,2.66,.406,.24,.193),
              (-.705,1.82,.436,.293,.279),(.208,1.49,.388,.342,.318),
              (1.158,1.824,.277,.379,.315),(1.938,2.53,.157,.353,.268),
              (2.247,3.404,.024,.265,.216),(2.129,4.288,-.044,.213,.162),
              (1.818,4.897,-.133,.14,.117),(1.478,5.24,-.189,.029,.053)],
              'Metal.White','Metal.Aluminium','Gold.Star')
    ribbon(b,[(.813,1.286,.507,.054,.038),(1.561,1.692,.253,.139,.104),
              (2.192,2.36,.127,.169,.136),(2.538,3.233,.139,.114,.089),
              (2.426,3.996,.105,.025,.047)],'Lotus.Leaf','Lotus.Green')
    # B025、126：外翻侧边从下向上黄绿、翠绿、深蓝，内圈白面仍保留。
    for i in range(band_start,len(b.f)):
        face=b.f[i]
        x,y,z=(sum(b.v[k][j] for k in face)/len(face) for j in range(3))
        if x>1.0 and (b.mi[i]!=b.mat['Metal.White'] or y>.21):
            m='Metal.Blue' if z>3.65 else 'Lotus.Leaf' if z>2.36 else 'Gold.Star'
            b.mi[i]=b.mat.setdefault(m,len(b.mat))
    # 花萼下的白色焰芯在中间折回，保留尖端与环圈间的透空。
    ribbon(b,[(-1.117,4.594,.088,.039,.06),(-.684,4.909,.038,.13,.092),
              (-.182,5.486,.016,.147,.112),(.017,5.733,.026,.124,.109),
              (.258,5.406,.034,.117,.087),(.408,4.897,.043,.027,.046)],
              'Metal.White','Gold.Star')
    crown(b)
    b.link('中轴 · 红白双环火炬与荷花冠',0,BED_Y)

def inscription():
    """B126、187 中文与白衬边可辨。壮文有灯杆遮挡，沿用底稿，未据推译改字。"""
    material('Plaza.Enamel','164e89',.33,.12)
    angle=atan2((6.43-5.04)/2,PLINTH-.045)
    for title,font,h,t in [('Gukmaenh Gij Eiqsik Gaezcaemh Cunghvaz Minzcuz','arialbd.ttf',.228,.961),
                           ('铸牢中华民族共同体意识','simhei.ttf',.57,.437)]:
        # 共享同字的白色衬边网格，微错层避开同面闪烁。
        for i,(dx,du) in enumerate(((-.016,0),(.016,0),(0,-.017),(0,.017),(0,0))):
            d=.011+i*.003 if i<4 else .035
            y=BED_Y-6.43/2+(t+du)*sin(angle)-d*cos(angle)
            z=.045+(t+du)*cos(angle)+d*sin(angle)
            obj=lettering(title,dx,y,z,8.52,h,.021,'Metal.White' if i<4 else 'Plaza.Enamel',font,1.12)
            obj.rotation_euler.x=-angle

def plaza_center():
    b=Mesh()
    # B025 北侧为直壁，B187 仅南面斜切。东、北两处梯口均止于平台边。
    b.box(0,0,.031,12.05,6.54,.028,'Stone.Basalt')
    b.loft([pt(p,.045) for p in rect(0,0,11.96,6.43)],
           [pt(p,PLINTH) for p in rect(0,.3475,11.96,5.735)],'Stone.Slate')
    nav.deck('双环台座平台','landing',rect(0,BED_Y+.3475,11.96,5.735),PLINTH)
    nav.block('双环雕塑斜面',0,BED_Y-2.875,11.96,.73,0,PLINTH)
    # 平台仅从照片可见的两处台阶进出。
    nav.block('台座西缘',-5.98,BED_Y,.04,6.43,0,PLINTH)
    for side in (-1,1):
        nav.block('台座北缘',side*3.99,BED_Y+3.215,3.98,.04,0,PLINTH)
        nav.block('台座东缘',5.98,BED_Y+side*2.16,.04,2.11,0,PLINTH)
    for j in range(6):
        h=.025+(PLINTH-.025)*(j+1)/6
        off=(5.5-j)*.325
        for name,x,y,w,d in [('北',0,3.215+off,4,.325),('东',5.98+off,0,.325,2.21)]:
            b.box(x,y,(h+.02)/2,w,d,h-.02,'Stone.Granite')
            nav.deck('双环台座'+name+'阶%d'%(j+1),'step',rect(x,BED_Y+y,w,d),h)
    b.box(0,0,1.132,6.46,3.98,.158,'Stone.Pearl')
    b.box(0,0,1.226,6.49,4.01,.03,'Stone.Granite')
    nav.block('双环雕塑台座',0,BED_Y,6.49,4.01,1.05,1.28)
    # B187 东壁只能完整读出前四字。
    for i,ch in enumerate('中国荷城'):
        for depth,m in [(.025,'Metal.White'),(.05,'Stone.Charcoal')]:
            size=.459 if depth<.05 else .414
            lettering(ch,5.98+depth,BED_Y-2.77+.455*i,.52,size,.66 if depth<.05 else .605,
                      .042,m,'STXINGKA.TTF',angle=pi/2)
    for p,_ in PLAZA_LIGHTS:
        x,y,z=p
        b.cyl(x,y-BED_Y,z-.053,.144,.072,'Metal.Frame',16,.124)
        b.cyl(x,y-BED_Y,z-.014,.11,.021,'Light.Wash',16)
    b.link('德风广场 · 深灰斜面台座与北东踏步',0,BED_Y)
    inscription()
    sculpture()
    for side,name in [(-1,'西'),(1,'东')]:
        nav.routes({'德风圆坪绕双环'+name+'侧至旗台前':[(0,49),(0,60),(side*9,60),
                   (side*9,72),(0,76),(0,115)]})
    nav.routes({'双环北阶经平台至东阶':[(0,72),(0,BED_Y+2.6),(4.6,BED_Y+2.6),
                                     (4.6,BED_Y),(9,BED_Y)]})
    nav.block('红白双环火炬',0,BED_Y,5.32,2.75,1.147,7.76)
    nav.teleport('中轴广场',(-11.88,40.78,.006),(0,BED_Y,3.914))

def flagstage():
    y=FLAG_Y
    b=Mesh()
    for j in range(4):
        h=(j+1)*.184
        p=rect(0,y,9.4-j*.5,6.12-j*.53)
        b.prism(p,h-.184,h,'Stone.Granite' if j==0 else 'Stone.Marble' if j==3 else 'Stone.Pearl')
        nav.deck('旗台踏步 '+str(j+1),'step',p,h)
    rail_start=len(b.v)
    for sy in (-1,1):
        for side in (-1,1):
            for j in range(4):
                x=side*(1.27+j*.814)
                Y=y+sy*2.01
                b.box(x,Y,1.249,.179,.193,.917,'Stone.Marble')
                b.box(x,Y,1.668,.235,.234,.095,'Wall.Ivory')
                b.ball(x,Y,1.789,.093,'Stone.Marble',8,5,(1,1,1.355))
                if j==3:continue
                b.box(x+side*.409,Y,.993,.727,.132,.324,'Stone.Marble')
                b.box(x+side*.409,Y,1.487,.817,.165,.093,'Stone.Marble')
                b.beam((x,Y,1.126),(x+side*.811,Y,1.48),.088,.084,'Stone.Marble')
                b.beam((x,Y,1.48),(x+side*.811,Y,1.126),.088,.084,'Stone.Marble')
            b.beam((side*3.77,y+sy*2.04,1.201),(side*4.95,y+sy*2.04,.157),.24,.217,'Stone.Marble')
            b.beam((side*1.183,y+sy*2.014,1.013),(side*1.183,y+sy*3.26,.134),.211,.25,'Stone.Marble')
    for side in (-1,1):
        for z in (1.01,1.47):
            b.box(side*3.71,y,z,.14,4.07,.156,'Stone.Marble')
        for j in range(7):
            b.cyl(side*3.71,y+1.46-j*.487,1.25,.057,.44,'Stone.Marble',8)
    b.cyl(0,y,.927,.438,.246,'Stone.Basalt')
    b.cyl(0,y,1.12,.34,.199,'Metal.Zinc')
    b.tube((0,y,1.08),(0,y,23.15),.132,'Metal.Aluminium',16,.061)
    b.tube((-.139,y,2.09),(-.139,y,23.1),.012,'Metal.Zinc',5)
    b.ball(0,y,23.183,.139,'Gold.Letters',10,7)
    flying_flag(b,-.118,y,22.988,3.61,2.406,.2)
    b.v[rail_start:]=[(x,Y,z-.068) for x,Y,z in b.v[rail_start:]]
    b.link('升旗台 · 四级踏步汉白玉栏板')
    for side in (-1,1):
        nav.barrier('升旗台栏板',[(side*x,y+d) for x,d in [(1.183,-3.26),(1.183,-2.013),(3.71,-2.013),
                    (3.71,2.013),(1.183,2.013),(1.183,3.26)]],.112,.02,1.827)
        for d in (-2.04,2.04):
            nav.barrier('升旗台侧石',[(side*3.77,y+d),(side*4.95,y+d)],.124,.016,1.31)
        nav.opening('升旗台南口' if side<0 else '升旗台北口',(-1.07,y+side*2.01),(1.07,y+side*2.01),.736,20.)
    nav.disk('升旗台旗杆座',0,y,.443,.574,1.16)
    nav.disk('旗杆',0,y,.149,.6,23.21)

def culture_light(x,y):
    """精选13–15：方柱下部红黑浮雕，竖联、方灯箱和四面挑顶。"""
    b=Mesh()
    for z,w,h,m in [(.085,.81,.17,'Stone.Basalt'),(1.03,.68,1.78,'Red.Rib'),
                    (3.62,.486,3.42,'Red.Grille'),(5.56,.65,.53,'Red.Wine')]:
        b.box(0,0,z,w,w,h,m)
    for j in range(4):
        start=len(b.v)
        for z in (2.79,4.46):
            b.box(0,-.247,z,.397,.014,1.61,'Stone.Marble')
            for s in (-1,1):
                b.box(.168*s,-.256,z,.01,.007,1.50,'Red.Grille')
                b.box(0,-.256,z+.75*s,.34,.007,.012,'Red.Grille')
                for q in (-1,1):
                    b.box(.13*q,-.259,z+.711*s,.072,.009,.077,'Red.Grille')
                    b.box(.13*q,-.265,z+.711*s,.048,.006,.053,'Stone.Marble')
        b.box(0,-.33,5.56,.548,.02,.434,'Light.Pole')
        b.tube((0,-.341,5.56),(0,-.354,5.56),.182,'Lotus.Deep',24)
        b.box(0,-.343,1.678,.622,.012,.228,'Metal.Black')
        b.box(0,-.343,.693,.62,.014,.912,'Metal.Iron')
        # 依精选13下半部轴对称卷纹起伏，图案只取可辨轮廓。
        for s in (-1,1):
            for k in range(3):
                line=[(.025,.26),(.025,.515),(.166,.678),(.267,.61),(.236,.473),(.146,.448),(.113,.525),(.168,.569)]
                pts=[(s*u,-.362,v+k*.211) for u,v in line]
                for a,c in zip(pts,pts[1:]):
                    b.tube(a,c,.019,'Red.Rib',6)
            for k in range(4):
                u=s*(.055+.061*k)
                b.tube((u,-.349,1.21),(u*.77,-.349,1.42-.025*k),.018,'Metal.Black',7)
                b.ball(u*.77,-.352,1.46-.025*k,.036,'Metal.Black',8,4)
        a=j*pi/2
        b.v[start:]=[(u*cos(a)-v*sin(a),u*sin(a)+v*cos(a),z) for u,v,z in b.v[start:]]
    b.loft([pt(p,5.82) for p in rect(0,0,.64,.64)],
           [pt(p,6.14) for p in rect(0,0,1.27,1.27)],'Red.Grille')
    b.box(0,0,6.17,1.29,1.29,.068,'Red.Wine')
    b.link('德风广场 · 浮雕文化灯柱',x,y)
    lettering('天道酬勤',x,y-.361,1.68,.571,.161,.024,'Red.Rib')
    for j,lines in enumerate([('锤炼青春羽翼','坚守报国初心'),('矢志崇德向善','力行博学致远')]):
        for z,line in zip((4.46,2.79),lines):
            for i,ch in enumerate(line):
                lettering(ch,x+.264*j,y-.264*(1-j),z+(.5*(len(line)-1)-i)*.217,
                          .17,.171,.016,'Metal.Black',angle=j*pi/2)
    nav.block('浮雕文化灯柱',x,y,.81,.81,0,6.21)

def festive_lamp(x,y,a):
    # B036、180：高侧檐下三联红灯、金色连接件与穗头。
    b=Mesh()
    b.cyl(-.561,0,4.19,.016,1.05,'Gold.Star',8)
    for i in range(3):
        z=4.50-.288*i
        b.ball(-.561,0,z,.162,'Red.Ceremony',16,8,(1,1,.84))
        for s in (-1,1):
            b.cyl(-.561,0,z+s*.132,.065,.032,'Gold.Star',12)
    for i in range(-2,3):
        b.cyl(-.561+i*.013,0,3.72,.006,.153,'Gold.Star',6)
    for s in (-1,1):
        b.tube((-.561,0,3.98),(-.561+s*.119,0,3.85),.014,'Red.Rib',6)
        b.tube((-.561,0,3.72),(-.561+s*.119,0,3.85),.014,'Red.Rib',6)
    b.link('德风广场 · 中国结三联灯饰',x,y,.012,a)

def build():
    group('03 中轴 · 铺装与礼仪景观')
    paving()
    bollards()
    plaza_center()
    flagstage()
    for side in (-1,1):
        for y in (18,35,52,69,86,103,120):
            # 沿用既有广场灯位，文化柱的准确桩位待测。
            if y==52:
                culture_light(side*22.19,y)
            else:
                lamp(side*22.19,y,.012,side*.31,.917)
                festive_lamp(side*22.19,y,side*.31)
        for j,y in enumerate([26,39,52,65,78,91,104,117]):
            tree(side*29.72,y,.008,.88+.12*sin(j*9.84+side),j+side)
        for j in range(11):
            tree(side*(41.6+8.64*j),16.62,0,.925,j,bloom=(j%4==1))
            if j%3==0:lamp(side*(41.6+8.64*j),14.23,0,pi*.5)
    nav.teleport('旗台西侧',(-8.5,115.2,.006),(0,168,14.6))
    nav.teleport('中轴题名石',STONE_STOP,(*STONE,2.27))
    sy=STONE[1]
    for side,label in ((-1,'西'),(1,'东')):
        way=[(0,-13),(0,4),(0,BALL_Y),STONE_STOP[:2],(side*7.94,sy-5.26),
             (side*8.2,sy),(side*7.94,sy+5.26),(0,sy+10.8),(0,49)]
        nav.routes({'南门石球中孔绕题名石'+label+'侧至圆坪前':way})
    nav.routes({
        '题名石环行与立德楼前':[(9,sy-5),(9,sy+5),(-9,sy+5),(-9,sy-5),
                         (9,sy-5),(25.62,sy-5),(25.62,38)],
        '广场石球排东西两端': [(-18.5,GATE_Y),(-18.5,14.7),(18.5,14.7),(18.5,GATE_Y)],
        '南门内环道东西贯通':[(-40,GATE_Y),(-36,GATE_Y),(36,GATE_Y),(40,GATE_Y)],
        '石球路肩双侧坡口':[(-26.1,0),(-26.1,14.15),(26.1,14.15),(26.1,0)],
    })
