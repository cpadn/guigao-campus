"""东苑。C030/C098 南面朝弘德，东面朝宿舍，西廊临湖。"""
from kit import Mesh, lettering, material, rect, pt
from refectory import _flights
from refectory import (_Face, _gatewall, _dining_floors, _seats, _sheet,
                       F,U, EAST,WEST,NORTH, BRICK,SCARLET,FRAME,CEILING,
                       STEEL,GLASS,SLATE,WHITE,LAMP)
import navdata as nav

START, COUNTER, BACK, END = 270.40,271.65,284.57,300.
X0,X1=65.52,97.72
TRIM='Stone.Pearl'
BASE='Stone.Granite'


def outside_stair(b):
    # C82、93、98。西端齐外墙，西廊从北侧接入平台，面向东下楼。
    west,top,south,north=59.,64.7,230.,236.
    y=(south+north)/2
    flights=list(_flights(28,U))
    foot=top+flights[-1][1]
    landing=rect((top+west)/2,y+.12,top-west,north-south-.24)
    b.prism(landing,.016,U,'Ref.Tread')
    nav.upper_deck('东苑南梯转角平台','landing',landing,U)
    nav.poly('东苑梯下端墙',landing,.01,U-.28)
    toe=rect(foot+.78,y,1.56,6)
    b.prism(toe,.016,F,TRIM)
    nav.deck('东苑南梯脚','landing',toe,F)
    faces=[]
    for j,(l,r,z) in enumerate(flights):
        x=foot-(l+r)/2
        p=rect(x,y-.036,r-l,5.44)
        b.prism(p,.016,z,'Ref.Tread')
        faces.append([pt(q,z) for q in p])
        for d in (.033,.061):
            b.flat(rect(foot-l-d,y-.036,.012,5.24),z+.002,BASE)
        for i in range(-4,5):
            v=y+i*.6+(.15 if j%2 else -.15)
            b.flat(rect(x,v,r-l,.005),z+.001,'Ref.Grout')
            b.box(foot-l+.001,v,z-.08,.002,.005,.16,'Ref.Grout')
        if j in (2,7,12,17,22):
            for v in (y-.72,y+.72):
                b.box(foot-l+.003,v,z-.08,.006,.39,.111,'Ref.Exit')
                b.box(foot-l+.007,v,z-.08,.002,.21,.019,WHITE)
    nav.upper_surface('东苑西南敞梯','step',faces)
    nav.opening('东苑南梯脚',(foot,south+.44),(foot,north-.44),F,3.7)
    nav.opening('东苑南梯顶',(west+.87,north),(top-.16,north),U,3.6)
    nav.block('东苑室外梯基',(top+foot-.55)/2,y,foot-top-.55,6,.01,F+.11)
    nav.barrier('东苑南梯西栏',[(59.11,south),(59.11,north)],.11,0,U+1.18)
    b.box(59.11,y,U+.33,.22,6,.66,WHITE)
    for j in range(9):
        b.cyl(59.11,south+.3+j*.675,U+.87,.027,.45,STEEL)
    b.tube((59.11,south,U+1.1),(59.11,north,U+1.1),.046,STEEL)
    # 南侧红砖柱撑起雨棚，竖栅从石脚通至白腰线上方。
    end=foot-.33
    span=end-59.33
    wall=_Face(b,(end+59.33)/2,south+.26)
    nav.block('东苑南梯白栅挡墙',wall.x,wall.y,span+.66,.66,0,6.51)
    b.box(wall.x,wall.y,.29,span,.46,.54,BASE)
    for i in range(4):
        x=59.33+i*span/3
        b.box(x,wall.y,3.27,.66,.66,6.50,BRICK)
        for z,w in ((4.61,.69),(6.55,.82)):
            b.box(x,wall.y,z,w,w,.18,TRIM)
        b.box(x,wall.y,7.46,.131,.131,1.83,'Metal.White')
        if not i:continue
        for k in range(16):
            u=x-.33-(k+.5)*(span/3-.66)/16
            b.box(u,south+.082,3.433,.125,.163,6.19,'Metal.White')
    for z in (4.61,6.39):
        b.box(wall.x,wall.y,z,span,.158,.151,WHITE)
    nav.barrier('东苑室外梯北护栏',[(top,north-.29),(foot,north-.29)],.29,0,U+1.2)
    for v in (south+.63,north-.52):
        for i,j in ((0,13),(13,14),(14,27),(27,28)):
            a=foot-flights[i][0]
            c=foot-flights[j-1][1]
            lo=F+.16*i
            hi=F+.16*j
            if j in (14,28):lo=hi
            else:hi+=.16
            b.beam((a,v,lo+.18),(c,v,hi+.18),.138,.52,WHITE)
            b.tube((a,v,lo+1.04),(c,v,hi+1.04),.04,STEEL)
            n=max(1,round((a-c)/.89))
            for k in range(n):
                b.cyl(a+(c-a)*k/n,v,lo+(hi-lo)*k/n+.714,.025,.64,STEEL,8)
        b.cyl(top,v,U+.714,.025,.64,STEEL,8)
    b.box((top+foot)/2,north-.16,.087,foot-top,.32,.146,TRIM)
    # 梯北为楼板侧边。补足西柱到第一跨间的砖墙，封住二层临空边。
    _Face(b,65.6,north).solid('东苑南梯内侧墙',0,0,1.8,.54,4.,8.75,BRICK)
    glass=material('Dongyuan.Aqua','239ba1',.24,.12)
    glass.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=.54
    glass.surface_render_method='BLENDED'
    def roof(x,v):
        return x,v,8.36+.058*(v-230)
    for i in range(13):
        x=59+i*1.36
        b.beam(roof(x,229.25),roof(x,235.96),.076,.126,'Metal.White')
        if i<12:
            b.beam(roof(x+.68,229.25),roof(x+.68,235.96),1.351,.046,'Dongyuan.Aqua')
    for i in range(7):
        v=229.28+1.095*i
        b.beam(roof(59,v),roof(75.32,v),.104,.157,STEEL)
    return west,south,foot,north


