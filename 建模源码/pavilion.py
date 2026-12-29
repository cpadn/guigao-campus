"""龙湖西南 F3 大将亭及东坡 YW 荷花亭。坐标单位为底图米。"""
from math import pi,sin,cos
from kit import Mesh,group,place,pt,ring,rect,mix,material,lettering
from plan import PAVILION,LOTUS,PARK_Z
import navdata as nav

DAJIANG=(-101.,155.7)
DAI=.155
FLUSH=.036
N=8
R=4.28
LEVEL=PARK_Z+.189
SPAN=2*R*sin(pi/N)
AP=R*cos(pi/N)

def post():
    b=Mesh()
    for z,r,h,r2,m in [(.044,.238,.088,.238,'Stone.Pearl'),(.109,.232,.053,.214,'Stone.Marble'),
                        (.177,.214,.086,.18,'Stone.Pearl'),(.236,.182,.034,.188,'Stone.Marble'),
                        (.312,.168,.112,.156,'Wood.Shadow'),(2.107,.157,3.517,.151,'Wood.Cedar'),
                        (3.405,.182,.127,.183,'Wood.Rose'),(3.481,.223,.063,.204,'Wood.Rail')]:
        b.cyl(0,0,z,r,h,m,12,r2)
    for k in range(3):
        b.box(0,0,3.571+k*.117,.437+.187*k,.337+.082*k,.119,'Wood.Cedar' if k%2 else 'Wood.Rose')
    b.beam((0,.08,3.424),(0,-.924,3.811),.175,.143,'Wood.Cedar')
    b.box(0,-.89,3.832,.185,.183,.22,'Wood.Rose')
    return b.data('亭柱 · 斗口与覆盆石础')

def bay():
    b=Mesh()
    L=SPAN
    for h,w,d,m in [(3.518,.177,.192,'Wood.Shadow'),(3.71,.102,.167,'Wood.Cedar'),
                    (3.936,.136,.183,'Wood.Rose'),(3.38,.063,.132,'Wood.Rail')]:
        b.box(0,0,h,L+.031,d,w,m)
    for j in range(7):
        b.box((j-3)*.464,0,3.825,.076,.113,.239,'Wood.Cedar')
    # 通长回纹花格和两头递减的挂落。留空的格口能透见背景。
    pitch=(L-.27)/16
    for i in range(17):
        x=(i-8)*pitch
        b.box(x,0,3.214,.028,.064,.318,'Wood.Cedar')
        if i!=16:
            b.box(x+pitch/2,0,3.208+(.036 if i%2 else -.036),pitch,.061,.023,'Wood.Rail')
            if i%2:
                b.box(x+pitch/2,0,3.286,.022,.056,.154,'Wood.Rail')
            else:
                b.box(x+pitch/2,0,3.134,.022,.056,.148,'Wood.Rail')
    for h in (3.059,3.351):b.box(0,0,h,L-.207,.082,.036,'Wood.Rail')
    for s in (-1,1):
        for j in range(3):
            w=(3-j)*pitch
            z=3.055-(j+1)*.134
            b.box(s*(8*pitch-.5*w),0,z,w,.063,.027,'Wood.Cedar')
            for k in range(4-j):
                b.box(s*(8-k)*pitch,0,z+.064,.027,.061,.135,'Wood.Cedar')
        b.beam((s*(L/2-.017),0,2.552),(s*(L/2-.673),0,3.054),.081,.076,'Wood.Rose')
    return b.data('檐下 · 中式回字挂落')

def bench(span=SPAN):
    b=Mesh()
    L=span-.166
    for x in [-L*.396,0,L*.396]:
        b.box(x,.169,.213,.106,.097,.426,'Wood.Rose')
        b.box(x,.169,.053,.142,.159,.106,'Stone.Pearl')
        b.box(x,.153,.391,.093,.544,.119,'Wood.Shadow')
    for j in range(5):
        b.box(0,-.03+j*.098,.478,L,.091,.074,'Wood.Cedar' if j%2 else 'Wood.Rail')
    b.box(0,.397,.441,L,.087,.135,'Wood.Rose')
    for i in range(17):
        x=L*(i/16-.5)
        b.tube((x,.005,.437),(x,-.18,.956),.037,'Wood.Cedar',5,smooth=False)
    b.box(0,-.168,.944,L+.05,.159,.089,'Wood.Rail')
    b.box(0,-.136,.831,L,.087,.05,'Wood.Rose')
    return b.data('美人靠 · 木条坐凳与斜靠背')

