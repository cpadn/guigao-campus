"""建筑和场地共享构件。局部立面朝 -Y，玻璃面比面框后退。"""
from math import sin, cos, pi, hypot, atan2, ceil, dist
from functools import lru_cache
from kit import Mesh, pt, rect, ring, mix, place

def pane(b,x,y,z,w,h,cols=2,glass='Glass.Window',frame='Metal.Frame',transom=.69,th=.068,split=False):
    """y 为玻璃外表面，前方是真实挤出窗框。z 取净窗底。"""
    b.box(x,y+.032,z+h*.5,w,.064,h,glass)
    for i in range(cols+1):
        xx=x-w/2+th*.5+(w-th)*i/cols
        b.box(xx,y-.046,z+h*.5,th if i in (0,cols) else th*.69,.11,h,frame)
    for zz in [z+th*.5,z+h*transom,z+h-th*.5]:
        b.box(x,y-.055,zz,w,.12,th,frame)
    if split:
        b.box(x,y-.061,z+.28*h,w,.11,.05,frame)
    b.box(x,y-.085,z-.032,w+.112,.24,.066,'Stone.Granite')

def recess(b,x,y,z,w,h,cols=3,glass='Glass.Window',trim='Wall.Honey',depth=.27,transom=.7):
    """在结构后墙前的独立隔墩与窗楣，不用贴一幅矩形代替凹口。"""
    pane(b,x,y+depth,z,w,h,cols,glass,transom=transom)
    for u in (-1,1):
        b.box(x+u*(w/2+.057),y+depth*.5,z+h/2,.114,depth+.06,h+.05,trim)
        b.box(x+u*(w/2+.022),y+.09,z+h/2,.045,.19,h,'Wall.Light')
    b.box(x,y+.5*depth,z+h+.058,w+.23,depth+.09,.116,trim)
    b.box(x,y+depth*.44-.055,z-.063,w+.32,depth+.25,.126,'Wall.Light')
    b.box(x,y-.064,z-.137,w+.18,.12,.038,'Wall.Reveal')

def layered_cap(b,x,y,z,w,d,reach=.72,m='Wall.Ivory'):
    """由承托、两级浅色挑檐、暗色滴水、压顶组成，z 从下口起。"""
    for dz,u,h,mat in [(0,.08,.12,'Wall.Light'),(.12,.27,.16,m),(.28,.56,.13,'Stone.Slate'),
                       (.41,.88,.17,m),(.58,1,.075,'Tile.Grey'),(.655,.94,.07,'Stone.Pearl')]:
        b.box(x,y,z+dz+h/2,w+2*u*reach,d+2*u*reach,h,mat)

def hip(b,x,y,z,w,d,h,inset=None,mat='Tile.Clay',ribs=.24,top=.18,well=False):
    """四坡屋面、斜脊、瓦垄和屋脊；inset 较小时留出中央平顶。"""
    k=min((min(w,d)-top)*.5, inset if inset is not None else 1e6)
    p=rect(x,y,w,d)
    q=rect(x,y,w-2*k,d-2*k)
    a=[pt(t,z) for t in p]
    c=[pt(t,z+h) for t in q]
    b.loft(a,c,mat,False)
    b.box(x,y,z-.066,w,d,.132,'Tile.Grey')
    b.box(x,y,z+.01,w-.09,d-.09,.074,'Tile.Red')
    if not well:b.flat(q,z+h,'Tile.Red')
    for i in range(4):
        j=(i+1)%4
        b.tube(a[i],c[i],.092,'Tile.Ridge',7)
        b.tube(c[i],c[j],.086,'Tile.Ridge',7)
        # 平行瓦垄在斜脊处截短。
        if not ribs: continue
        L=dist(p[i],p[j])
        count=max(2,round(L/ribs))
        for r in range(1,count):
            t=r/count
            A=mix(a[i],a[j],t)
            run=min(t*L,(1-t)*L,k)
            vec=((-1 if i==1 else 1 if i==3 else 0)*run,(1 if i==0 else -1 if i==2 else 0)*run,h*run/k)
            B=tuple(f+g for f,g in zip(A,vec))
            # 折线三角截面，小尺度仍能捕光。
            u=.028 if i in (0,2) else 0
            v=.028 if i in (1,3) else 0
            mid=[(a1,b1,c1+.026) for a1,b1,c1 in (A,B)]
            for side in (-1,1):
                edge=[(a1+side*u,b1+side*v,c1+.002) for a1,b1,c1 in (A,B)]
                pts=[edge[0],edge[1],mid[1],mid[0]]
                b.patch(pts if (i in (0,1))==(side==1) else pts[::-1],'Tile.Ridge')
    if not well and inset is not None and min(w,d)-2*k>1:
        b.box(x,y,z+h+.03,w-2*k-.08,d-2*k-.08,.052,'Stone.Pearl')

@lru_cache(None)
def pillar(height,width=1.06):
    """方柱。收分的柱身、凹缝竖肋、石柱础与分层柱头。"""
    b=Mesh()
    w=width; h=height
    for z,k,t,m in [(0,1.33,.15,'Stone.Granite'),(.15,1.26,.16,'Stone.Marble'),
                    (.31,1.1,.1,'Wall.Light'),(.41,1.15,.08,'Wall.Ivory'),
                    (h-.68,1.04,.085,'Stone.Pearl'),(h-.595,1.14,.115,'Wall.Ivory'),
                    (h-.48,1.21,.08,'Wall.Light'),(h-.4,1.36,.25,'Wall.Ivory'),
                    (h-.15,1.47,.15,'Stone.Marble')]:
        b.box(0,0,z+t*.5,k*w,k*w,t,m)
    b.loft([pt(p,.49) for p in rect(0,0,w,w)],[pt(p,h-.68) for p in rect(0,0,w*.941,w*.941)],'Wall.Light')
    for i in range(4):
        a=i*pi/2
        for j in range(-3,4):
            x=j*w*.135
            p=rect(x*cos(a)+w*.5*sin(a),x*sin(a)-w*.5*cos(a),.091*w,.036,a)
            q=[(u*.941,v*.941) for u,v in p]
            b.loft([pt(t,.49) for t in p],[pt(t,h-.68) for t in q],'Wall.Ivory')
    return b.data('门廊 · 方柱 %.2f'%height)