def _frame(f,u,w,z,h,mat):
    f.box(u,0,z,w,.08,h,mat)
    for s in (-1,1):
        f.box(u+s*w/2,-.045,z,.066,.14,h,FRAME)
        f.box(u,-.045,z+s*h/2,w,.14,.065,FRAME)


def _bays(f,east):
    # 七跨。沿街两铺保留原玻璃门及净口，柱脚按门线避让。
    cuts=[0,4.35,8.7,12.91,16.38,21.7,25.14,30.]
    for j,u in enumerate(cuts):
        f.solid('东苑北段米白框柱',u,-.07,.49,.83,F,9.76,WHITE)
        f.box(u,-.07,.332,.54,.88,.346,BASE)
        if not j:continue
        l=cuts[j-1]
        c,w=(u+l)/2,u-l-.49
        _frame(f,c,w,6.96,3.68,'Glass.Study')
        for k in (-1,0,1):
            f.box(c+k*w/4,-.078,6.96,.048,.093,3.66,FRAME)
        for k in range(6):
            f.box(c,-.103,8.12+k*.115,w,.134,.054,'Metal.Frame')
        f.box(c,-.1,5.99,w,.117,.059,FRAME)
        if not east and j==2:
            f.opening('东苑西侧门',c,0,w,3.79)
        elif not east or j<=3:
            _frame(f,c,w,2.16,3.62,'Glass.Curtain')
            f.box(c,-.115,2.16,.069,.094,3.61,FRAME)
            f.box(c,-.115,3.21,w,.094,.062,FRAME)
            f.box(c,0,.27,w,.27,.23,BASE)
            nav.block('东苑北段玻璃门窗',*f.xy(c),w,.16,F,4.06,f.a)
        if east:
            f.box(c,-.86,3.76,w+.10,1.29,.097,FRAME)
            for s in (-1,1):
                f.box(c+s*w*.39,-.87,3.68,.06,1.36,.11,STEEL)
    for z,h,m in ((4.56,1.18,BRICK),(5.08,.193,WHITE),(9.25,.94,WHITE)):
        f.box(15,0,z,30,.54,h,m)
    nav.block('东苑北段框窗',*f.xy(15),30,.41,4.,9.74,f.a)


