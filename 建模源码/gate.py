"""南门四塔与中轴题名石。U11、U06、IMG_3842、IMG_6715。"""
from math import sin,cos,pi
from random import Random
from kit import Mesh,group,place,rect,lettering,material,rgb
from details import pane,hip,layered_cap
from botany import cluster
from plan import GATE_Y,GATE_WIDTH
import navdata as nav

INNER_X,OUTER_X=16.48,34.65
# V01_f07、84509a9d：题名石位于石球排之后、双环圆坪之前，正面向南。
STONE=(0.,32.2)
STONE_ANGLE=0.
STONE_SIZE=(12.8,4.8)
STONE_STOP=(0.,17.6,.006)
VIEWS={
    '中轴题名石':((0.,10.32,3.84),(*STONE,2.41),32.),
    '题名石行楷与黑石座':((-4.16,21.08,1.62),(*STONE,2.11),25.5),
}

def tower(large,station=False):
    w,d,n,f=(9.48,10.10,3,3.76) if large else (7.58,8.25,2,3.56)
    b=Mesh()
    y=-d*.5
    # 03：保留塔身全高、塔距和基脚，最外侧压顶投影也退在贯通车道以南。
    assert (d+1.07)/2 < GATE_Y-GATE_WIDTH/2
    base=4.58 if large else 4.02
    shoulder=base+n*f
    # 收进的芯墙，外侧孔洞由墙垛、窗下墙和过梁分别围合。
    wall='Stone.Station' if station else 'Stone.Slate'
    b.box(0,0,base/2,w+.35,d-.59,base,wall)
    for z,w1,h,m in [(.10,.92,.20,'Stone.Charcoal'),(.28,.77,.16,'Stone.Basalt'),
                      (.404,.66,.088,'Stone.Granite'),(base-.34,.59,.24,'Stone.Basalt'),
                      (base-.163,.94,.116,'Stone.Pearl'),(base-.052,1.07,.104,'Tile.Grey')]:
        b.box(0,0,z,w+w1,d+w1,h,m)
    b.box(0,0,(base+shoulder+.26)/2,w-.19,d-.89,shoulder-base+.26,'Wall.Sand')
    # 两侧立面的退进竖缝与分层窗带
    for sign in (-1,1):
        x=sign*(w*.5-.04)
        for sy in [-1,1]:
            b.box(x,sy*(d/2-1.245),(base+shoulder)*.5,.168,2.48,shoulder-base,'Wall.Honey')
        b.box(x,0,(base+shoulder)*.5,.15,d-5.36,shoulder-base,'Wall.Sand')
        for sy in [-1,1]:
            b.box(x+sign*.044,sy*2.21,(base+shoulder)*.5,.063,.091,shoulder-base,'Wall.Reveal')
        for k in range(n):
            z=base+k*f
            b.box(x+sign*.04,0,z+f-.185,.096,d-4.78,.17,'Wall.Honey')
        # 保安室侧入户门及金属遮雨挑檐
        b.box(sign*(w*.5+.21),-.41,1.47,.095,2.05,2.84,'Metal.Frame')
        for t in (-1,1):
            b.box(sign*(w*.5+.274),-.41+t*.476,1.55,.046,.88,2.5,'Glass.Recess')
            b.box(sign*(w*.5+.331),-.41+t*.148,1.34,.05,.048,.64,'Metal.Aluminium')
        b.box(sign*(w*.5+.8),-.41,3.21,1.4,2.94,.127,'Tile.Grey')
        for u in (-1,1):
            b.tube((sign*(w*.5+.21),-.41+u*1.09,3.93),(sign*(w*.5+1.42),-.41+u*1.09,3.25),.022,'Metal.Zinc',6)
    for back in (False,True):
        # 共用构件的背立面绕 Z 旋转，通行方向两侧都有窗框。
        start=len(b.v)
        rw=w+.46
        for z,h in [(.712,.67),(3.82,1.073)]:
            b.box(0,y-.02,z,rw,.55,h,wall)
        span=5.82 if large else 4.9
        count=4 if large else 3
        pitch=span/count
        for sign in (-1,1):
            b.box(sign*(rw+span)*.25,y-.019,2.28,(rw-span)*.5,.55,2.28,wall)
        for j in range(count):
            x=(j-(count-1)*.5)*pitch
            pane(b,x,y-.027,1.015,pitch-.23,2.265,1,'Glass.Recess',transom=.78,th=.072)
            for t in [-1,1]:
                b.box(x+t*(pitch/2-.055),y-.02,2.163,.11,.55,2.36,wall)
            b.box(x,y-.15,1.023,pitch-.12,.37,.111,'Stone.Granite')
            for k in range(4):
                b.box(x,y-.137,3.465+.1*k,pitch-.26,.156,.051,'Stone.Basalt')
        # B001、024 仅东内塔改浅灰错缝条砖，其他三塔沿用原分格。
        if station:
            for j in range(35):
                z=.4+j*.105
                clear=0 if z+.105<1.02 or z>3.31 else span/2
                for side in (-1,1):
                    b.box(side*(rw/2+clear)/2,y-.30,z,rw/2-clear,.014,.009,'Stone.Granite')
                    joint_x=clear+.12+(j%2)*.17
                    while joint_x<rw/2-.05:
                        b.box(side*joint_x,y-.299,z+.0525,.008,.012,.095,'Stone.Granite')
                        joint_x+=.34
        else:
            for j in range(1,15):
                z=.4+j*.246
                if z<1.02 or z>3.31:
                    b.box(0,y-.30,z,rw,.014,.016,'Stone.Basalt')
                else:
                    for t in (-1,1):
                        b.box(t*(rw+span)*.25,y-.30,z,(rw-span)*.5,.014,.016,'Stone.Basalt')
            # 深灰基脚石材错缝，只刻在石面两端，避开窗洞、铭牌及檐线。
            for j in range(14):
                for side in (-1,1):
                    x0=span/2+.34+(j%2)*.41
                    for k in range(3):
                        x=x0+.82*k
                        if x<rw/2-.05:
                            b.box(side*x,y-.299,.523+j*.246,.012,.012,.232,'Stone.Basalt')
        # 每层一组四孔，三道米白竖肋。前脸内退到窗面 31 cm。
        span=w*.563
        pitch=span/4
        for i in range(n):
            z=base+i*f
            wh=f-.99
            b.box(0,y+.23,z+.23,w,.46,.46,'Wall.Honey')
            b.box(0,y+.23,z+f-.265,w,.46,.53,'Wall.Honey')
            for sign in (-1,1):
                b.box(sign*(w+span)/4,y+.23,z+.46+wh/2,(w-span)*.5,.46,wh,'Wall.Honey')
            for j in range(4):
                x=(j-1.5)*pitch
                pane(b,x,y+.32,z+.48,pitch-.178,wh-.063,1,'Glass.Window' if j!=1 else 'Glass.Recess',transom=.72)
            for j in (-1,0,1):
                x=j*pitch
                b.box(x,y+.175,z+.46+wh/2,.336,.51,wh,'Wall.Light')
                b.box(x,y-.104,z+.46+wh/2,.091,.065,wh,'Stone.Pearl')
                b.box(x,y-.147,z+.46+wh/2,.031,.03,wh,'Wall.Ivory')
            b.box(0,y+.12,z+.417,span+.13,.38,.086,'Wall.Sand')
            b.box(0,y+.119,z+f-.542,span+.12,.29,.087,'Wall.Reveal')
            # 暖色长条面砖灰缝，刻在窗间墙上而不盖到玻璃。
            for l in range(1,24):
                zz=z+f*l/24
                if zz<z+.43 or zz>z+f-.49:
                    b.box(0,y-.004,zz,w,.012,.011,'Wall.Seam')
                else:
                    for sign in (-1,1):
                        b.box(sign*(w+span)/4,y-.004,zz,(w-span)*.5,.012,.01,'Wall.Seam')
        # 檐下回字形框板和凹进牌心
        b.box(0,y-.103,shoulder+.30,w+.20,.37,.41,'Wall.Light')
        b.box(0,y-.258,shoulder+.668,w*.57,.32,1.41,'Wall.Light')
        b.box(0,y-.437,shoulder+.77,w*.28,.094,.77,'Stone.Slate')
        b.box(0,y-.502,shoulder+.77,w*.24,.053,.55,'Stone.Pearl')
        b.box(0,y-.274,shoulder-.056,w*.586,.49,.155,'Stone.Pearl')
        b.box(0,y-.29,shoulder+.021,w*.607,.49,.109,'Wall.Ivory')
        if back:
            b.v[start:]=[(-x,-yy,z) for x,yy,z in b.v[start:]]
    b.box(0,0,shoulder+.68,w+.12,d+.12,1.36,'Wall.Light')
    b.box(0,0,shoulder+.13,w+.26,d+.33,.105,'Stone.Pearl')
    layered_cap(b,0,0,shoulder+1.205,w,d,.486)
    z=shoulder+1.93
    # 檐间透空层。四角承重方墩、木色顶棚、第二圈出挑。
    for sx in (-1,1):
        for sy in (-1,1):
            b.box(sx*(w*.5-.86),sy*(d*.5-.84),z+.576,1.02,.98,1.152,'Wall.Light')
            b.box(sx*(w*.5-.86),sy*(d*.5-.84),z+1.04,1.24,1.22,.185,'Wall.Ivory')
        b.box(0,sx*(d*.5-.36),z+1.073,w-.12,.27,.207,'Wall.Light')
        for u in (-1,1):
            b.box(1.55*u,sx*(d*.5-.23),z+.927,.25,.17,.163,'Metal.Iron')
            b.box(1.55*u,sx*(d*.5-.23),z+.837,.16,.124,.042,'Light.Cornice')
    b.box(0,0,z+1.101,w+.21,d+.21,.105,'Wood.Rose')
    layered_cap(b,0,0,z+1.13,w,d,.78)
    z+=1.855
    b.box(0,0,z+.177,w*.94,d*.94,.354,'Wall.Light')
    b.box(0,0,z+.34,w+.19,d+.19,.135,'Tile.Red')
    hip(b,0,0,z+.42,w+.45,d+.38,1.424 if large else 1.2,ribs=.225,top=.32)
    return b.data('南门 · '+('东内塔警务站' if station else '内塔三层窗' if large else '外塔两层窗')),w,d,z+1.89