def roof(b,n,radius,base,rise,rotation=0):
    # 单道檐口，翼脊直达同一刹座。六角亭正南为一整开间。
    def loop(r):return ring(0,0,r,n,rotation+pi/n)
    e=loop(radius)
    u=loop(.12)
    k=loop(radius*.628)
    for i in range(n):
        p,q=e[i-1],e[i]
        c,d=k[i-1],k[i]
        a,t=u[i-1],u[i]
        segments=24
        for j in range(segments):
            s=j/segments;v=(j+1)/segments
            def point(t):return pt(mix(p,q,t),base+.159*abs(2*t-1)**3)
            p1=point(s);p2=point(v)
            q1=pt(mix(c,d,s),base+rise*.267);q2=pt(mix(c,d,v),base+rise*.267)
            a1=pt(mix(a,t,s),base+rise);a2=pt(mix(a,t,v),base+rise)
            b.patch([p1,p2,q2,q1],'亭瓦.红棕')
            b.patch([q1,q2,a2,a1],'亭瓦.红棕')
            b.patch([pt(p1,p1[2]-.137),pt(q1,q1[2]-.137),pt(q2,q2[2]-.137),pt(p2,p2[2]-.137)],'Wood.Shadow')
            b.beam(pt(p1,p1[2]-.073),pt(p2,p2[2]-.073),.089,.153,'Wood.Rose')
            b.beam(p1,p2,.059,.033,'Wood.Rail')
            if j%2==0:
                b.tube(pt(p1,p1[2]-.10),pt(q1,q1[2]-.122),.055,'Wood.Rose',6)
                b.tube(pt(q1,q1[2]-.122),pt(a1,a1[2]-.119),.043,'Wood.Rose',6)
            b.tube(p1,q1,.027,'亭瓦.筒瓦',5)
            b.tube(q1,a1,.024,'亭瓦.筒瓦',5)
        b.patch([pt(c,base+rise*.267-.133),pt(a,base+rise-.128),pt(t,base+rise-.128),pt(d,base+rise*.267-.133)],'Wood.Shadow')
        # 转角檩托接柱头和翼脊下皮；柱网与檐角共一条径向轴。
        ratio=(R if n==8 else 2.54)/radius
        x,y=p[0]*ratio,p[1]*ratio
        low=base-(.33 if n==8 else .22)
        high=base+.159+(rise*.267-.159)*(1-ratio)/.372-.113
        b.cyl(x,y,(low+high)/2,.166,high-low,'Wood.Rose',12,.208)
        tip=pt(p,base+.159)
        e1=(p[0]*1.024,p[1]*1.024,base+.196)
        e2=(p[0]*1.056,p[1]*1.056,base+.344)
        b.tube(tip,e1,.073,'Wood.Rose',8)
        b.tube(e1,e2,.069,'Wood.Rose',8,.024)
        b.tube(tip,pt(c,base+rise*.267+.016),.073,'Wood.Rose',8)
        b.tube(pt(c,base+rise*.267+.016),pt(a,base+rise),.067,'Wood.Rose',8,.042)
    top=base+rise
    b.cyl(0,0,top-.053,.181,.173,'Wood.Rose',16,.138)
    b.ball(0,0,top+.084,.097,'Wood.Cedar',12,7,(1,1,1.12))
    b.cyl(0,0,top+.201,.057,.123,'Wood.Rose',10,.014)