@lru_cache(None)
def streetlight():
    b=Mesh()
    b.box(0,0,.048,.39,.39,.096,'Stone.Basalt')
    b.cyl(0,0,.16,.181,.15,'Metal.Iron',12,.153)
    b.cyl(0,0,.57,.148,.74,'Metal.Black',12,.113)
    b.cyl(0,0,2.63,.103,3.45,'Metal.Iron',12,.073)
    for z,r in [(.88,.126),(.96,.116),(4.28,.11),(4.38,.103)]:
        b.cyl(0,0,z,r,.065,'Metal.Frame',12)
    # U15 两列白色透光孔贴在锥形灯杆两面，沿杆身逐渐收分。
    for k in range(12):
        h=2.46+k*.132
        r=.103-.03*(h-.905)/3.45
        for a in (.29,-.29,pi+.29,pi-.29):
            center=((r+.002)*sin(a),-(r+.002)*cos(a))
            b.patch([(center[0]+.020*cos(a)*cos(i*pi/4),center[1]+.020*sin(a)*cos(i*pi/4),
                      h+.021*sin(i*pi/4)) for i in range(8)],'Light.Pole')
    for side in (-1,1):
        b.tube((0,0,4.29),(side*.18,0,4.74),.046,'Metal.Black',8,.04)
        b.tube((side*.18,0,4.74),(side*.46,0,5.1-side*.07),.04,'Metal.Black',8,.03)
    b.tube((0,.04,4.34),(.12,.04,5.10),.025,'Metal.Black',8)
    start=len(b.v)
    b.ball(0,0,5.11,1,'Metal.White',14,6,(.77,.225,.072))
    b.ball(0,0,5.065,1,'Light.Street',12,4,(.653,.187,.041))
    b.v[start:]=[(x,y,z-.153*x) for x,y,z in b.v[start:]]
    return b.data('路灯 · 分叉双臂扁灯头')
def lamp(x,y,z=0,a=0,scale=1):
    import navdata as nav
    place(streetlight(),'分叉路灯',x,y,z,a,(scale,scale,scale))
    nav.disk('路灯',x,y,.156*scale,z-.1,z+4.8*scale)

@lru_cache(None)
def railing(style='bank'):
    """标准节长 2.5 m，含一端柱。沿局部 X，安装时按真实段长缩放。"""
    b=Mesh()
    L=2.5
    if style=='bridge':
        for i in range(15):
            x=L*i/15
            m='Metal.Blue' if i==0 else 'Metal.White'
            w=.089 if i==0 else .024
            # 立杆按一条弯曲四棱截面放样，段间不重复封口。
            def at(t):
                return [pt(p,.092+1.038*t) for p in rect(x,.136*sin(t*pi),w,w)]
            for j in range(4):
                b.loft(at(j/4),at((j+1)/4),m,False)
        for z,r,m in [(.115,.043,'Metal.White'),(.986,.035,'Metal.White'),(1.131,.066,'Metal.White')]:
            b.tube((0,0,z),(L,0,z),r,m,8)
        b.box(0,.01,.09,.19,.23,.18,'Metal.Blue')
        b.box(0,0,1.134,.144,.158,.137,'Metal.Blue')
    else:
        black='Metal.Iron'
        b.box(0,0,.575,.099,.099,1.15,black)
        for z,w,h in [(.065,.193,.13),(.16,.136,.076),(1.132,.148,.086),(1.208,.092,.066)]:
            b.box(0,0,z,w,w,h,'Metal.Black')
        b.ball(0,0,1.295,.087,black,10,6)
        for z,h in [(.145,.04),(.981,.044),(1.113,.048)]:
            b.box(1.25,0,z,L,.045,h,black)
        for i in range(1,18):
            tall=i in (6,12)
            b.box(L*i/18,0,.561 if not tall else .572,.021 if not tall else .041,.029 if not tall else .041,
                  .84 if not tall else 1.093,black)
    return b.data('分节护栏 · '+style)
def panels(line,style='bank',outward=1):
    """line 含 z。在坡段按切线倾斜，立柱宽度随分节微调。"""
    template=railing(style)
    if style=='bank':
        x,y,z=line[-1]
        end=Mesh()
        end.box(x,y,z+.575,.104,.104,1.15,'Metal.Iron')
        end.box(x,y,z+.076,.193,.193,.152,'Metal.Black')
        end.box(x,y,z+1.14,.151,.151,.085,'Metal.Black')
        end.cyl(x,y,z+1.197,.059,.142,'Metal.Iron',8)
        end.ball(x,y,z+1.295,.087,'Metal.Iron',10,6)
        end.link('岸栏 · 球头收柱')
    for p,q in zip(line,line[1:]):
        length=dist(p,q)
        k=max(1,round(length/2.5))
        for i in range(k):
            a,b=mix(p,q,i/k),mix(p,q,(i+1)/k)
            if outward<0:a,b=b,a
            dx,dy,dz=[v-u for u,v in zip(a,b)]
            o=place(template,'桥栏' if style=='bridge' else '临水栏杆',*a,atan2(dy,dx),(length/k/2.5,1,1))
            o.rotation_euler[1]=-atan2(dz,hypot(dx,dy))