def beam(w,z,h,name,main=True):
    b=Mesh()
    d=3.42 if main else 2.13
    b.box(0,0,z,w,d,h*.887,'Red.Wine')
    b.box(0,0,z-.44*h,w,d+.21,.124,'Red.Grille')
    b.box(0,0,z+.43*h,w,d+.19,.129,'Red.Grille')
    b.box(0,0,z+.466*h,w-.17,d-.1,.11,'Tile.Grey')
    n=int(w/.243)
    for side in (-1,1):
        for j in range(n):
            x=(j-(n-1)/2)*w/n
            b.box(x,side*(d*.5+.064),z,.132,.336,h,'Red.Grille')
            b.box(x-.028,side*(d*.5+.234),z,.052,.036,h,'Red.Rib')
    if main:
        for u in (-8.362,-3.93,3.93,8.362):
            b.cyl(u,-.71,11.407,.187,.127,'Metal.Black',12)
            b.cyl(u,-.71,11.342,.136,.032,'Light.Cornice',12)
        for i in range(-4,5):
            x=i*2.38
            base=z+.41*h
            length=4.364 if not i else 3.646
            b.cyl(x,0,base+length*.5,.032,length,'Metal.Zinc',9)
            b.ball(x,0,base+length,.055,'Gold.Letters',8,4)
            flying_flag(b,x,0,base+length-.09,1.946 if not i else 1.376,1.234 if not i else .907,i*.728,False)
        lettering('贵港市高级中学',0,-d/2-.376,z,16.83,1.71,.185,spacing=1.47)
        for j in range(-3,4):
            b.box(j*2.44,-d/2-.032,z,.096,.343,1.37,'Gold.Bronze')
    return b.data(name)