def pavilion():
    x,y=PAVILION
    b=Mesh()
    for name,h,r,d,m in [('亭基下缘',.043,5.399,.086,'Stone.Granite'),('亭基',.102,5.191,.044,'Stone.Pearl'),
                        ('亭基圈砖',.142,4.961,.068,'Paving.Rose'),('亭中',.182,4.72,.014,'Paving.Light')]:
        b.cyl(0,0,h,r,d,m,64)
        nav.deck(name,'landing',ring(x,y,r,64),PARK_Z+h+d/2)
    for i in range(48):
        a=i*2*pi/48
        b.beam((4.723*cos(a),4.723*sin(a),.178),(4.971*cos(a),4.971*sin(a),.178),.014,.008,'Paving.RedGap')
    for i in range(1,6):
        pts=ring(0,0,i*.772,8,pi/N)
        for p,q in zip(pts,pts[1:]+pts[:1]):
            b.beam(pt(p,.189),pt(q,.189),.017,.006,'Paving.Joint')
    roof(b,N,5.178,4.214,1.46)
    b.cyl(0,0,4.395,.539,.114,'Wood.Rail',8)
    b.cyl(0,0,4.294,.224,.139,'Light.Cornice',12)
    b.link('荷花亭 · 单檐八角攒尖及石铺地',x,y,PARK_Z)
    col,span,seat=post(),bay(),bench()
    for i in range(N):
        a=i*2*pi/N
        u,v=cos(a),sin(a)
        p=(x+R*cos(a+pi/N),y+R*sin(a+pi/N))
        place(col,'凉亭柱',*p,LEVEL,a+pi/N+pi/2)
        nav.disk('亭柱',*p,.232,PARK_Z,PARK_Z+4.103)
        q=(x+AP*u,y+AP*v)
        rot=a+pi*.5
        place(span,'花格挂落',*q,LEVEL,rot)
        if i in (1,4):
            w=SPAN*.5-.225
            nav.opening('凉亭东口' if i==1 else '凉亭西口',(q[0]+v*w,q[1]-u*w),(q[0]-v*w,q[1]+u*w),LEVEL,2.95)
        else:
            place(seat,'美人靠',*q,LEVEL,rot)
            nav.block('亭中坐凳',q[0]-.125*u,q[1]-.125*v,SPAN-.174,.652,PARK_Z+.145,PARK_Z+1.188,rot)
    nav.teleport('荷花亭',(x,y,LEVEL),(*LOTUS,PARK_Z+.48))

def lotus_paint():
    """B139–142、147、251。按画面重绘花瓣、花蕊、叶脉与花苞，贴图随模型内嵌。"""
    import bpy
    import numpy as np
    size=1536
    y,x=np.mgrid[-1:1:complex(size),-1:1:complex(size)].astype('f')
    paint=np.ones((size,size,4),'f')
    rgb=paint[:,:,:3]
    def shade(mask,t,dark,light):
        d=np.array(dark,'f')
        rgb[mask]=(d+(np.array(light,'f')-d)*np.clip(t[mask],0,1)[:,None])/255
    shade(x<2,.5+.37*y+.09*np.cos(10*x+4*y),(33,85,87),(164,202,207))
    for u,v,w,h,a in [(-.61,.38,.72,.41,.4),(.49,.44,.73,.43,2.8),
                       (.72,-.54,.63,.35,1.8),(-.41,-.52,.74,.48,1.1)]:
        X,Y=(x-u)/w,(y-v)/h
        phi=np.arctan2(Y,X)-a
        r=np.hypot(X,Y)
        vein=np.cos(29*phi+.9*r)
        shade((r<1+.036*np.sin(9*phi))&(np.cos(phi)<.987),
              .38+.29*Y+.16*np.sin(8*phi)+.23*vein**12+.12*r,(20,64,61),(141,188,109))
    def petal(u,v,a,length,width,light):
        X,Y=x-u,y-v
        t=(X*cos(a)+Y*sin(a))/length
        q=(-X*sin(a)+Y*cos(a))/width
        edge=4*t*(1-t)
        shade((q*q<edge**2*(.52+t))&(edge>0),
              .17+.7*t+.23*q+.056*np.cos(27*q-4*t),(163,47,85),light)
    for j in range(5):
        petal(-.44,-.85,1.11+.21*j,.46-.026*abs(j-2),.105,(255,170,137))
    for count,length,width,phase,col in [(11,.64,.195,.3,(255,169,202)),
                                          (8,.47,.146,.62,(255,224,235)),
                                          (6,.276,.095,.13,(255,247,235))]:
        for j in range(count):
            a=phase+2*pi*j/count
            petal(-.07,.19,a,length*(.85+.19*cos(2*a)),width,col)
    r=np.hypot(x+.07,y-.19)
    shade(r<.118,.6+.32*np.cos(47*np.arctan2(y-.19,x+.07)),(196,93,19),(255,235,136))
    shade(r<.072,r*12,(255,238,137),(243,178,62))
    for u,v in ring(-.07,.19,.045,9):
        rgb[(x-u)**2+(y-v)**2<.00005]=(.58,.34,.08)
    # 分幅细缝只落在颜色层，不抬高几何。
    rgb[(abs((x+.2)%.4-.2)<.001)|(abs((y+.2)%.4-.2)<.001)]*=.82
    image=bpy.data.images.new('荷花圆坪彩绘',width=size,height=size,alpha=False)
    image.pixels.foreach_set(paint.ravel())
    image.update()
    image.pack()
    mat=material('Lotus.Paint','ffffff',.235)
    nodes=mat.node_tree.nodes
    tex=nodes.new('ShaderNodeTexImage')
    tex.image=image
    mat.node_tree.links.new(tex.outputs['Color'],nodes.get('Principled BSDF').inputs['Base Color'])

