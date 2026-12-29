"""汇德楼东北至东苑的高草坡、两条红砖坡、接岸石级及实拍草坡字。"""
from math import pi,cos,sin,atan2,dist,ceil
from random import Random
from mathutils import Matrix,Vector
from plan import (PARK_Z,PARK_PATHS,PARK_WEST,PARK_TOP,PARK_UP,PARK_DOWN,PAVILION,LOTUS,
                  SHORE,offset,lengths)
from kit import Mesh,group,place,pt,mix,rect,lettering
from details import lamp
from foliage import tree,flowering_spray,rush,bush
from terrain import height_at
from lakeside import red_walk
import navdata as nav

def ramp(name,path,width,levels):
    """顺弯道排砖，同一横断面的路缘和路基共标高。"""
    b=Mesh()
    rng=Random(405)
    course=0
    def side(sign):
        return [pt(p,h+.041) for p,h in zip(offset(path,sign*width/2),levels)]
    left,right=side(1),side(-1)
    faces=[]
    for i in range(1,len(path)):
        a,c=left[i-1],right[i-1]
        u,v=left[i],right[i]
        # 按同一条 0-2 对角线，避免扭曲四边形插值分歧。
        faces.append([a,c,v,u])
        for tri in ((a,c,v),(a,v,u)):
            b.patch([pt(p,p[2]-.007) for p in tri],'Paving.RedGap')
        for p,q in ((a,u),(v,c)):
            b.patch([pt(p,p[2]-.181),pt(q,q[2]-.181),q,p],'Stone.Slate')
            b.beam(pt(p,p[2]-.058),pt(q,q[2]-.058),.142,.165,'Stone.Slate')
            # 图 15 的浅灰条石压边，随坡逐节分缝，与砖路同一断面。
            b.beam(pt(p,p[2]+.018),pt(q,q[2]+.018),.158,.019,'Stone.Slate')
            b.beam(pt(mix(p,q,.004),p[2]+.028),pt(mix(p,q,.996),q[2]+.028),.158,.018,'Stone.Pearl')
        n=max(2,round(dist(path[i-1],path[i])/.139))
        across=round(width/.281)
        def tile(s,t):
            # 按导航的 a-v 对角线作重心插值，急弯的内外砖口也不翘起。
            return tuple(x*(1-max(s,t))+y*max(0,s-t)+z*min(s,t)+w*max(0,t-s)
                         for x,y,z,w in zip(a,c,v,u))
        for j in range(n):
            t0,t1=(j+.026)/n,(j+.974)/n
            shift=course%2
            course+=1
            for k in range(across+shift):
                s0=(max(0,k-shift*.5)+.014)/across
                s1=(min(across,k+1-shift*.5)-.014)/across
                m=rng.choice(('Paving.Rose','Paving.Fired','Paving.Rose','Paving.Clay','Paving.Rose'))
                corners=[(s0,t0),(s1,t0),(s1,t1),(s0,t1)]
                if min(s1,t1)<=max(s0,t0):
                    b.patch([tile(*q) for q in corners],m)
                else:
                    # 仅对横跨折线的砖裁出两半，保留同一材质和同一条缝。
                    for sign in (-1,1):
                        half=[]
                        for p,q in zip(corners,corners[1:]+corners[:1]):
                            dp,dq=sign*(p[0]-p[1]),sign*(q[0]-q[1])
                            if dp>=0:half.append(tile(*p))
                            if dp*dq<0:half.append(tile(*mix(p,q,dp/(dp-dq))))
                        b.patch(half,m)
    b.link(name)
    nav.surface(name,'path',faces)
    nav.info.setdefault('hillPaths',[]).append(dict(name=name,width=nav.metric(width),
        centerline=nav.path3([pt(q,z+.041) for q,z in zip(path,levels)])))
    nav.routes({name:path,name+'左缘':offset(path,.82),name+'右缘':offset(path,-.82)})
    # 路缘外种植，三脚桩依每一只脚的实地点取高。
    d=lengths(path)
    stakes=Mesh()
    for sign in (-1,1):
        row=offset(path,sign*(width*.5+1.56))
        for j in range(round((d[-1]-5)/6.67)):
            t=4.6+6.67*j+sign*.74
            i=min(range(len(d)),key=lambda k:abs(t-d[k]))
            x,y=row[i]; h=height_at(x,y)
            if dist((x,y),PAVILION)<7.61 or dist((x,y),LOTUS)<5.61 or (path is PARK_UP and y>226.98 and sign==1):continue
            if sign==1 and path is PARK_DOWN and 252<y<269:continue
            if abs(x+2)<1.86 and 215<y<220:continue
            k=.791+.094*sin(i)
            tree(x,y,h,k,13+j+sign,False)
            for leg in range(3):
                a=2*pi*leg/3+.39*j
                u,v=x+.944*cos(a),y+.944*sin(a)
                stakes.tube((u,v,height_at(u,v)-.057),(x+.068*cos(a),y+.068*sin(a),h+1.78),.038,'Wood.Rose',7)
            stakes.cyl(x,y,h+1.72,.125,.177,'Metal.Black',8)
            nav.disk('长坡树木支撑',x,y,.922,h-.47,h+1.79)
        for j in (int(len(row)*.22),int(len(row)*.73)):
            x,y=offset(path,sign*(width*.5+.648))[j]
            if sign==-1:lamp(x,y,height_at(x,y),atan2(path[j+1][1]-path[j][1],path[j+1][0]-path[j][0]),.805)
    stakes.link(name+' · 行道树三脚撑')