def flying_flag(b,x,y,z,w,h,phase=0,stars=True):
    def cloth(u,v):
        return (x-w*u+.044*w*u*sin(pi*v+.3),y+u**.62*(.14*w*sin(3*pi*u+1.6*v+phase)+.052*w*sin(6.5*pi*u+phase)),
                z-v*h-h*(.16*u+.11*u*sin(4*pi*u+v+phase)))
    n,k=(28,14) if stars else (12,4)
    for i in range(n):
        for j in range(k):
            u,v=i/n,j/k
            b.patch([cloth(u,v),cloth(u+1/n,v),cloth(u+1/n,v+1/k),cloth(u,v+1/k)],'Red.Silk')
    if stars:
        for i,(u,v) in enumerate([(.167,.248),(.332,.10),(.40,.20),(.40,.348),(.333,.452)]):
            r=.15 if i==0 else .05
            P=[]
            for j in range(10):
                a=j*pi/5+(0 if not i else i*.36)
                t=r*(.393 if j%2 else 1.)
                P.append(cloth(u+t*h/w*sin(a),v-t*cos(a)))
            center=cloth(u,v)
            for j in range(10):
                for side in (-1,1):
                    pts=[(xx,yy+side*.020,zz) for xx,yy,zz in [center,P[j],P[(j+1)%10]]]
                    b.patch(pts if side>0 else pts[::-1],'Gold.Star')

