"""龙湖南东岸临水步道、U17 低平台、草坡和滨水树带。"""
from math import pi,sin,cos,hypot,atan2,dist
from random import Random
from kit import Mesh,place,pt,mix,group,rect,ring,lettering
from plan import SHORE,BANK,WATER,LOW_DOCK,LOW_EDGE,arc,offset,ROADS,PARK_PATHS,SHOULDER
from details import panels,lamp
from foliage import tree,rush
from terrain import height_at,CANAL
import navdata as nav
import lake_decks

WALK=BANK+.083
def bricks(name,left,right,z,rows=18,step=.302,walk=True,grade=None):
    """顺弯道法向排砖，隔行半砖错缝。导出为同一批次，保留缝底。"""
    b=Mesh()
    rng=Random(606)
    faces=[]
    for a,c,p,q in zip(left,left[1:],right,right[1:]):
        n=max(1,round((dist(a,c)+dist(p,q))*.5/step))
        poly=[pt(a,z),pt(p,z),pt(q,z),pt(c,z)]
        faces.append(poly)
        b.prism([a,p,q,c],z-(.084 if z<0 else .314),z-.008,'Paving.RedGap')
        for j in range(rows):
            i0=(j+.031)/rows
            i1=(j+.969)/rows
            A,B=mix(a,p,i0),mix(c,q,i0)
            C,D=mix(a,p,i1),mix(c,q,i1)
            for k in range(n+(j%2)):
                u=(max(0,k-.5*(j%2))+.016)/n
                v=(min(n,k+1-.5*(j%2))-.016)/n
                points=[mix(A,B,u),mix(C,D,u),mix(C,D,v),mix(A,B,v)]
                b.flat(points,z,rng.choice(['Paving.Rose','Paving.Rose','Paving.Rose','Paving.Clay','Paving.Fired']))
    for line in (offset(left,-.064),offset(right,.064)):
        for p1,p2 in zip(line,line[1:]):
            b.beam(pt(p1,z-.042),pt(p2,z-.042),.128,.11,'Stone.Pearl')
    # 步道两头以齐平条砖收口，侧缘只高出砖面约一厘米。
    for i in (0,-1):
        b.beam(pt(left[i],z-.032),pt(right[i],z-.032),.078,.068,'Paving.Fired')
    if grade:
        # 缝底、铺砖、侧石与通行面共用同一缓接坡面。
        b.v=[grade(v) for v in b.v]
        faces=[[grade(v) for v in face] for face in faces]
    if walk:nav.surface(name,'path',faces)
    b.link(name)