def mosaic():
    x,y=LOTUS
    r=3.108
    lotus_paint()
    b=Mesh()
    rim=ring(0,0,r,128)
    b.loft([pt(p,-.012) for p in rim],[pt(p,FLUSH) for p in rim],'Stone.Pearl',cap=False)
    b.flat(ring(0,0,r,128),FLUSH,'Lotus.Paint')
    obj=b.link('荷花圆坪 · 齐平彩绘',x,y,PARK_Z)
    mesh=obj.data
    uv=mesh.uv_layers.new()
    for loop in mesh.loops:
        u,v,_=mesh.vertices[loop.vertex_index].co
        uv.data[loop.index].uv=(.5+u/(2*r),.5+v/(2*r))
    nav.deck('荷花拼花','landing',ring(x,y,r,128),PARK_Z+FLUSH)
    a=Mesh()
    slabs=[(.041,.599,.364,.082,'Stone.Granite'),(.096,.573,.341,.039,'Stone.Pearl')]
    for h,w,d,k,mat in slabs:
        a.box(0,0,h,w,d,k,mat)
    # 灰岩承脚和磨边面石共用一个实例。用细石条填实底座与面石之间的收口。
    a.box(0,0,.079,.581,.348,.013,'Stone.Slate')
    for sy in (-1,1):
        a.box(0,sy*.141,.116,.519,.009,.001,'Stone.Granite')
    for j in (-1,0,1):
        a.box(j*.079,0,.116,.006,.212,.001,'Paving.Joint')
    dz=FLUSH-.1165
    data=a.data('汀步石')
    steps=[]
    for side in (-1,1):
        for j in range(6):
            X=x-.497+side*.399-.08*j+.142*sin(j)
            Y=y-3.388-.519*j+.121*side
            angle=side*.057+j*.023
            place(data,'错列汀步',X,Y,PARK_Z+dz,angle)
            steps.append((X,Y))
            nav.surface('汀步','step',[[pt(p,PARK_Z+FLUSH if h>.05 else PARK_Z+dz+h+k/2) for p in rect(X,Y,w,d,angle)] for h,w,d,k,_ in slabs])
    nav.teleport('荷花坪汀步',(*steps[-1],PARK_Z+FLUSH),(*LOTUS,PARK_Z+.46))
    nav.teleport('荷花坪边',(x-1.91,y-4.86,PARK_Z),(*PAVILION,PARK_Z+1.95))
    return steps