def hillside_stairs():
    a,b=PARK_WEST
    count=24
    w=2.34
    m=Mesh()
    # 首尾承接砖坪，踏鼻向下延 13 mm。石材与导航共用一条边界。
    edge=[a[0]-.028]+[mix(a,b,j/count)[0]-.013 for j in range(1,count)]+[b[0]]
    faces=[]
    for j in range(count):
        run=edge[j+1]-edge[j]
        c=(edge[j]+.5*run,a[1])
        h=.034+PARK_Z*(j+1)/count
        # 头一级延伸上滩，控制首级与原环湖石级间的脚底高差。
        if j==0:h=.176
        poly=rect(*c,run,w)
        m.prism(poly,h-.341,h,'Stone.Pearl' if j%3 else 'Stone.Granite')
        m.box(c[0]-run*.5+.038,c[1],h-.004,.055,w,.017,'Bridge.White')
        faces.append([pt(p,h) for p in poly])
    for sign in (-1,1):
        p,q=offset(PARK_WEST,sign*w*.5)
        m.beam(pt(p,.147),pt(q,PARK_Z+.147),.139,.342,'Stone.Slate')
        m.beam(pt(p,.341),pt(q,PARK_Z+.341),.171,.062,'Stone.Pearl')
        m.tube(pt(p,1.051),pt(q,PARK_Z+1.051),.046,'Metal.Iron',10)
        for i in range(13):
            x,y=mix(p,q,i/12)
            m.cyl(x,y,PARK_Z*i/12+.684,.034,.765,'Metal.Iron',8)
        nav.barrier('荷花坪西侧扶手',[p,q],.086,-.25,5.05)
    m.link('荷花坪接岸石阶')
    nav.surface('荷花坪接岸石阶','stairs',faces)
    high=offset(SHORE,-12.42,True)[83]
    low=offset(SHORE,-3.417,True)[83]
    red_walk('接岸石级中坪',[high,(.374,240.14),a],1.952,.034)
    red_walk('亭西观水支径',[b,(16.902,240.017),(19.32,239.97)],2.08,PARK_Z+.021)
    nav.routes({'龙湖低滩经双段石阶上荷花坪':[low,high,a,b,LOTUS]})

def slope_letters(text,pts,side):
    """由坡面模型局部梯度取三维正交基。红色实体字、白瓷面和地脚随坡向铺设。"""
    for i,(ch,p) in enumerate(zip(text,pts)):
        a,c=pts[max(0,i-1)],pts[min(i+1,len(pts)-1)]
        yaw=atan2(c[1]-a[1],c[0]-a[0])
        x,y=p
        def tangent(a):
            dx,dy=cos(a),sin(a)
            h=height_at(x+dx,y+dy)-height_at(x-dx,y-dy)
            return Vector((dx,dy,h*.5)).normalized()
        u,v=tangent(yaw),tangent(yaw+pi/2)
        normal=u.cross(v).normalized()
        v=normal.cross(u)
        tilt=Matrix((u,-normal,v)).transposed().to_euler()
        origin=Vector((x,y,height_at(x,y)))
        samples=[origin+(j*u+k*v)*side*.5 for j in (-1,0,1) for k in (-1,0,1)]
        h=max(height_at(s.x,s.y)-s.z for s in samples)
        root=origin+normal*(h+.061)
        m=Mesh()
        m.box(0,.126,0,side,.342,side,'Stone.Granite')
        m.box(0,-.036,0,side*.964,.072,side*.964,'Wall.Ivory')
        obj=m.link('草坡字基 · '+text+str(i+1),*root)
        obj.rotation_euler=tilt
        top=root+normal*.141
        obj=lettering(ch,*top,side*.834,side*.783,.143,'Red.Ceremony','simhei.ttf')
        obj.rotation_euler=tilt
        nav.block('坡字 · '+ch,x,y,side,side*.936,root.z-1.337,root.z+1.18,yaw)

