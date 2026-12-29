"""主路两直梁桥与 R3 远端北支路。面层按相同对角线写 GLB / 通行三角网。"""
from math import dist,pi,sin,cos,atan2
from kit import Mesh,place,group,pt,rect,mix
from details import panels,lamp
from foliage import tree
from plan import BRIDGES,PIERS,lengths,offset,WATER
import navdata as nav

def build_bridge(name,w,rise,line):
    b=Mesh()
    d=lengths(line)
    L=d[-1]
    main=w>12
    span=w/2
    walk=1.98 if main else 1.46
    inner=span-walk
    median=.82 if main else 0
    # 桥头与接线路面同为 0，路缘石与步道在头尾 4 米降至地面
    # 坡段与水平梁在墩顶相交，连续微坡接原有路口。
    piers=PIERS[name]
    height=[rise*min(t/d[piers[0]],1.,(L-t)/(L-d[piers[-1]])) for t in d]
    height[-1]=0.
    # 头尾用与引道路肩相同的平滑断面，首末横断面与车行道同标高。
    lip=[]
    for t in d:
        u=min(1.,t/4,(L-t)/4)
        lip.append(.156*u*u*(3-2*u))
    def path(k,lift=0):
        return [pt(v,h+lift*cap) for v,h,cap in zip(offset(line,k),height,lip)]
    def strip(left,right,m,thickness=0,top=True):
        a,c=left,right
        faces=[]
        for i in range(1,len(line)):
            q=[a[i-1],c[i-1],c[i],a[i]]
            if thickness:
                r=[pt(p,p[2]-thickness) for p in q]
                for j in range(4):
                    if j==0 and i>1:continue
                    if j==2 and i<len(line)-1:continue
                    k=(j+1)%4
                    b.patch([r[j],r[k],q[k],q[j]],m)
                b.patch(r[::-1],m)
            if top:
                b.patch([q[0],q[1],q[2]],m)
                b.patch([q[0],q[2],q[3]],m)
                faces.append(q)
        return faces
    # 主梁、明露白色侧挑、横隔梁、墩柱
    strip(path(span),path(-span),'Stone.Pearl',.827,False)
    for k in range(-2,3):
        h=.224*k*w*.77
        p=path(h)
        for a,c in zip(p,p[1:]):
            b.beam(pt(a,a[2]-.978),pt(c,c[2]-.978),.453,.458,'Stone.Granite')
    for i in piers:
        x,y=line[i]
        u,v=line[i+1]
        a=atan2(v-y,u-x)
        z=height[i]-.83
        b.box(x,y,z-.306,1.564,w-1.47,.65,'Stone.Pearl',a)
        b.box(x,y,z-.731,1.43,w-2.1,.24,'Stone.Granite',a)
        for k in [-1,1]:
            xx=x-k*sin(a)*w*.225; yy=y+k*cos(a)*w*.225
            b.box(xx,yy,(WATER-1.94+z)/2,1.372,2.27,z-WATER+.84,'Stone.Pearl',a)
            b.box(xx,yy,z-.976,1.621,2.64,.329,'Stone.Granite',a)
            b.box(xx,yy,WATER-.022,1.505,2.406,.41,'Stone.Granite',a)
    faces=[]
    # IMG_6533、8785 蓝白弧肋、白缘绿岛、浅灰条石和中段盲道。
    if main:
        faces+=strip(path(inner),path(median),'Asphalt')
        faces+=strip(path(-median),path(-inner),'Asphalt')
        faces+=strip(path(median,1),path(-median,1),'Grass.Hill',.167)
        for s in (-1,1):
            a,c=sorted([s*median,s*(median-.14)])
            strip(path(c,1.155),path(a,1.155),'Bridge.White',.194)
            for v in (s*(median+.19),s*(inner-.145)):
                # 离缘白实线，独立平面略高于沥青。
                strip([pt(t,t[2]+.005) for t in path(v+.054)],
                      [pt(t,t[2]+.005) for t in path(v-.054)],'Bridge.White')
        island=path(0,1)
        nav.barrier(name+'绿化中带',island[1:-1],median,-.1,rise+.37)
        if name=='龙湖1桥':
            # 图中为新植小树，未封闭的树冠不挡两侧车道。
            for j,i in enumerate(range(2,len(line)-2,3)):
                x,y,z=island[i]
                tree(x,y,z,.47+.047*cos(i),j,False)
                for k in range(3):
                    t=2*pi*k/3
                    b.tube((x+.51*cos(t),y+.51*sin(t),z),(x+.07*cos(t),y+.07*sin(t),z+1.41),.029,'Wood.Shadow',6)
                b.cyl(x,y,z+1.39,.098,.088,'Metal.Iron',9)
            for i in range(1,len(line)-2):
                for k in range(3):
                    x,y,z=mix(island[i],island[i+1],(k+.5)/3)
                    b.ball(x+.16*sin(i+k),y,z+.084,.297,'Leaf.Moss' if (k+i)%2 else 'Leaf.Olive',7,4,(1.28,1.73,.63))
    else:
        faces+=strip(path(inner),path(-inner),'Asphalt')
    for s in (-1,1):
        a,c=sorted([s*inner,s*span])
        faces+=strip(path(c,1),path(a,1),'Bridge.Paver',.173)
        for k,t in [(span-.145,.306),(inner+.083,.174)]:
            v=s*k
            strip(path(v+t*.5,1.11),path(v-t*.5,1.11),'Bridge.Curb',.209)
        # 步道拼缝沿法向分段
        aa=path(s*(inner+.155),1); cc=path(s*(span-.277),1)
        for i in range(len(line)-1):
            for j in range(5):
                p=mix(aa[i],aa[i+1],j/5)
                q=mix(cc[i],cc[i+1],j/5)
                b.beam(p,q,.012,.008,'Bridge.Rib')
        for f in ((.24,.42,.66,.82) if main else (.33,.67)):
            for i in range(len(line)-1):
                u=mix(aa[i],cc[i],f)
                v=mix(aa[i+1],cc[i+1],f)
                b.beam(u,v,.012,.007,'Bridge.Rib')
        if main:
            for k in range(5):
                row=path(s*(inner+.83+k*.069),1)
                for p,q in zip(row,row[1:]):
                    b.beam(pt(p,p[2]+.005),pt(q,q[2]+.005),.029,.013,'Bridge.Rib')
        rail=path(s*(span-.144),1.08)
        panels(rail,'bridge',s)
        nav.barrier(name+'外侧蓝白栏杆',rail,.136,-2.97,3.56)
        for i in (0,len(line)-1):
            p=rail[i]
            x,y,z=p
            b.box(x,y,z+.383,.367,.352,.883,'Metal.White')
            b.box(x,y,z+.847,.414,.414,.131,'Metal.Blue')
            b.box(x,y,z+.952,.328,.328,.069,'Metal.White')
        if name=='龙湖1桥':
            # B335 栏内悬牌，留出蓝柱和上扶手。内容不清，保留分栏色块。
            for i in range(8,23):
                p,q=rail[i:i+2]
                u,v=mix(p,q,.08),mix(p,q,.92)
                x,y,h=mix(u,v,.5)
                a=atan2(v[1]-u[1],v[0]-u[0])
                def card(dx,dy,z,w,d,height,m):
                    dy*=-s
                    b.box(x+dx*cos(a)-dy*sin(a),y+dx*sin(a)+dy*cos(a),h+z,w,d,height,m,a)
                width=dist(u[:2],v[:2])
                card(0,.042,.545,width,.035,.684,'Bridge.White')
                card(0,.066,.814,width*.985,.016,.103,'Metal.Teal' if i%3 else 'Red.Silk')
                for j in range(3):
                    card((j-1)*width*.302,.066,.50,width*.255,.017,.382,('Stone.Gold','Bridge.Paver','Leaf.Spring')[(i+j)%3])
        # 车道灯靠栏杆，留出完整净行宽
        p=path(s*(span-(.638 if main else .45)),1)
        ids=[3,len(line)//2,len(line)-4] if main else [4,len(line)-5]
        for i in ids:
            a=atan2(line[i+1][1]-line[i][1],line[i+1][0]-line[i][0])+pi/2
            lamp(*p[i],a,1.04 if main else .94)
        # 侧壁上部白梁与下部泄水管
        behind=path(s*(span-.047))
        for p,q in zip(behind,behind[1:]):
            b.beam(pt(p,p[2]-.208),pt(q,q[2]-.208),.161,.594,'Metal.White')
            b.tube(pt(p,p[2]-.744),pt(q,q[2]-.744),.064,'Metal.Zinc',7)
        if name=='龙湖1桥':
            edge=path(s*(span+.058))
            for p,q in zip(edge,edge[1:]):
                b.beam(pt(p,p[2]-.398),pt(q,q[2]-.398),.064,.087,'Light.LakeArc')
        for i in range(1,len(line),3):
            p=behind[i]
            b.box(p[0],p[1],p[2]-.624,.141,.122,.481,'Metal.White')
    b.link(name+' · 直梁、分隔带与墩梁')
    nav.surface(name,'bridge',faces)
    lane=path(-.482*span)
    data=dict(name=name,role='main' if main else 'auxiliary',width=nav.metric(w),
              length=nav.metric(L),piers=nav.path2([line[i] for i in piers]),rise=nav.metric(rise),centerline=nav.path3(path(0,1 if main else 0)),
              drive=nav.path3(lane),drives=[nav.path3(path(sign*.482*span)) for sign in (-1,1)],
              medianWidth=nav.metric(2*median),sidewalkWidth=nav.metric(walk),heads=nav.path3([(*line[0],0),(*line[-1],0)]),
              edges=[nav.path3(path(a*(span-.144),1)) for a in (-1,1)])
    nav.info['bridges'].append(data)
    # 沿实际桥面横断面建立穿越两端接缝的连续步行线，避开栏杆和灯座。
    for side,label in ((-1,'右'),(1,'左')):
        row=offset(line,side*(span-(1.374 if main else 1.086)))
        def runout(a,b):
            return mix(a,b,-1.45/dist(a,b))
        nav.routes({name+label+'侧步道连引板':[runout(row[0],row[1]),*row,runout(row[-1],row[-2])]})
    if main:
        nav.teleport(name+'桥头',lane[1],(*lane[len(line)//2][:2],rise+1.65))
        view=path(-span+1.292,1)[len(line)//2]
        nav.teleport(name+'观景点',view,(-42,274,.06))
def build():
    group('07 龙湖 · 双主梁桥及北支路')
    for spec in BRIDGES:build_bridge(*spec)