def red_walk(name,points,width,z=.041,rows=10,landing=None):
    p=arc(points,2.49)
    left,right=offset(p,width*.5),offset(p,-width*.5)
    grade=None
    if landing:
        # 道口沿 ground.json 人行道外边收齐，另一端共用坡脚横断面。
        i,a,b,h,ramp=landing
        _,path,w,_=ramp
        left[i],right[i]=a,b
        left[-1-i],right[-1-i]=(offset(path,d)[i] for d in (w/2,-w/2))
        # 在两侧较短的进深处切出平行断面，坡段和余下平段均不扭曲。
        def depth(x,y):
            return abs((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/dist(a,b)
        j=1 if i==0 else -2
        run=min(depth(*left[j]),depth(*right[j]))*.9
        for side in (left,right):
            side.insert(1 if i==0 else -1,mix(side[i],side[j],run/depth(*side[j])))
        def grade(v):
            x,y,t=v
            return x,y,t+(h-z)*max(0,1-depth(x,y)/run)
    bricks(name,left,right,z,rows,grade=grade)

def shore_stairs(name,start,end,w=2.527,n=14):
    x,y=start
    v=end[0]-x,end[1]-y
    L=hypot(*v)
    a=atan2(v[1],v[0])
    b=Mesh()
    faces=[]
    # 最上一级伸成小平台，下面各级在坡面外侧。四组石阶转角处均校核草坡标高。
    run=L*.92/n
    for j in range(n):
        depth=run if j<n-1 else L-run*j
        c=mix(start,end,(run*j+depth/2)/L)
        z=WALK+(.026-WALK)*(j+1)/n
        # 坡脚第一块石料下搭 22 mm，与低滩砖路和两个亲水平台压接。
        # 两档比例均为实物与导航的同一条边，不让两侧浮点换算落在阶边薄缝中。
        poly=rect(*c,depth,w,a) if j else rect(*mix(start,end,(depth/2-.011)/L),depth+.022,w,a)
        # 压条在踏面内，最上一级向草坪内收尾。
        slab=poly if j<n-1 else rect(*mix(start,end,(run*j+depth/2+.006)/L),depth+.012,w,a)
        b.prism(slab,z-.582,z,'Stone.Pearl' if j%2 else 'Stone.Granite')
        f=mix(start,end,(j*run+.024)/L)
        b.box(*f,z-.018,.046,w,.04,'Paving.Edge',a)
        faces.append([pt(p,z) for p in poly])
    for side in (-1,1):
        p,q=offset([start,end],side*w/2)
        elbow=mix(p,q,.92)
        for low,high,d in [(p,elbow,WALK),(elbow,q,.026)]:
            b.beam(pt(low,d+.061),pt(high,.087),.154,.327,'Stone.Slate')
            b.beam(pt(low,d+.238),pt(high,.264),.174,.047,'Stone.Pearl')
    b.link(name)
    nav.surface(name,'stairs',faces)

def warning(points):
    # U12 / U13 的临水提示牌、禁止攀爬图形与校名。
    b=Mesh()
    b.box(0,0,.662,.984,.041,.591,'Sign.Navy')
    # 悬挂件和可见螺栓
    for side in (-1,1):
        b.box(side*.357,.046,.675,.048,.059,.586,'Metal.Iron')
        for h in (.414,.906):
            b.tube((side*.446,-.024,h),(side*.446,-.038,h),.0107,'Metal.Aluminium',8)
    b.box(-.292,-.031,.474,.247,.011,.064,'Metal.White')
    b.tube((-.292,-.028,.685),(-.292,-.038,.685),.129,'Wall.Ivory',20)
    for k in range(4):
        b.box(-.379+.058*k,-.043,.645,.009,.01,.081,'Metal.Black')
    b.box(-.292,-.043,.677,.217,.012,.012,'Metal.Black')
    b.tube((-.302,-.051,.733),(-.259,-.051,.657),.024,'Metal.Black',7)
    b.tube((-.292,-.051,.724),(-.337,-.051,.678),.01,'Metal.Black',6)
    b.tube((-.270,-.051,.665),(-.322,-.051,.609),.012,'Metal.Black',6)
    b.tube((-.289,-.051,.691),(-.231,-.051,.652),.012,'Metal.Black',6)
    for side in (-1,1):
        b.box(side*.479,-.023,.662,.011,.015,.566,'Metal.White')
        b.box(0,-.023,.662+side*.278,.967,.015,.012,'Metal.White')
    def dot(t,r):
        return (-.292+cos(t)*r,-.057,.685+sin(t)*r)
    for j in range(20):
        b.tube(dot(j*pi/10,.131),dot((j+1)*pi/10,.131),.015,'Red.Silk',6)
    b.tube((-.388,-.076,.781),(-.196,-.076,.589),.012,'Red.Grille',6)
    b.ball(-.304,-.052,.765,.023,'Metal.Black',7,5)
    sign=b.data('湖岸提示')
    def target(i):
        p,q=points[i:i+2]
        a=atan2(q[1]-p[1],q[0]-p[0])
        x,y=mix(p,q,.47)
        return x+.065*sin(a),y-.065*cos(a),a
    texts=[]
    for pos,i in enumerate([4,29,42,54]):
        x,y,a=target(i)
        place(sign,'临水提示',x,y,WALK,a)
        for k,(name,h,u,w,size,mat) in enumerate([('水深危险',.775,.137,.531,.131,'Metal.White'),
                    ('当心溺水',.591,.137,.531,.131,'Metal.White'),('严禁攀爬',.474,-.292,.211,.038,'Metal.Black'),
                    ('贵港市高级中学  宣',.437,.228,.391,.031,'Metal.White')]):
            X=x+u*cos(a)+.043*sin(a);Y=y+u*sin(a)-.043*cos(a)
            if not pos:
                obj=lettering(name,X,Y,WALK+h,w,size,.007,mat,'simhei.ttf',1.08,a)
                texts.append(obj.data)
            else:place(texts[k],name,X,Y,WALK+h,a)

def platforms():
    group('08 龙湖 · 临水步道与错缝红砖')
    left=offset(SHORE,-.576,True)
    right=offset(SHORE,-3.586,True)
    rail=offset(SHORE,-.501,True)
    for first,last,part in [(50,64,'南岸'),(76,108,'东岸')]:
        r=slice(first,last+1)
        bricks('环湖步道 · '+part,left[r],right[r],WALK,19)
        if first==76:r=slice(first,106)
        panels([pt(v,WALK) for v in rail[r]])
        nav.barrier('红砖步道黑栏杆',rail[r],.072,BANK-.36,WALK+1.31)
    warning(rail[50:109])
    lake_decks.east()
    lake_decks.arcade_steps(left,right)
    b=Mesh()
    for i,(p,q) in enumerate(zip(SHORE,[*SHORE[1:],SHORE[0]])):
        if i in CANAL:continue
        b.beam(pt(p,BANK),pt(q,BANK),.258,.166,'Stone.Granite' if i%3==0 else 'Stone.Silt')
    b.link('湖沿 · 曲线石驳岸')
    # 落到低滩的三道支路
    for i,end in [(51,12.21),(83,12.42),(105,9.12)]:
        start=offset(SHORE,-3.417,True)[i]
        high=offset(SHORE,-end,True)[i]
        shore_stairs('环湖石阶 '+str(i),start,high)
    b=Mesh()
    b.prism(LOW_DOCK,WATER-.177,WALK,'Stone.Slate')
    b.flat(LOW_DOCK,WALK+.002,'Paving.RedGap')
    # 低平台收弧铺砖。逐排算与外缘的交点，尽端半块砖随弧线切断。
    rng=Random(958)
    for j in range(106):
        Y=217.86+(j+.5)*20.46/106
        for p,q in zip(LOW_EDGE,LOW_EDGE[1:]):
            if p[1]<=Y<q[1]:
                stop=mix(p,q,(Y-p[1])/(q[1]-p[1]))[0]-.094
                break
        xx=-106.56
        k=0
        while xx<stop-.024:
            d=min(.173 if (j%2 and not k) else .346,stop-xx)
            b.flat(rect(xx+d*.5,Y,d-.009,.184),WALK+.008,
                   rng.choice(['Paving.Rose','Paving.Rose','Paving.Fired','Paving.Clay']))
            k+=1
            xx+=d
    # U17 临水护栏上的橙白救生圈与双钩。
    x,y=LOW_EDGE[4]
    def buoy(i):
        return (x+.16,y+.353*cos(i*pi/16),WALK+.82+.353*sin(i*pi/16))
    for k in range(32):
        b.tube(buoy(k),buoy(k+1),.083,'Metal.White' if k%8 in (3,4) else 'Tile.Clay',8)
    for side in (-1,1):
        b.beam((x-.041,y+side*.158,WALK+1.135),(x+.217,y+side*.158,WALK+1.135),.027,.027,'Metal.Zinc')
    for p,q in zip(LOW_EDGE,LOW_EDGE[1:]):
        b.beam(pt(p,WALK-.022),pt(q,WALK-.022),.271,.19,'Stone.Pearl')
    panels([pt(p,WALK+.049) for p in LOW_EDGE])
    nav.barrier('临水低平台黑栏杆',LOW_EDGE,.082,BANK-.38,WALK+1.36)
    nav.deck('西岸临水低平台','landing',LOW_DOCK,WALK+.008)
    b.link('西岸 · 低平台')
    shore_stairs('西岸观景台石阶',(-106.39,228.7),(-115.108,228.7),3.063)
    nav.teleport('西岸临水平台',(-102.4,228.95,WALK+.008),(19,291,1.0))
    nav.teleport('龙湖红砖路',(*mix(left[87],right[87],.5),WALK),(17.9,288,0))
    # 连北岸车行环路的高位步道。两头和桥头漫行带相接，北坡按 U13 留草坡开口。
    ringroad=next(p for key,w,p in ROADS if key=='田径场南环路')
    # 同一侧已有逐三角片抬高的红砖步道，北岸路线沿完整带宽的中线。
    # 靠湖一缘伸向护坡，另设随高程收分的条石，避免低标高旧砖路被路肩掩埋。
    lane=offset(ringroad,-10.477)
    nav.routes({'环湖北岸慢行带':lane})
    edge=offset(ringroad,-11.34)
    b=Mesh()
    for u,v in zip(edge,edge[1:]):
        n=max(1,round(dist(u,v)/.93))
        for j in range(n):
            p,q=mix(u,v,j/n),mix(u,v,(j+.986)/n)
            b.beam(pt(p,height_at(*p)-.048),pt(q,height_at(*q)-.048),.112,.126,'Stone.Pearl')
    b.link('环湖北岸慢行带 · 护坡压边')
    red_walk('湖西南入口红径',[(-90.775,175.23),(-91.6,167.4),(-92.85,156.7),(-89.7,145.83)],2.21)
    red_walk('湖畔曲径 · 通廊',[(-47.1005,204.22165),(-45.63,206.20),(-42.8,206.77),
        (-33.34,209.52),(-27.9,211.66),(-22.5,213.02)],2.42,
        landing=(0,(-48.1519,204.1312),(-46.0491,204.3121),SHOULDER,PARK_PATHS[0]))
    red_walk('东路下坡至湖湾',[(36.83,280.09),(37.47,282.38),(39.4704,283.4106)],2.56,
        landing=(-1,(39.4449,284.6365),(39.496,282.1846),.004,PARK_PATHS[1]))

def planting():
    group('09 龙湖 · 垂柳与坡岸种植')
    rng=Random(141)
    for j,i in enumerate([53,56,59,62,77,80,94,97,99,102,104,107,114,118,124]):
        p=offset(SHORE,-rng.uniform(5.32,6.94),True)[i]
        # 6277 从西北岸斜望，“我”字南侧保留树冠空隙。
        if i==80:p=offset(SHORE,-8.40,True)[78]
        # 二桥改线后旧 118 株会穿过车道，移到桥东堍北侧坡岸。
        if i==118:p=offset(SHORE,-5.36,True)[123]
        if i==94:p=offset(SHORE,-6.15,True)[95]
        tree(*p,height_at(*p),rng.uniform(.912,1.232),j,False,True)
    # 6277、61、R12 三个观测方向给整行四字留窗。北侧第一株再后移一跨。
    for j,i in enumerate((74,93,109,126,313,315,317,319)):
        p=offset(SHORE,-5.778,True)[i]
        tree(*p,height_at(*p),.87+.063*sin(j*3.787),j+1,False,True)
    # 岸线留出草坡题字、临廊和石级视线，坡顶花木随亭坪整体建造。
    for j,(x,y) in enumerate([
                            (-108.17,154.92),(-110.28,146.96),(-114.01,230.61),
                            (-111.68,240.19),(-113.19,248.92),(-112.14,258.13),
                            (37.13,346.16),(48.17,340.77),(74.61,360.84)]):
        z=height_at(x,y)
        tree(x,y,z,1.09+.168*cos(j*3.138),j,False)
    # 零星草叶与毛石，留出临水砖路
    b=Mesh()
    for i in list(range(296,329))+list(range(53,110))+list(range(13,38)):
        if 323<=i<=328 or 66<=i<=74:continue
        p=SHORE[i]
        for j in range(rng.randint(1,4)):
            x,y=mix(p,SHORE[i+1],rng.uniform(.01,.96))
            z=BANK-.335
            r=rng.uniform(.097,.29)
            b.ball(x,y,z,r,rng.choice(['Stone.Silt','Stone.Granite','Stone.Slate']),7,4,(1.429,.79,.65))
            if i<110 and i>50:continue
            for k in range(7):
                a=rng.random()*pi*2
                u,v=cos(a),sin(a)
                h=rng.uniform(.38,.72)
                b.patch([(x-.034*v,y+.034*u,z),(x+.034*v,y-.034*u,z),(x+.163*u,y+.163*v,z+h)],'Leaf.Olive')
    b.link('滨水自然石及草丛')
    for j,i in enumerate([296,300,304,308,312,316,320,330,332]):
        p=offset(SHORE,-9.771 if i==304 else -10.77,True)[i]
        tree(*p,height_at(*p),1.17+sin(j)*.132,j,False)
    grass=offset(SHORE,-.374,True)
    for i in [*range(289,323),*range(338,344),*range(372,395,3),*range(6,40,3),*range(111,120)]:
        p,q=grass[i:i+2]
        for j in range(1+(i%2)):
            x,y=mix(p,q,.215+j*.414)
            place(rush(),'岸草',x,y,BANK,atan2(q[1]-p[1],q[0]-p[0]),(1.23,.85,rng.uniform(.59,1.36)))
    for i in [53,56,59,64,69,72,75,77,80,85,89,94,97,100,103]:
        x,y=offset(SHORE,-4.254,True)[i]
        place(rush(),'碎草',x,y,height_at(x,y),atan2(SHORE[i+1][1]-y,SHORE[i+1][0]-x),(.613,.626,.563))
    for i,(x,y) in enumerate([(-66,202.39),(-31.63,207.49),(-26.1,214.35),(-55.51,202.19),(-86.04,176.49),(-94.88,153.94)]):
        lamp(x,y,height_at(x,y),i*.3,.883)

def build():
    platforms()
    lake_decks.gallery()
    lake_decks.west(shore_stairs)
    planting()
    spillway()
    stone_beds()

def spillway():
    from plan import WEIR
    from kit import material
    material('Lake.Spray','d9f0ee',.26,.08,0,('c8eeff',.18))
    rng=Random(94)
    b=Mesh()
    a,c=WEIR
    # B335、94 西侧出水，堰顶覆水、堰趾细浪与下游散开的泡沫分层。
    for width,h,d,m in [(1.21,.065,.58,'Stone.Slate'),(1.18,.359,.048,'Lake.Edge')]:
        b.beam(pt(a,WATER+h),pt(c,WATER+h),width,d,m)
    for p,q in zip(WEIR,offset(list(WEIR),.62)):
        b.beam(pt(p,WATER+.18),pt(q,WATER+.18),.23,.49,'Stone.Granite')
    b.patch([(a[0]-.59,a[1],WATER+.369),(a[0]-.77,a[1],WATER),
             (c[0]-.77,c[1],WATER),(c[0]-.59,c[1],WATER+.369)],'Lake.Edge')
    for i in range(610):
        x,y=mix(a,c,(i+.5)/610)
        w=rng.uniform(.006,.028)
        b.tube((x-.58,y,WATER+.372),(x-.77,y,WATER+.012),w,'Lake.Spray' if i%3==0 else 'Lake.Edge',5,w*1.4)
        b.ball(x-.81,y,WATER+.031,.123,'Lake.Spray',6,4,(rng.uniform(1.2,3.3),.89,.61))
        if rng.random()<.43:
            head=(x-.84,y,WATER+.022)
            for j in range(rng.randrange(2,9)):
                tip=(head[0]-rng.uniform(.1,.26),head[1]+rng.uniform(-.08,.08),WATER+.014)
                b.tube(head,tip,.039/(j+1)**.5,'Lake.Spray',5,.029/(j+1)**.5)
                head=tip
    b.link('一桥东 · 溢流堰与跌水')
    # B274 湖中喷头组。静态细水柱，喷射高度为示意。
    b=Mesh()
    for i in range(-3,4):
        x,y=-46+i*1.28,284.+i*.44
        b.cyl(x,y,WATER,.19,.17,'Metal.Iron',10)
        for j in range(8):
            a=j*pi/4
            def jet(t):
                r=.084*t+.89*t*t
                return x+r*cos(a),y+r*sin(a),WATER+4*t*(1-t)*(3.52-.58*abs(i)+.19*sin(j))
            for k in range(10):
                b.tube(jet(k/10),jet((k+1)/10),.027 if k<5 else .014,'Lake.Spray',5)
            u,v,h=jet(1)
            b.ball(u,v,h,.16,'Lake.Spray',6,4,(1.23,1,.22))
    b.link('龙湖 · 喷泉水柱')

def stone_beds():
    # B298–305、323。毛石压边、紫叶带、苏铁，避让廊台和环湖石阶入口。
    from plan import SHOP_BEND
    b=Mesh()
    rng=Random(303)
    paths=[offset(SHOP_BEND,5.45)[7:-1],offset(next(p for k,w,p in ROADS if k=='汇德楼后路'),5.17)[1:6]]
    for path in paths:
        nav.barrier('湖畔毛石花池',path,.23,-.58,.51)
        for a,c in zip(path,path[1:]):
            L=dist(a,c)
            yaw=atan2(c[1]-a[1],c[0]-a[0])
            b.beam(pt(a,-.068),pt(c,-.068),.34,.71,'Stone.Slate')
            n=round(L/.34)
            for j in range(n):
                x,y=mix(a,c,(j+.5)/n)
                for k in range(3):
                    b.ball(x,y,.066+.135*k,.192,rng.choice(('Stone.Slate','Stone.Granite','Stone.Silt','Stone.Pearl')),7,4,(1.16,1.09,.57))
                for w,m in ((.56,'Leaf.Moss'),(1.26,'Leaf.Wine')):
                    u,v=x-w*sin(yaw),y+w*cos(yaw)
                    b.ball(u,v,height_at(u,v)+.26,rng.uniform(.41,.58),m,8,5,(1.26,1.16,.84))
        for x,y in offset(path,1.52)[1::4]:
            z=height_at(x,y)
            b.cyl(x,y,z+.54,.19,1.14,'Wood.Shadow',10,.155)
            for j in range(25):
                a=j*2.4
                def leaf(t,d=0):
                    r=t*(1.21+.26*sin(j))
                    return x+r*cos(a)-d*sin(a),y+r*sin(a)+d*cos(a),z+1.02+1.62*t-(1.08+.62*cos(j))*t*t
                for k in range(9):
                    t=k/9
                    b.tube(leaf(t),leaf(t+1/9),.017,'Leaf.Olive',5)
                    for side in (-1,1):
                        b.patch([leaf(t),leaf(t+.088),leaf(t+.18,side*(.062+.128*sin(t*pi)))],'Leaf.Forest' if j%3 else 'Leaf.Moss')
    b.link('汇德西北 · 砌石花池、紫叶篱与苏铁')