def gatehouse():
    b=Mesh()
    # 收折的伸缩门靠塔放置，不封闭中跨
    for j in range(7):
        u=.098+j*.207
        b.cyl(u,0,.833,.027,1.456,'Metal.Aluminium',8)
        b.ball(u,0,1.593,.06,'Metal.Zinc',8,4)
        if j<6:
            for dz in (0,.511):
                for side in (-1,1):
                    b.tube((u,.036*side,.26+dz+.27*(1-side)),(u+.207,.036*side,.26+dz+.27*(1+side)),.015,'Metal.Zinc',6)
        b.ball(u,0,.136,.071,'Metal.Black',8,4)
    b.box(1.6,0,.766,.327,.61,1.5,'Metal.Iron')
    b.box(1.6,-.318,.79,.254,.038,1.15,'Metal.Zinc')
    b.box(1.6,-.352,1.2,.164,.035,.124,'Light.Cornice')
    return b.data('收折门排')

def stone_xy(x,y):
    """题名石座、铭文、围花与碰撞体使用同一局部坐标系。"""
    c,s=cos(STONE_ANGLE),sin(STONE_ANGLE)
    return STONE[0]+c*x-s*y,STONE[1]+s*x+c*y

# 石座内嵌的三只灯，出光点高过透镜。照明强度由全校灯光模块统一控制。
STONE_LAMP_X=(-1.96,.36,2.68)
STONE_LIGHTS=tuple(((*stone_xy(x,-1.365),.742),(*stone_xy(x,-1.08),2.18)) for x in STONE_LAMP_X)

def stone_flowers():
    """6715 的黑盆绿篱，沿正面留 3842 的浅色矮篱和少量黄花。每米共用一份网格。"""
    b=Mesh()
    rng=Random(38)
    for i in range(3):
        x=(i-1)/3
        b.cyl(x,0,.098,.115,.196,'Stone.Charcoal',10,.153)
        b.cyl(x,0,.18,.157,.032,'Stone.Basalt',10)
        for j in range(3):
            t=j*2*pi/3+.77*i
            u,v=x+.074*cos(t),.076*sin(t)
            z=rng.uniform(.252,.321)
            cluster(b,rng,(u,v,z),.151,.143,'Canopy.Deep','Canopy.Green',True)
            if (i+j)%2:continue
            z+=.092
            b.tube((u,v,z-.103),(u,v,z+.021),.005,'Leaf.Forest',5)
            for q in range(7):
                a=q*2*pi/7
                ex,ey=.052*cos(a),.052*sin(a)
                b.patch([(u,v,z),(u+ex*.55-ey*.37,v+ey*.55+ex*.37,z+.008),
                         (u+ex,v+ey,z+.025),(u+ex*.55+ey*.37,v+ey*.55-ex*.37,z+.013)],'Gold.Star')
    return b.data('题名石 · 黑盆矮花篱')

def shoulder_stone():
    # 3842 由左至右为突出的高肩、长缓脊、中部低鞍、右峰和近直立的收脚。
    # 正面为磨平的书写面，向上及两侧退入风化皮；背脊和背面进深据遮挡关系估计。
    profile=[(-4.85,2.65),(-4.78,3.21),(-4.55,3.74),(-4.13,4.02),(-3.52,4.21),
             (-3.13,4.18),(-2.89,3.98),(-2.17,3.96),(-1.89,4.02),(-1.16,3.94),
             (-.53,3.95),(.02,3.81),(.72,3.48),(1.14,3.53),(1.95,3.72),
             (2.47,3.64),(2.91,3.76),(3.46,3.81),(3.89,3.73),(4.28,3.32),
             (4.61,2.88),(4.76,2.46),(4.85,1.83),(4.82,.94),(4.6,.52),
             (3.75,.46),(1.47,.45),(-1.08,.47),(-3.16,.46),(-3.83,.87),(-4.56,1.77)]
    b=Mesh()
    rng=Random(452)
    # 从平整的砂黄色题字面，经过左侧斜切面、薄裂边、深色顶脊，收至背面。
    rows=[]
    for k,(y,sx,sz) in enumerate([(-1.08,.917,.789),(-.983,.957,.895),(-.69,.984,.962),
                                  (-.21,1,1),(.43,.973,.926),(1.02,.862,.851),(1.29,.669,.656)]):
        row=[]
        for x,z in profile:
            a=x*sx
            h=2.22+(z-2.22)*sz
            d=y
            if k in (0,1):
                # 左肩斜切到石座，右端近乎竖直；切面底端嵌入黑色承台。
                if x< -3.15:a+=max(0,3.64-z)*(.393 if k==0 else .211)
                if z>3.4:h-=.075*(1+sin(7*x))
                if z<1:h-=.34 if k==0 else .15
            if 0<k<6:
                d+=rng.uniform(-.081,.081)
                if k!=3:
                    a+=rng.uniform(-.046,.046)
                    h+=rng.uniform(-.048,.048)
            row.append((a,d,h))
        rows.append(row)
    for k,(a,c) in enumerate(zip(rows,rows[1:])):
        for j in range(len(a)):
            p,q,r,t=a[j-1],a[j],c[j],c[j-1]
            top=min(p[2],q[2])>3.1
            m=('Stone.School' if k==0 or (k==1 and top) else 'Stone.Silt' if k>=4 or j in (0,1,29,30)
               else 'Stone.Rind' if top and k>=2 else 'Stone.Gold')
            b.patch([p,q,r],m)
            b.patch([r,t,p],m)
    b.patch(rows[0][::-1],'Stone.School')
    b.patch(rows[-1],'Stone.Silt')
    b.link('题名石 · 双峰斜肩原石',*STONE,rot=STONE_ANGLE)
    lettering('贵港市高级中学',*stone_xy(.36,-1.082),2.15,6.84,1.27,.024,
              'Stone.Carmine',spacing=1.12,angle=STONE_ANGLE)