def plant():
    x,y=PAVILION
    for j in range(28):
        a=j*2*pi/28
        if min(abs(a-pi),abs(a-pi/4))<.489:continue
        u,v=x+5.79*cos(a),y+5.73*sin(a)
        k=.91+.168*cos(j*1.51)
        place(flowering_spray(),'亭畔花木',u,v,height_at(u,v),a,(1.23,1.24,k))
    rng=Random(148)
    for j in range(134):
        u,v=rng.uniform(15.84,25.55),rng.uniform(233.79,245.457)
        if dist((u,v),LOTUS)<3.42 or dist((u,v),PAVILION)<5.68 or abs(v-239.75)<1.42:continue
        if 19.16<u<22.31 and v<237.95:continue
        place(rush(),'汀步旁细草',u,v,height_at(u,v),j*1.53,(.176,.311,.093+rng.random()*.137))
    for j in range(15):
        u,v=37.32+.36*sin(j/3),231.07+.758*j
        place(bush('Leaf.Moss'),'亭东绿篱',u,v,height_at(u,v),.617*j,(1.118,1.116,1.464+.229*cos(j)))

def build_park(stones,level):
    group('10A 东苑高坡 · 蜿蜒砖路及路缘')
    for spec in PARK_PATHS:ramp(*spec)
    hillside_stairs()
    red_walk('荷花坪至凉亭',[(23.47,239.74),(24.88,239.33),(27.26,238.89)],1.921,PARK_Z+.021)
    red_walk('亭东弧形砖路',[(34.02,242.11),(34.343,242.432),PARK_DOWN[0]],1.87,PARK_Z+.031)
    east=PARK_DOWN[0]
    cross=[LOTUS,(26.61,238.9),PAVILION,east]
    rows=[stones[:6][::-1],stones[6:][::-1]]
    stagger=[rows[j%2][j] for j in range(6)]
    east_foot=[(37.47,282.38),(39.4704,283.4106),(40.28,283.43)]
    nav.upper_routes({'荷花亭西口经汀步下长坡':[PAVILION,(26.61,238.9),LOTUS,*stagger[::-1],*PARK_UP[::-1],(-27.9,211.66)],
                      '荷花亭东北口下回坡':[PAVILION,*PARK_DOWN,*east_foot]},level)
    nav.routes({'长坡汀步穿亭接东路':[(-27.9,211.66),*PARK_UP,*stagger,*cross[:-1],*PARK_DOWN,*east_foot],
                '荷花坪穿亭至东北口': [PARK_UP[-1],*rows[0],*cross],
                '东列汀步登坪':[PARK_UP[-1],*rows[1],LOTUS]})
    nav.teleport('荷花圆坪',(*LOTUS,PARK_Z+.036),(*PAVILION,level+1.39))
    nav.teleport('荷花亭长坡起点',(*PARK_UP[0],.041),(-10.16,219.27,2.27))
    nav.teleport('临湖回坡下口',(*PARK_DOWN[-1],.041),(34.53,269.1,2.6))
    nav.info['lotus']={'plateau':nav.path2(PARK_TOP),'elevation':nav.metric(PARK_Z),
        'pavilion':nav.xyz((*PAVILION,level)),'mosaic':nav.xyz((*LOTUS,PARK_Z+.036)),
        'stones':nav.path3([pt(p,PARK_Z+.036) for p in stones]),'westSteps':nav.path2(PARK_WEST)}
    # B254 十级石阶从后路北缘上至红砖长坡，平台接坡口。
    b=Mesh()
    faces=[]
    for j in range(10):
        y=206.66+.70*j
        z=.041+.162*(j+1)
        slab=rect(-2,y,2.46,.70)
        b.prism(slab,-.08,z,'Stone.Pearl')
        b.box(-2,y-.32,z-.004,2.46,.046,.015,'Stone.Granite')
        faces.append([pt(p,z) for p in slab])
    for x in (-3.27,-.73):
        b.beam((x,206.31,.17),(x,213.31,1.79),.136,.342,'Stone.Granite')
    b.link('汇德后路十级青石阶')
    nav.surface('后路十级','step',faces)
    red_walk('后路阶顶至长坡',[(-2,213.31),(-2,219.72)],2.46,1.661)
    nav.routes({'汇德后路十级上荷花长坡':[(-2,201),(-2,213.31),(-2,221.05)]})
    plant()
    group('10B 沿湖草坡 · 红白立体标语')
    slope_letters('强国有我',[(25.39,261.2),(18.94,255.51),(12.74,250.084),(6.413,244.2)],3.23)
    east=offset(SHORE,-8.489,True)
    # 东坡被遮挡部分沿用原状。北岸从西往东读，两组间留空。
    slope_letters('不忘初心',[east[i] for i in (310,307,304,301)],2.95)
    slope_letters('不负韶华',[east[i] for i in (298,295,292,289)],2.93)