def _north(b):
    f=_Face(b,98,300,NORTH)
    for lo,hi in ((F,1.04),(3.79,5.13),(8.53,9.75)):
        f.box(19.5,0,(lo+hi)/2,39,.61,hi-lo,BRICK)
    nav.block('东苑北立面',78.5,300,39,.61,F,9.75)
    last=0
    for start,n in ((1.6,2),(6.61,1),(10.71,3),(18.24,3),(25.77,3)):
        for j in range(n):
            u=start+j*1.97
            f.box((last+u-.54)/2,0,4.785,u-.54-last,.61,7.49,BRICK)
            last=u+.54
            for z,h in ((2.415,2.75),(6.83,3.4)):
                _frame(f,u,1.08,z,h,'Glass.Recess')
                for s in (-1,1):
                    f.box(u,-.076,z+s*h/6,1.08,.13,.068,FRAME)
            if j==1 and n==3:
                f.box(u,-.58,6.74,1.18,.57,.87,'Metal.Zinc')
                for k in range(9):
                    f.box(u,-.88,6.43+.075*k,1.06,.083,.031,STEEL)
                for s in (-1,1):
                    f.box(u+s*.52,-.58,6.263,.056,.72,.089,FRAME)
    f.box((last+39)/2,0,4.785,39-last,.61,7.49,BRICK)
    f.sign('东苑食堂',34.68,5.41,5.28,.62,SCARLET,-.37)


def _envelope():
    b=Mesh()
    _north(b)
    _bays(_Face(b,98,270,EAST),True)
    _bays(_Face(b,59,300,WEST),False)
    # 西侧首层后场沿用。临湖廊中段留原侧门通路，二层补栏。
    west=_Face(b,62.,(START+END)/2,WEST)
    west.solid('东苑西侧一楼后场实墙',0,0,END-START+.23,.41,F,4.25,BRICK)
    west.box(0,-.09,.315,END-START+.23,.28,.31,BASE)
    b.box(59,268.95,4.69,.44,2.1,1.36,BRICK)
    b.box(59,268.95,5.67,.085,2.1,.66,'Glass.Window')
    nav.block('东苑西廊收口',59,268.95,.44,2.1,4.,6.02)
    nav.block('东苑南梯西柱',59.43,236,.86,.74,F,9.74)
    b.box(59.43,236,7.06,.86,.74,5.36,BRICK)
    b.box(59.43,236,2.2,.86,.74,4.12,BRICK)
    b.box(62.92,236,9.245,6.12,.74,.97,BRICK)
    for f in (_Face(b,82.25,236),_Face(b,98,246,EAST),_Face(b,59,246,WEST)):
        f.sign('东苑食堂',0,4.634,8.15,.91,SCARLET,-.486)
    f=_Face(b,98,246,EAST)
    for j in range(10):
        u=(j-4.5)*1.918
        f.box(u,-.062,6.36,.95,.152,.069,FRAME)
        if j in (0,2,5,8):
            for s in (-1,1):
                b.beam((*f.xy(u+s*.437,-.081),6.35),(*f.xy(u+s*.437,-.366),5.36),.05,.065,FRAME)
            b.beam((*f.xy(u,-.081),6.35),(*f.xy(u,-.366),5.36),.836,.04,'Glass.Window')
            f.box(u,-.365,5.36,.937,.067,.06,FRAME)
    for s,text in ((-1,'社会主义核心价值观'),(1,'富强民主文明和谐')):
        u=s*3.333
        f.box(u,-.446,2.16,.765,.059,3.225,WHITE)
        for i,ch in enumerate(text):
            lettering(ch,*f.xy(u,-.484),3.44-i*.319,.195,.228,.012,SCARLET,angle=EAST)
    for y in (244.81,247.19):
        b.tube((98.62,y,1.086),(100.92,y,.94),.038,STEEL)
        for x in (98.62,99.73,100.92):
            b.cyl(x,y,.55,.032,.91,STEEL,8)
        nav.barrier('东苑无障碍坡道栏杆',[(98.62,y),(100.92,y)],.04,0,1.14)
    ramp=[(98.85,244.81,F),(100.92,244.81,.043),(100.92,247.19,.043),(98.85,247.19,F)]
    b.loft([(*v[:2],.025) for v in ramp],ramp,TRIM)
    nav.surface('东苑无障碍坡道','ramp',[ramp])
    # 平顶门廊前出白栅带。入口在南端，原东梯不受影响。
    b.box(99.72,260.13,4.041,4.12,7.41,.54,BRICK)
    b.box(99.72,260.13,4.344,4.24,7.55,.108,TRIM)
    for y in (256.81,263.45):
        f.solid('东苑门廊砖柱',y-246,-3.12,.75,.75,F,3.84,BRICK)
    b.link('东苑 · 分组竖窗、临湖柱廊、东面七跨及坡道')
    _stone()