def monument():
    material('Stone.BlackMarble','242729',.225,.043,67)
    material('Stone.Carmine','802320',.415,.068,47)
    material('Stone.Rind','655442',.85,0,24)
    face=material('Stone.School','d6c7a6',.72,0,43)
    # Cycles 保留细砂法线，叠加山石斑驳和纵向铁锈水迹；GLB 保留原生 PBR 及分色切面。
    graph=face.node_tree
    ramp=next(n for n in graph.nodes if n.type=='VALTORGB')
    pos=next(n for n in graph.nodes if n.type=='NEW_GEOMETRY')
    stretch=graph.nodes.new('ShaderNodeVectorMath')
    stretch.operation='MULTIPLY'
    stretch.inputs[1].default_value=(2.92,2.92,.798)
    stretch.location=(-1314,-682)
    graph.links.new(pos.outputs['Position'],stretch.inputs[0])
    weather=graph.nodes.new('ShaderNodeTexNoise')
    weather.location=(-968,-743)
    weather.inputs['Scale'].default_value=1.12
    weather.inputs['Detail'].default_value=7
    weather.inputs['Roughness'].default_value=.773
    weather.inputs['Distortion'].default_value=.39
    graph.links.new(stretch.outputs[0],weather.inputs[0])
    # 按原石归一化高度将水渍集中在脊顶，不受六道缩放或题名石旋转影响。
    local=graph.nodes.new('ShaderNodeTexCoord')
    local.location=(-1310,-1009)
    sep=graph.nodes.new('ShaderNodeSeparateXYZ')
    sep.location=(-1072,-1011)
    fade=graph.nodes.new('ShaderNodeMapRange')
    fade.location=(-869,-1011)
    fade.interpolation_type='SMOOTHERSTEP'
    fade.inputs[1].default_value=.417
    fade.inputs[2].default_value=.919
    fade.inputs[4].default_value=.229
    stain=graph.nodes.new('ShaderNodeMath')
    stain.operation='SUBTRACT'
    stain.location=(-581,-841)
    graph.links.new(local.outputs['Generated'],sep.inputs[0])
    graph.links.new(sep.outputs['Z'],fade.inputs[0])
    graph.links.new(fade.outputs[0],stain.inputs[1])
    graph.links.new(weather.outputs[0],stain.inputs[0])
    graph.links.new(stain.outputs[0],ramp.inputs[0])
    lo,hi=ramp.color_ramp.elements
    lo.position=.215;lo.color=rgb('44352b')
    hi.position=.596;hi.color=rgb('e1d8bd')
    ramp.color_ramp.elements.new(.401).color=rgb('b99b76')
    b=Mesh()
    # 三层黑石座。近地毛面踢脚、磨光盖板和顺着原石肩部上升的承托。
    for w,d,z0,z1,m in [(*STONE_SIZE,0,.153,'Stone.Charcoal'),(12.73,4.75,.153,.213,'Stone.BlackMarble'),
                         (11.93,3.79,.213,.419,'Stone.BlackMarble'),(11.99,3.84,.419,.456,'Stone.Basalt'),
                         (10.35,2.93,.456,.681,'Stone.BlackMarble')]:
        b.prism(rect(0,0,w,d),z0,z1,m)
    for j in range(-5,6):
        b.box(j*1.075,-1.899,.315,1.065,.021,.198,'Stone.BlackMarble')
    for j in range(12):
        x=-5.18+j*.86
        z=.694+(.417 if j==0 else .328 if j==1 else .153 if j==2 else 0)
        b.box(x+.43,0,(.45+z)/2,.855,2.991,z-.45,'Stone.BlackMarble')
    for x in STONE_LAMP_X:
        b.cyl(x,-1.365,.7,.08,.016,'Metal.Black',16)
        b.cyl(x,-1.365,.711,.068,.009,'Light.Wash',16)
    for j in range(150):
        x=(j-74.5)*.08
        b.box(x,-2.362,.292,.052,.021,.16,'Metal.White')
    for z in (.251,.328):
        b.box(0,-2.347,z,11.99,.022,.018,'Metal.White')
    b.link('中轴题名石 · 黑石台座',*STONE,rot=STONE_ANGLE)
    shoulder_stone()
    flowers=stone_flowers()
    for i in range(12):
        place(flowers,'题名石 · 前排盆栽',*stone_xy(i-5.5,-2.119),.212,
              STONE_ANGLE+(i%2)*pi,(1,1,.81+.093*sin(4.26*i)))
        place(flowers,'题名石 · 台沿盆栽',*stone_xy((i-5.5)*.919,-1.701),.455,
              STONE_ANGLE+((i+1)%2)*pi,(.92,.88,.877+.071*cos(1.92*i)))
    for side in (-1,1):
        for j in range(4):
            place(flowers,'题名石 · 两侧绿篱',*stone_xy(6.16*side,j-1.5),.212,STONE_ANGLE+pi/2)
    nav.info['stone']=dict(center=nav.xyz((*STONE,0)),front=nav.xyz(STONE_STOP),
        lights=[nav.xyz(p) for p,_ in STONE_LIGHTS])
    nav.block('题名石',*STONE,*STONE_SIZE,-.01,.97,STONE_ANGLE)
    nav.block('题名石石身',*STONE,10.36,2.991,.45,4.21,STONE_ANGLE)
    nav.info['zones'].append(dict(name='中轴题名石',title='中轴题名石',
                                  polygon=nav.path2(rect(*STONE,*STONE_SIZE,STONE_ANGLE))))