def vessel():
    '''A038 正中方鼎。匾从右往左读，台座自上而下。'''
    x,y=DAJIANG
    b=Mesh()
    bronze='大将亭.青铜'
    wood='Wood.Shadow'
    gold='Gold.Bronze'
    def square(w,z):
        return [pt(p,z) for p in rect(0,0,w,w)]
    b.box(0,0,.085,.94,.94,.17,wood)
    b.box(0,0,.19,.888,.888,.06,'Wood.Rose')
    b.loft(square(.84,.22),square(.697,1.18),'Wood.Rose')
    b.box(0,0,1.234,.796,.796,.11,wood)
    b.box(0,0,1.316,.724,.724,.054,'Wood.Rose')
    for z,w in ((.086,.94),(1.23,.796)):
        for u in (-1,1):
            for v in (-1,1):
                b.box(u*(w/2-.032),v*(w/2-.032),z,.078,.078,.094,gold)
    for u in (-1,1):
        b.beam((u*.174,-.416,.34),(u*.174,-.364,1.04),.016,.016,gold)
    for z in (.34,1.04):
        b.box(0,-.42+.074*(z-.22)-.006,z,.36,.014,.018,gold)
    for i,ch in enumerate('鼎盛千秋'):
        z=.946-i*.168
        lettering(ch,x,y-.42+.074*(z-.22)-.008,DAI+z,.14,.14,.021,font='simhei.ttf')
    # 四足、收腹、凸棱、乳钉和两只立耳。
    for u in (-1,1):
        for v in (-1,1):
            X,Y=u*.192,v*.192
            b.cyl(X,Y,1.49,.041,.305,bronze,12,.062)
            for z in (1.365,1.564):
                b.cyl(X,Y,z,.063,.024,'Lake.Bronze',12)
        for v in (-1,1):
            b.box(u*.232,v*.132,2.015,.049,.044,.201,bronze)
        b.box(u*.232,0,2.109,.049,.305,.049,bronze)
    b.loft(square(.48,1.622),square(.59,1.918),bronze)
    for z,w in ((1.634,.507),(1.887,.594),(1.931,.634)):
        b.box(0,0,z,w,w,.036,'Lake.Bronze')
    for i in range(4):
        a=i*pi/2
        for u in (-.211,0,.211):
            b.box(u*cos(a)+.275*sin(a),u*sin(a)-.275*cos(a),1.772,.036,.082,.258,bronze,a)
            for z in (1.691,1.775,1.856):
                b.ball(u*cos(a)+.318*sin(a),u*sin(a)-.318*cos(a),z,.026,'Lake.Bronze',8,5)
    b.link('鼎盛千秋 · 青铜方鼎与四棱台座',x,y,DAI)
    nav.block('大将亭 · 方鼎',x,y,.96,.96,DAI,DAI+2.14)

def garden():
    from lakeside import bricks,red_walk
    from plan import arc
    x,y=DAJIANG
    # A039、138–141 和 B211。环带接南口、桥侧绕石小径。
    outer=ring(x,y,4.35,72)
    inner=ring(x,y,2.95,72)
    bricks('大将亭环径',inner+inner[:1],outer+outer[:1],.061,10)
    south=[(x,146.6),(x,149.1),(x,151.55)]
    circle=ring(x,y,3.65,36,-pi/2)
    west=[(-112.45,146.6),(-112.68,150.22),(-111.1,154.21),(-108.1,157.2),circle[23]]
    red_walk('大将亭南口红砖径',south,1.79,.052)
    red_walk('大将亭置石曲径',west,1.54,.052)
    b=Mesh()
    for X,Y,r in [(-106.57,153.91,1.42),(-105.61,151.99,.58),(-104.48,151.62,.39)]:
        def contour(k,h):
            return [(X+r*(u+.11*v+.07*h),Y+r*(v*.77+.09*h),r*h)
                    for u,v in ring(0,0,k,9,.28)]
        base=contour(.94,-.09)
        for k,h in [(1,.48),(.76,.97),(.38,1.12)]:
            top=contour(k,h)
            b.loft(base,top,'Stone.Silt' if r<1 else 'Stone.Slate',cap=False)
            base=top
        b.patch(base,'Stone.Granite')
        nav.disk('亭畔置石',X,Y,r,-.1,r*1.14)
    b.link('一桥东侧 · 亭畔置石')
    # 两块红框宣传栏只表现可辨的分栏及色块。
    b=Mesh()
    for u in (-1.53,1.53):
        b.box(u,0,.989,.115,.14,1.978,'Red.Ceremony')
    b.box(0,0,1.29,3.18,.108,1.38,'Red.Ceremony')
    for u in (-.66,.66):
        b.box(u,-.059,1.28,1.28,.018,1.042,'Stone.Marble')
        b.box(u,-.072,1.728,1.24,.014,.116,'Red.Rib')
        for j in range(3):
            b.box(u+(j-1)*.408,-.074,1.37,.373,.012,.372,'Stone.Pearl')
    data=b.data('亭畔红框宣传栏')
    for X,Y,a in [(-96.18,149.94,.29),(-89.54,161.6,1.23)]:
        place(data,'大将亭宣传栏',X,Y,0,a)
        nav.block('大将亭宣传栏',X,Y,3.2,.17,0,2,a)
    nav.routes({'礼仪横街至大将亭观鼎':south+[(x,y-1.36)],
                '一桥东侧绕石至大将亭':arc(west,2.49)+circle[24:]+[circle[0],(x,y-1.36)],
                '大将亭环径':circle+circle[:1]})
    nav.teleport('大将亭',(x,y-3.65,.061),(x,y,DAI+1.71))