def _stone():
    # C27 见素背，C99 见朱填。椭圆截面逐层收顶，东坡留较缓的刻字面。
    import bpy
    from math import sin,cos,pi
    from kit import M
    material('Dongyuan.Rock','493c39',.92,0,11)
    b=Mesh()
    x,y=107.55,243.36
    rings=[(.016,.84),(.12,.95),(.33,1),(.63,1.015),(.94,.989),
           (1.21,.933),(1.405,.78),(1.55,.576),(1.65,.334),(1.69,.127)]
    n=80
    for i,(h,k) in enumerate(rings):
        for j in range(n):
            a=2*pi*j/n
            u,v=cos(a),sin(a)
            r=k*(1+.023*sin(3*a+h)+.017*cos(5*a-h*2)+.01*sin(9*a+2*h))
            east=min(.74,.911*r*(1-v**6)**.5) if u>0 else .932*r*u
            b.v.append((x+east,y+1.75*r*v+.124*h,h*(1+.041*v+.025*sin(4*a)*k)))
            if i:
                p=(i-1)*n+j
                q=(i-1)*n+(j+1)%n
                b.face((p,q,q+n,p+n),'Dongyuan.Rock',True)
    b.face(tuple(reversed(range(n))),'Dongyuan.Rock')
    b.face(tuple(range(len(b.v)-n,len(b.v))),'Dongyuan.Rock',True)
    rock=b.link('东苑 · 天圓地方卧石')
    rock.data.materials.append(M[SCARLET])
    text=lettering('天圓地方',x+.741,y+.08,.833,2.18,.51,.032,SCARLET,
                   font='simhei.ttf',spacing=1.13,angle=EAST)
    mod=rock.modifiers.new('阴刻朱填','BOOLEAN')
    mod.operation='DIFFERENCE'
    mod.object=text
    mod.material_mode='TRANSFER'
    bpy.context.view_layer.objects.active=rock
    bpy.ops.object.modifier_apply(modifier=mod.name)
    # 刻槽边不与石面共用平滑法线，避免字旁出现放射状黑纹。
    for face in rock.data.polygons:
        if face.material_index or face.normal.x>.99999:
            face.use_smooth=False
    bpy.data.objects.remove(text,do_unlink=True)
    nav.block('东苑天圓地方石',x-.107,y+.09,1.78,3.67,0,1.73)


def _glass():
    b=Mesh()
    mid=(62+90.97)/2
    _gatewall(_Face(b,mid,243),'东苑南',90.97-62,[78.5-mid])
    def side(x,lo,hi,a,name,doors,base=F,top=4.25,half=1.65):
        center=(lo+hi)/2
        _gatewall(_Face(b,x,center,a),name,hi-lo,[(q-center)*(1 if a==EAST else -1) for q in doors],
                  ceiling=top,pitch=4.95,trim=FRAME,base=base,half=half)
    side(62,243,START,WEST,'东苑西',[268.38],half=1.32)
    side(90.97,243,267.12,EAST,'东苑东侧',[246])
    # 南梯转北接二层西廊，由玻璃门折入餐区。
    side(65.3,243.11,299.97,WEST,'东苑二层西侧通廊玻璃墙',[246,268.98,294],U,8.73,1.41)
    for y in (243.11,252.94,262.8,274.38,284.57,299.87):
        b.box(65.187,y,6.69,.213,.191,4.09,'Metal.Aluminium')
    for i,(lo,hi) in enumerate(((BACK,292.28),(292.28,END)),1):
        side(97.04,lo,hi,EAST,'东苑沿街铺面'+str(i),[(lo+hi)/2],F,3.88,1.27)
        b.box(97.04,(lo+hi)/2,4.056,.242,hi-lo,.38,BRICK)
    b.mat={('Glass.Nanyuan' if m==GLASS else m):i for m,i in b.mat.items()}
    b.link('东苑 · 一层门厅与双铺面、二楼西立面通高玻璃及推拉门')