def guardian():
    """U11 内塔前蹲狮。浅色卷鬃、前爪抱球、束腰石座。"""
    b=Mesh()
    stone='Stone.Marble'
    cut='Stone.Pearl'
    for z,w,d,h,m in [(.265,1.97,1.747,.53,'Stone.Slate'),(.568,2.056,1.812,.097,'Stone.Basalt'),
                      (.642,1.585,1.447,.086,cut),(.757,1.407,1.279,.163,stone),
                      (.894,1.531,1.403,.137,cut),(.99,1.597,1.454,.084,stone)]:
        b.box(0,0,z,w,d,h,m)
    b.box(0,-.883,.292,1.58,.021,.32,'Stone.Basalt')
    b.box(0,-.893,.292,1.459,.022,.254,'Stone.Slate')
    for j in range(-3,4):
        b.ball(.185*j,-.649,.765,.081,cut,8,4,(1,.37,.84))
    b.ball(0,.173,1.361,.483,stone,14,9,(1,.81,.89))
    b.tube((0,.16,1.27),(0,-.108,1.81),.41,stone,13,.348)
    b.ball(0,-.079,1.816,.383,cut,14,8,(1.12,1.066,.95))
    b.ball(0,-.14,2.049,.431,stone,16,9,(1.026,.91,.865))
    # 两侧蹲腿、绣球、前爪和趾节。
    b.ball(.203,-.464,1.159,.171,cut,11,7)
    for side in (-1,1):
        b.ball(side*.336,.114,1.234,.261,stone,10,7,(.69,1.13,.81))
        z=1.116 if side<0 else 1.353
        b.tube((.245*side,-.201,1.655),(.206*side,-.39,z),.124,stone,10,.087)
        b.ball(.206*side,-.43,z,.152,stone,10,5,(1.,1.15,.579))
        for i in (-1,0,1):
            b.ball(side*.206+i*.069,-.564,z-.012,.049,stone,6,4,(.81,1.57,1))
        # 后翻耳片、横眉、眼窝、眼珠与上唇
        b.ball(side*.384,-.085,2.195,.152,stone,10,6,(.906,.611,1.09))
        b.ball(side*.39,-.159,2.193,.087,cut,9,5,(1,.55,1.16))
        b.ball(side*.171,-.49,2.113,.108,cut,10,6,(1.064,.615,.846))
        b.ball(side*.166,-.549,2.123,.061,stone,10,6)
        b.tube((side*.066,-.503,2.173),(side*.286,-.389,2.246),.057,stone,8,.084)
        b.ball(side*.127,-.48,1.946,.153,stone,10,6,(1.14,.954,.68))
    b.ball(0,-.566,2.024,.115,cut,10,6,(1.19,.886,.59))
    b.ball(0,-.48,1.843,.192,cut,12,6,(1.134,.73,.38))
    b.ball(0,-.468,1.796,.204,stone,12,6,(1.11,.758,.36))
    # 多圈小卷鬃，错开遮住后颈。
    for i,(radius,Y,r,k) in enumerate([(.414,-.293,.082,14),(.433,-.119,.096,17),(.383,.057,.098,15),(.274,.201,.091,13)]):
        for j in range(k):
            a=-.94+j*5.01/(k-1)+.067*i
            x=radius*cos(a);z=2.057+radius*.874*sin(a)
            b.ball(x,Y,z,r,stone if (i+j)%3 else cut,7,4)
            b.ball(x+.017,Y-r*.84,z+.009,r*.423,stone,6,4)
    return b.data('南门 · 卷鬃石狮')