def dajiang():
    x,y=DAJIANG
    group('09B 龙湖西南 · 大将亭')
    material('大将亭.青铜','514633',.37,.72,48)
    material('大将亭.朱柱','812e22',.38,.06,28)
    b=Mesh()
    b.cyl(0,0,.071,3.08,.158,'Paving.Warm',96)
    # 菱形方砖在圆边裁切，圆台外沿不伸出砖角。
    for i in range(-6,7):
        for j in range(-6,7):
            poly=rect((i-j)*.36,(i+j)*.36,.504,.504,pi/4)
            if min(u*u+v*v for u,v in poly)>3.08**2:continue
            if max(u*u+v*v for u,v in poly)>3.08**2:
                for a in range(96):
                    u,v=cos((a+.5)*pi/48),sin((a+.5)*pi/48)
                    def margin(p):return 3.08*cos(pi/96)-u*p[0]-v*p[1]
                    clipped=[]
                    for p,q in zip(poly,poly[1:]+poly[:1]):
                        d,e=margin(p),margin(q)
                        if d>=0:clipped.append(p)
                        if (d<0)!=(e<0):clipped.append(mix(p,q,d/(d-e)))
                    poly=clipped
            if len(poly)>2:b.flat(poly,DAI,'Stone.Marble' if (i+j)%2 else 'Paving.Light')
    nav.deck('大将亭菱花圆台','landing',ring(x,y,3.08,96),DAI)
    radius=2.54
    ap=radius*cos(pi/6)
    seat=bench(radius)
    for i in range(6):
        a=i*pi/3
        u,v=sin(a),-cos(a)
        X,Y=radius*cos(a-pi/3),radius*sin(a-pi/3)
        for z,r,h,r2 in [(.045,.238,.09,.265),(.131,.265,.082,.245),(.19,.245,.036,.206)]:
            b.cyl(X,Y,DAI+z,r,h,'Stone.Granite',20,r2)
        b.cyl(X,Y,DAI+1.654,.161,2.9,'大将亭.朱柱',20,.156)
        nav.disk('大将亭朱柱',x+X,y+Y,.266,DAI,DAI+3.11)
        for z,h in [(2.69,.109),(2.94,.104),(3.088,.154)]:
            b.box(ap*u,ap*v,DAI+z,radius,.16,h,'Wood.Rose',a)
        for j in range(-2,3):
            b.box(ap*u+j*.476*cos(a),ap*v+j*.476*sin(a),DAI+2.81,.054,.112,.18,'Wood.Cedar',a)
        if i:
            place(seat,'大将亭美人靠',x+ap*u,y+ap*v,DAI,a)
            nav.block('大将亭美人靠',x+(ap-.125)*u,y+(ap-.125)*v,radius-.16,.666,DAI,DAI+1.,a)
        else:
            nav.opening('大将亭南口',(x-1,y-ap),(x+1,y-ap),DAI,2.515)
    b.box(0,-ap-.119,DAI+2.767,1.182,.106,.502,'Wood.Shadow')
    for h in (2.539,2.995):
        b.box(0,-ap-.175,DAI+h,1.15,.021,.026,'Wood.Rose')
    lettering('大将亭'[::-1],x,y-ap-.182,DAI+2.767,.977,.336,.029)
    roof(b,6,3.49,DAI+3.29,1.12,-pi/2)
    b.link('大将亭 · 六角单檐、鼓础朱柱与菱花圆台',x,y)
    vessel()
    garden()

def build():
    material('亭瓦.红棕','78372e',.55,.035,44)
    material('亭瓦.筒瓦','904637',.53,.04,38)
    dajiang()
    group('10 东苑交界高坡 · 荷花亭')
    pavilion()
    stones=mosaic()
    from hillside import build_park
    build_park(stones,LEVEL)