def _stores():
    b=Mesh()
    _Face(b,89.,292.28,WEST).solid('东苑一楼店铺背墙',0,0,15.42,.29,F,4.25,CEILING)
    _Face(b,93.35,292.28).solid('东苑两铺分隔墙',0,0,8.76,.204,F,4.25,CEILING)
    for i,y in enumerate((288.425,296.14)):
        # 临街铺面保留入店中轴，低柜、壁架和无字灯箱独立于餐厅。
        f=_Face(b,90.92,y,EAST)
        f.solid('东苑普通铺面柜台',0,0,4.62,.793,F,1.13,'Wood.Cedar')
        f.box(0,0,1.158,4.72,.853,.087,TRIM)
        f.box(0,-.413,.948,4.594,.048,.037,LAMP)
        f.box(1.48,.028,1.426,.56,.169,.442,FRAME)
        f.box(1.48,-.068,1.448,.478,.03,.296,'Glass.Curtain')
        f.solid('东苑普通铺面背架',0,1.487,5.93,.48,F,2.804,FRAME)
        for k in range(6):
            f.box(0,1.112,.45+k*.446,5.847,.331,.066,'Ref.Birch')
            if k: f.box(0,.956,.406+k*.446,5.68,.012,.012,'Light.Hall')
        for k in range(5):
            for j in range(15):
                h=.144+((k*7+j*3+i)%5)*.036
                f.box((j-7)*.373,1.094,.493+h/2+k*.446,.293,.218,h,
                      ('Wall.Ivory','Ref.Birch','Ref.Mulberry','Ref.Exit','Sign.Navy')[(i+j+k*2)%5])
        for u in (-2.64,0,2.64):
            f.box(u,-2.678,4.154,.092,3.71,.035,'Light.Hall')
        f.box(0,-6.25,3.522,6.809,.172,.53,FRAME)
        f.box(0,-6.343,3.504,6.654,.027,.369,'Ref.Champagne')
    b.link('东苑 · 首层两间沿街普通铺面')


def _prep():
    b=Mesh()
    for z in (F,U):
        for x in (69.72,77.63,85.55,93.48):
            g=_Face(b,x,279.82)
            g.solid('东苑后厨操作岛',0,0,5.76,1.34,z,z+.91,STEEL)
            g.box(0,0,z+.921,5.87,1.474,.074,TRIM)
            g.box(0,0,z+2.489,5.82,1.486,.297,STEEL)
            g.box(0,0,z+3.341,3.96,.731,1.42,FRAME)
            for s in (-1,1):
                g.box(0,s*.658,z+2.328,5.432,.095,.034,LAMP)
                g.box(0,s*2.426,z+3.981,4.16,.084,.046,'Light.Hall')
                g.box(0,s*1.96,z+.009,6.105,.159,.013,SLATE)
            for i in range(6):
                u=(i-2.5)*.878
                g.box(u,0,z+.966,.755,1.171,.033,FRAME)
                g.box(u,0,z+.988,.669,1.053,.047,STEEL)
        for x in (69.28,76.55,83.8,90.95):
            for y in (287.46,292.03,297.63):
                if z==F and x>88:continue
                b.box(x,y,z+3.979,3.24,.081,.055,'Light.Hall')
    b.link('东苑 · 两层后厨操作岛、排烟罩及照明')


def build():
    _envelope()
    _glass()
    _stores()
    _prep()


def dining(b):
    rows=(248.70,251.84,255.10,258.16,261.34,264.54,267.12)
    _dining_floors(b,'东苑',U,4.25,
        (COUNTER,X0,X1,0,BACK,5),(65.52,243.18,90.84,270.46),
        (73.94,79.46,87.79),(253.47,262.95),
        (68.30,72.30,75.95,81.05,84.80),rows,
        [(x,245.07+5.07*i) for x in (68.,74.2,81.3,87.71) for i in range(5)],
        upper_rows=(
            ((67.40,71.12,74.85,81.18,84.89),rows),
            ((88.56,),rows[2:]),((94.74,),rows[:3]),
            ((81.4,85.1),(239.36,242.72)),
            ((68.5,72.2,75.9,81.1,84.8,88.5,92.2),(286.85,289.78,292.45,296.92)),
        ),upper_serving=(COUNTER,X0,X1,0,BACK,4))
    _seats('东苑',F,(64.45,),rows[:-1])  # 西门内侧留出完整转身空间
    _seats('东苑',F,(68.3,72.,75.7,81.,84.7),(287.1,290.3))
    _seats('东苑',F,(68.3,72.,75.7,81.,84.7),(296.7,))