def traffic_cone():
    b=Mesh()
    b.box(0,0,.033,.345,.345,.066,'Metal.Black')
    for low,high,m in [(.066,.198,'Metal.Black'),(.198,.338,'Red.Grille'),(.338,.431,'Metal.White'),
                       (.431,.541,'Red.Ceremony'),(.541,.61,'Metal.White'),(.61,.662,'Red.Ceremony')]:
        b.cyl(0,0,(low+high)*.5,.151-low*.183,high-low,m,10,.151-high*.183)
    return b.data('南门 · 反光锥')

def access_gates():
    """B035 向北望汇德楼在画面左侧，B036 右后为立德楼。仅东跨有据。"""
    b=Mesh()
    b.box(0,0,.065,.32,1.54,.13,'Metal.Black')
    for side in (-1,1):
        for j in range(8):
            y=-.70+j*.19
            b.beam((side*.161,y,.008),(side*.161,y+.078,.122),.009,.077,'Gold.Star')
        b.box(0,side*.773,.065,.142,.008,.115,'Gold.Star')
    b.box(0,0,.557,.27,1.44,.856,'Steel.Brushed')
    b.loft([(x,y,.985) for x,y in rect(0,0,.27,1.44)],
           [(x,y,1.105) for x,y in rect(0,0,.27,1.19)],'Steel.Brushed')
    for side in (-1,1):
        b.box(0,side*.722,.73,.119,.008,.14,'Metal.Black')
        b.beam((0,side*.703,1.008),(0,side*.614,1.094),.161,.009,'Glass.Recess')
        # 通行状态，透明翼板顺机箱侧壁收起。
        b.box(side*.143,0,.587,.012,.39,.648,'Glass.Sky')
        b.box(side*.15,0,.911,.01,.39,.014,'Metal.Blue')
    b.cyl(0,-.398,1.188,.029,.17,'Steel.Brushed',12)
    b.box(0,-.398,1.39,.184,.053,.28,'Metal.Frame')
    b.box(0,-.428,1.372,.161,.01,.20,'Glass.Span')
    for u in (-.039,.039):
        b.tube((u,-.425,1.497),(u,-.436,1.497),.013,'Glass.Sky',10)
    data=b.data('东跨 · 人脸识别翼闸')
    # 26.10 对齐原环道路线，四道净宽 .76 m，升降柱避开通道中心线。
    for i in range(5):
        x=round(23.40+i*1.08,2)
        place(data,'东跨刷脸翼闸',x,0)
        nav.block('翼闸机箱',x,0,.32,1.56,0,1.53)
        if i:
            nav.opening('南门东侧' if i==3 else '东跨翼闸通道%d'%i,(x-.92,0),(x-.16,0),0,7.21)
    b=Mesh()
    for x in (25.56,27.72):
        for z,r,h,m in [(.018,.213,.036,'Metal.Zinc'),(.321,.136,.60,'Steel.Brushed'),
                        (.546,.139,.088,'Metal.Black'),(.546,.141,.059,'Gold.Star'),(.626,.14,.022,'Metal.Aluminium')]:
            b.cyl(x,-2.34,z,r,h,m,24)
        nav.disk('东跨液压升降柱',x,-2.34,.142,0,.637)
    b.link('东跨 · 黄黑反光液压升降柱')

def build():
    group('02 南门 · 四塔三跨')
    material('Stone.Station','c7c6bd',.68,0,43)
    for flag,dx in [(True,INNER_X),(False,OUTER_X)]:
        data,w,d,top=tower(flag)
        for side in (-1,1):
            x=side*dx
            mesh=tower(True,True)[0] if flag and side==1 else data
            place(mesh,'南门内塔' if flag else '南门外塔',x,0)
            nav.block('南门塔楼',x,0,w+.86,d+.81,-1,top)
    place(beam(23.78,12.68,2.731,'校名横梁'),'南门 · 酒红校名横梁')
    flank=beam(10.45,8.4,2.165,'边门横梁',False)
    shutter=gatehouse()
    lion=guardian()
    cone=traffic_cone()
    for x in (6.094,9.126,12.304):
        for j in range(7):
            y=-4.85-j*1.632
            if j==1 and x<10:continue
            place(cone,'门前导流',x,y,rot=.148*j)
            nav.disk('反光锥',x,y,.179,-.06,.662)
    b=Mesh()
    for side in (-1,1):
        place(flank,'南门侧梁',side*26.1,0)
        place(shutter,'伸缩门 · 开启',side*11.34,-.31,rot=pi if side==1 else 0)
        nav.block('伸缩门',side*10.49,-.31,1.9,.75,-.1,1.6)
        place(lion,'门前石狮',side*INNER_X,-6.816,rot=-side*.159)
        nav.block('门前石狮',side*INNER_X,-6.816,2.056,1.812,-.062,2.552,-side*.159)
        # 岗亭铭牌、岗灯和花岗石防车柱
        for i in range(3):
            x=side*(8.85-i*1.33)
            b.cyl(x,-5.88,.32,.121,.64,'Stone.Slate',12,.116)
            b.cyl(x,-5.88,.52,.124,.071,'Metal.Aluminium',12)
            b.ball(x,-5.88,.65,.115,'Stone.Granite',10,5,(1,1,.36))
            nav.disk('门前石桩',x,-5.88,.14,0,.69)
        for sy in (-1,1):
            if side<0 or sy>0:
                b.box(side*14.13,sy*5.68,3.736,.27,.26,.21,'Metal.Iron')
                b.box(side*14.13,sy*5.712,3.696,.205,.334,.128,'Light.Cornice')
            b.beam((side*12.108,sy*5.281,3.968),(side*11.931,sy*5.957,3.968),.052,.074,'Metal.Zinc')
            p=(side*11.931,sy*5.957,3.968)
            q=(side*11.692,sy*6.114,3.793)
            b.tube(p,q,.083,'Metal.White',9)
            b.ball(*q,.073,'Metal.Frame',9,5)
    nav.opening('南门西侧',(-21.76,0),(-30.38,0),0,7.21)
    access_gates()
    # B024 左下行保留原片小写 station，B001 右下行为 Station。
    x=INNER_X
    b.box(x,-5.46,3.71,6.25,.144,.86,'Metal.Blue')
    b.box(x,-5.48,4.16,6.38,.29,.06,'Metal.Aluminium')
    b.box(x,-5.48,3.25,6.34,.18,.06,'Metal.Frame')
    for side,cn,en in [(-1,'石卡派出所','Shi Ka Police station'),(1,'贵高警务站','Gui Gao Police Station')]:
        lettering(cn,x+side*1.72,-5.554,3.84,2.39,.405,.046,'Metal.White','simhei.ttf')
        lettering(en,x+side*1.72,-5.55,3.46,2.29,.14,.039,'Metal.White','arialbd.ttf',1.05)
    # 小尺度警徽，盾形底、金边、红心与两侧穗饰。
    for r,m,dy in [(.335,'Gold.Letters',.0),(.29,'Sign.Navy',.024),(.22,'Gold.Star',.042),(.186,'Red.Ceremony',.06)]:
        b.tube((x,-5.53-dy,3.77),(x,-5.56-dy,3.77),r,m,32)
    for side in (-1,1):
        b.beam((x,-5.58,3.345),(x+.264*side,-5.58,3.56),.066,.06,'Gold.Letters')
        for i in range(7):
            a=.31*i-1.29
            b.ball(x+side*.325*cos(a),-5.576,3.77+.335*sin(a),.041,'Gold.Letters',8,4,(1,.62,1.32))
    b.box(x,-5.626,3.70,.26,.016,.062,'Gold.Star')
    b.box(x,-5.626,3.75,.143,.016,.049,'Gold.Star')
    for j in range(5):
        b.ball(x+.055*(j-2),-5.626,3.90-.012*(j-2)**2,.022 if j==2 else .012,'Gold.Star',6,4)
    for u in (11.951,12.632):
        b.box(u,-5.357,2.184,.41,.109,2.228,'Stone.Basalt')
        b.box(u,-5.425,2.184,.36,.032,2.181,'Gold.Bronze' if u>12 else 'Metal.Zinc')
    b.link('南门 · 岗亭与隔离桩')
    nav.opening('南门中跨',(-9.48,0),(9.48,0),0,11.238)
    nav.routes({'南门西侧跨接环道':[(-26.1,-9),(-26.1,GATE_Y),(-36,GATE_Y)],
                '南门东侧跨接环道':[(26.1,-9),(26.1,GATE_Y),(36,GATE_Y)]})
    nav.teleport('南门',(-1.44,-16,0),(0,37,5.35))
    monument()
