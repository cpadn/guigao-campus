"""街道绿化、坡岸、入口前坪。坐标为八道底图米。依各分区实际门洞和道路退让。"""
from math import cos,sin,pi,dist,atan2,ceil
from random import Random
from functools import lru_cache
from pathlib import Path
import json
from kit import Mesh,pt,rect,mix,group,place,lettering
from plan import ROADS,S,SHORE,offset,lengths,arc,LOTS,SHOP_Z,COURT_WALK
from details import lamp
from terrain import height_at
from botany import palm,bank_willow,cluster
from foliage import tree,street_tree
import navdata as nav

VIEWS={
    '小卖部三角红砖广场':((-100,197,31),(-64,170,1.5),31.),
    '尚德园南步行广场':((125,174,13),(168,182,.2),30.),
    '礼仪横街赤陶砖路肩':((115,146.6,1.56),(72,141.5,2.8),27.),
}

def aprons():
    # A24 的灰白砖入口广场接到弯道，保留楼梯间对面草地和展板区。
    b=Mesh()
    def strip(name,corners,z=.014,mat='Stone.Pearl',pitch=1.84):
        a,c,q,p=corners
        b.prism(corners,-.046,z,mat)
        nav.deck(name,'paving',corners,z)
        for i,(u,v,t,w) in enumerate(((a,c,p,q),(a,p,c,q))):
            n=max(1,round((dist(u,v)+dist(t,w))*.5/pitch))
            for j in range(1,n):
                k=j/n
                b.beam(pt(mix(u,v,k),z+.001+i*.001),pt(mix(t,w,k),z+.001+i*.001),.015,.0016,'Paving.Joint')
        for j in (0,1):
            l=mix(a,c,.012+.976*j);r=mix(p,q,.012+.976*j)
            b.beam(pt(l,z+.003),pt(r,z+.003),.072,.002,'Paving.Warm')
    def slab(name,x1,x2,y1,y2,z=.014,mat='Stone.Pearl',pitch=1.84):
        strip(name,[(x1,y1),(x2,y1),(x2,y2),(x1,y2)],z,mat,pitch)
    slab('东苑西入口',48.6,55.81,263.74,272.46)
    slab('东苑北入口',74.9,82.1,303.41,332.02)
    strip('弘德楼南门前坪',[(81.4,148.65),(106.67,148.91),(106.67,157.71),(81.4,157.71)])
    slab('弘德楼东出入口',118.33,122.12,172.42,192.2)
    slab('培训楼前院',-114.33,-97.67,509.91,517.58)
    slab('培训楼连廊东接',-77.42,-73.75,536.65,542.43)
    slab('培训楼西出入口',-155.25,-150.48,533.52,541.37)
    slab('北苑食堂入口及西梯前坪',-180.52,-165.24,507.22,515.58)
    for label,x,y1,y2 in [('西北',-233,552.33,558.73),('西南',-232,506.58,514.93),
                         ('西南后',-232.,539.25,545.72),('东北',-181.,553.11,559.65)]:
        slab('周转房'+label+'入户',x-3.21,x+3.21,y1,y2)
    # 乾、厚两园经宿舍横街接入湖东道路。尚、坤向食堂开口。
    for i,(title,x1,x2,lo,hi) in enumerate([('尚德',139.73,143.17,182.0,241.94),
                                            ('坤德',136.97,140.32,249.25,335.115),
                                            ('厚德',122.41,125.911,344.99,404.13),
                                            ('乾德',135.49,139.17,419.2,471.61)]):
        slab(title+'园西步道',x1,x2,lo,hi,.011,'Paving.Ground',1.349)
    slab('尚德园西步道接球场',143.15,144.08,182.0,184.5,.012,'Paving.Ground',1.349)
    for name,west,east,y in [('尚德园',132.38,144.63,212.5),('坤德园',121.66,141.34,273.5),
                                  ('坤德园北庭',113.78,140.79,304.5),('厚德园',116.93,126.97,378.5),
                                  ('乾德园',134.94,140.27,444.5)]:
        slab(name+'口铺砖',west,east,y-3.624,y+3.624,.018,'Paving.Light',1.267)
    slab('宿舍横街北侧接道',187.216,191.188,344.91,354.72)
    slab('宿舍西院接道',119.534,136.93,441.09,447.92,.013,'Paving.Ground')
    slab('排球八场东步道',117.49,120.72,376.86,452.83,.009,'Paving.Ground')
    slab('排球八场南入口',85.33,90.68,351.25,379.67)
    slab('排球八场西入口',50.23,58.74,411.61,420.54)
    slab('南苑食堂南侧球场步道',150.39,160.96,16.43,19.58,.012,'Paving.Ground')
    slab('南苑食堂球场北口',176.52,181.48,34.0,41.79,.016,'Paving.Ground')
    slab('南苑北出入口',164.88,187.21,118.34,134.13,.009,'Paving.Ground')
    slab('弘德楼西出入口',62.5,66.7,185,191)
    slab('南苑食堂西门前坪',150.4,157.36,65.5,105.63)
    slab('南苑食堂东口',212.65,214.48,102.21,108.8)
    slab('东苑西口铺砖',48.48,55.82,291.42,296.48)
    slab('湖东北排球场东口接街',119.48,121.02,411.69,420.21)
    slab('东教学楼环校路接口',80.922,101.48,125.513,134.163,.011,'Paving.Ground')
    slab('启德楼东侧入口',-161.371,-155.95,24.4,31.793,.011,'Paving.Ground')
    slab('启明两院接道',-144.25,-131.85,25.083,31.158,.012,'Paving.Ground')
    slab('体育馆南场路口',-242.16,-216.63,310.93,313.526)
    slab('球场南坪',-258.48,-140.35,224.472,230.573,.021,'Paving.Warm',2.427)
    slab('球场北坪',-258.02,-141.03,298.21,300.875,.021,'Paving.Warm',2.427)
    for j,x in enumerate((-238.76,-219.14,-200.27,-181.47,-160.6,-154.04)):
        slab('篮球场南入场'+str(j),x-1.44,x+1.44,221.147,224.493,.016,'Paving.Ground')
        slab('篮球场北入场'+str(j),x-1.44,x+1.44,300.857,302.11 if x>-174 else 303.175,.016,'Paving.Ground')
    strip('跑道东侧联络口', [(-102.07,400.989),(-95.51,400.877),(-95.51,404.61),(-102.08,404.91)])
    b.link('全校门坪 · 青灰方砖与花岗岩收口')

def pedestrian_squares():
    # 05/06/10：店前保留原四株桂花，外侧小乔沿弯道退入铺地，中央不设围挡。
    b=Mesh()
    for j,(x,y) in enumerate([(-75,155.8),(-74,160.2),(-72.45,164.6),(-70.61,168.8),
                              (-66.05,177.2),(-63.18,181.2),(-65.2,164.3),(-64.4,168.55)]):
        b.box(x,y,SHOP_Z+.023,1.24,1.24,.047,'Stone.Pearl')
        b.box(x,y,SHOP_Z+.049,1.074,1.074,.014,'Grass.Shade')
        tree(x,y,SHOP_Z+.053,.637+.068*sin(j*4.5),j,False)
        nav.block('小卖部前方树穴',x,y,1.24,1.24,SHOP_Z,SHOP_Z+.056)
    for x,y,w,d in [(-71.6,151.2,7.32,3.66),(-57.71,151.1,4.26,4.13),(-72.1,158.2,2.28,3.24)]:
        b.box(x,y,.082,w,d,.15,'Stone.Pearl')
        b.box(x,y,.154,w-.22,d-.22,.066,'Grass.Lawn')
        nav.block('西翼弯道绿岛',x,y,w,d,0,.19)
        tree(x,y,.18,.89,3,False)
    b.link('小卖部前 · 弯道树穴与街角小绿岛')
    nav.teleport('小卖部前红砖广场',(-68,160,SHOP_Z),(-55.83,174,2.86))
    # 尚德园南侧原步行横路已移除，红色羽毛球场前伸至 Y=184.5，其余转为自然绿地草坪。
    nav.teleport('尚德园南步行广场',(146.,181.,0.048),(171,172,1.13))
    nav.routes({
        '尚德园西步道至羽毛球场':[(141.92,212.5),(141.92,183.2),(146,183.2),(146,174.5)],
        '汇德楼西路弯道穿红砖广场至小卖部':[(-76,173.89),(-63.97,173.89),(-59.66,173.89),(-53.14,173.89)],
        '礼仪横街经小卖部广场至廊架前路':[(-63,139),(-63,158),(-62,173.89),(-61,182),(-61.5,191),(-52,198.8)],
        '培训楼至北苑食堂':[(-106.,517.26),(-106.,505.87),(-124.,505.),(-170.79,503.25),(-170.79,518.46)],
    })

def crossings(specs):
    # 车行道为零标高，斑马线两端与 pave 的缓坡中心直接共用断面。
    b=Mesh()
    routes={}
    for label,x,y,vertical,width,band in specs:
        along=(0,1) if vertical else (1,0)
        def point(t):
            return (x+t*along[0],y+t*along[1])
        n=round((width-.72)/.91)
        pitch=(width-.72)/n
        for j in range(n):
            p=point((j-(n-1)*.5)*pitch)
            b.flat(rect(*p,pitch*.49,band,pi*.5 if vertical else 0),.017,'Paving.Edge')
        routes[label+'斑马线双侧坡口']=[point(s*(width*.5+1.58)) for s in (-1,1)]
    b.link('过街 · 双向降坡斑马线')
    nav.routes(routes)
    nav.routes({
        '东教学路东侧路肩纵坡':[(150.22,47.),(150.22,80.3),(150.22,113.)],
        '东教学路双侧侧石高差':[(137.71,55.6),(150.26,55.6)],
        '明德路黑白侧石过街':[(229.86,107.3),(229.86,122),(252.,122),(252.,131.)],
        '礼仪横街接汇德楼二十四级':[(0,129),(0,141),(0,149),(0,154),(0,162),(0,171.7)],
    })

def path_point(points,prefix,t):
    j=next(i for i in range(1,len(points)) if prefix[i]>=t)
    a,c=points[j-1:j+1]
    return (*mix(a,c,(t-prefix[j-1])/(prefix[j]-prefix[j-1])),atan2(c[1]-a[1],c[0]-a[0]))

def intervals(path,spacing,margin=3.8):
    prefix=lengths(path)
    total=prefix[-1]-margin*2
    if total<0:return
    count=max(1,round(total/spacing))
    for j in range(count+1):yield path_point(path,prefix,margin+total*j/count)

@lru_cache(None)
def hedge():
    b=Mesh()
    rng=Random(58)
    b.box(0,0,.078,4.78,1.02,.156,'Tree.Soil')
    for j in range(11):
        x=-2.15+.43*j
        top='Leaf.Photinia' if j%4==2 else ('Canopy.Tips' if j%2==0 else 'Canopy.Green')
        cluster(b,rng,(x,.11*cos(2.468*j),.27+.035*sin(j*1.7)),.54,.38,'Canopy.Deep',top,False)
    return b.data('沿街小叶绿篱')

@lru_cache(None)
def support():
    b=Mesh()
    for i in range(3):
        a=pi*i/1.5
        b.tube((.668*cos(a),.668*sin(a),-.006),(.113*cos(a),.113*sin(a),1.671),.036,'Tree.Bark',6)
    b.cyl(0,0,1.573,.16,.078,'Metal.Black',8)
    return b.data('三脚护树撑')


@lru_cache(None)
def lantern():
    # D054：方杆、斜撑短横挑、吊颈、四角攒尖盖和镂空回框。
    b=Mesh()
    m='Metal.Black'
    for z,w,h in [(.34,.164,.71),(.69,.19,.062),(2.23,.102,3.12),(3.79,.13,.052)]:
        b.box(0,0,z,w,w,h,m)
    b.box(.21,0,3.64,.85,.089,.074,m)
    b.beam((0,0,3.48),(.26,0,3.62),.04,.034,m)
    b.cyl(.56,0,3.54,.021,.17,m,8)
    b.loft([pt(p,3.38) for p in rect(.56,0,.464,.464)],
           [pt(p,3.47) for p in rect(.56,0,.068,.068)],m)
    b.box(.56,0,3.18,.29,.29,.393,'Light.Street')
    for z in (2.967,3.366):b.box(.56,0,z,.427,.427,.034,m)
    for s in (-1,1):
        for t in (-1,1):
            b.box(.56+s*.176,t*.176,3.17,.03,.03,.4,m)
            b.box(.56+s*.106,t*.16,3.17,.015,.015,.268,m)
            b.box(.56+s*.16,t*.106,3.17,.015,.015,.268,m)
            b.box(.56,s*.16,3.17+t*.13,.22,.015,.015,m)
            b.box(.56+s*.16,0,3.17+t*.13,.015,.22,.015,m)
    return b.data('路灯 · 单臂镂空灯笼')


def road_details():
    # 同 pave 的白线退距。沿偏移线量距分段，留出支路、斑马线与篦口。
    b=Mesh()
    roads={n:(w,path) for n,w,path in ROADS}
    def stripe(key,side,spans):
        w,path=roads[key]
        line=offset(path,side*(w/2-.234))
        ds=lengths(line)
        left,right=offset(line,.059),offset(line,-.059)
        for lo,hi in spans:
            for i,(a,c) in enumerate(zip(ds,ds[1:])):
                if c<=lo or a>=hi:continue
                u,v=(max(a,lo)-a)/(c-a),(min(c,hi)-a)/(c-a)
                b.flat([mix(row[i],row[i+1],t) for row,t in
                        ((left,u),(right,u),(right,v),(left,v))],.008,'Paving.Edge')
        return line
    stripe('北区干路',1,[(8.3,146.6),(155.8,201.7)])
    stripe('北区干路',-1,[(12.8,137.7),(149.4,201.2)])
    stripe('北侧横街',1,[(4.8,79.3),(86.6,96.6),(101.6,161.4),(166.4,201.7)])
    stripe('北侧横街',-1,[(4.2,96.9),(101.9,161.7),(166.8,203)])
    stripe('运动区西路',-1,[(4.4,86.8),(93.2,280.6),(289.6,328.5)])
    stripe('田径场南环路',1,[(10.5,81.7),(88.4,178.6),(190.3,224.4)])
    stripe('田径场南环路',-1,[(0,197.3)])
    # V18/19 立德东端俯视南环转角与球场外侧。
    stripe('门内环道东',1,[(115,176)])
    stripe('东教学路',-1,[(4,46)])
    # D079 西路西缘，篦条分三排，黑底与白漆在纵向断开。
    drains=(132,166,200,234)
    line=stripe('运动区西路',1,list(zip([.4]+[d+.39 for d in drains],
                                       [d-.39 for d in drains]+[330.8])))
    ds=lengths(line)
    for d in drains:
        x,y,a=path_point(line,ds,d)
        b.box(x,y,.005,.78,.446,.012,'Metal.Black',a)
        for j in range(-7,8):
            b.box(x+.053*j*cos(a),y+.053*j*sin(a),.015,.022,.438,.012,'Metal.Iron',a)
        for j in (-3,-1,1,3):
            b.box(x-.071*j*sin(a),y+.071*j*cos(a),.015,.78,.019,.014,'Metal.Iron',a)
    b.link('道路 · 路缘白实线与铸铁雨水篦')
    # D025 龙湖北路，朝南可读。只刻能辨认的字。
    x,y=-65.2,365.94
    b=Mesh()
    b.cyl(x,y,1.26,.056,2.6,'Metal.White',12)
    b.box(x,y,2.49,1.44,.068,.53,'Metal.White')
    b.box(x,y-.04,2.55,1.43,.016,.397,'Metal.Blue')
    b.link('龙湖北路 · 蓝底白字路牌')
    lettering('龙湖北路',x,y-.055,2.582,1.02,.191,.01,'Metal.White',font='simhei.ttf')
    lettering('Long Hu Bei Lu',x,y-.054,2.414,.44,.046,.008,'Metal.White',font='simhei.ttf')
    for s,label in ((-1,'西'),(1,'东')):
        lettering(label,x+s*.536,y-.041,2.293,.069,.069,.008,'Metal.Blue',font='simhei.ttf')
    nav.disk('龙湖北路牌',x,y,.064,0,2.76)


def planting(ground):
    # 树坑只落草地，坡岸另取地形高程。留足门洞、场地出入口与人行净宽。
    rng=Random(20261226)
    def area(a,c,p):return (c[0]-a[0])*(p[1]-a[1])-(c[1]-a[1])*(p[0]-a[0])
    def unpack(p):return p[0]/S,-p[-1]/S
    def index(tris):
        d={}
        for t in tris:
            p,q,r=[v[:2] for v in t]
            if area(p,q,r)<0:q,r=r,q
            for u in range(int(min(p[0],q[0],r[0])//12),int(max(p[0],q[0],r[0])//12)+1):
                for v in range(int(min(p[1],q[1],r[1])//12),int(max(p[1],q[1],r[1])//12)+1):
                    d.setdefault((u,v),[]).append((p,q,r))
        return lambda x,y:any(area(a,b,(x,y))>=0 and area(b,c,(x,y))>=0 and area(c,a,(x,y))>=0
                              for a,b,c in d.get((x//12,y//12),()))
    court=index(ground['dongCourt'])
    grass=index(ground['grass'])
    paved=index([[unpack(p) for p in t] for f in nav.info['surfaces'] if f['kind']!='terrain' for t in f['triangles']])
    clear=[(unpack(t['position']),2.171) for t in nav.info['teleports']]
    for op in nav.info['openings']:
        a,b=unpack(op['left']),unpack(op['right'])
        clear.append((mix(a,b,.5),min(4.87,.5*dist(a,b)+.994)))
    for r in nav.info['routes']:
        line=[unpack(p) for p in r['centerline']]
        for a,b in zip(line,line[1:]):
            n=ceil(dist(a,b)/1.721)
            gap=3.74 if '顶层横行' in r['name'] else 1.591
            clear.extend((mix(a,b,j/n),gap) for j in range(n+1))
    for b in nav.info['blockers']:
        if b['kind']=='circle':clear.append((unpack(b['center']),b['radius']/S+2.056))
    def room(x,y,gap,bank=False):
        if court(x,y):return False
        if not bank and not grass(x,y):return False
        if any(paved(x+dx,y+dy) for dx,dy in [(0,0),(gap,0),(-gap,0),(0,gap),(0,-gap)]):return False
        if any((x-u)**2+(y-v)**2<r*r for (u,v),r in clear):return False
        return True
    def plant(x,y,size=1.,kind='row',angle=0,staked=False):
        # 北门前坪从人行街延伸到柱脚，两株原有乔木分到前坪两侧。
        if 126.32<y<126.55:
            if 167.49<x<167.54: x,y=158.81,120.47
            elif 175.46<x<175.52: x,y=193.67,120.64
        bank=kind=='willow'
        if not room(x,y,1.39 if bank else .701,bank):return
        seed=rng.randrange(2 if kind!='row' else 3)
        z=height_at(x,y)
        k=size*rng.uniform(.848,1.132)
        # 8785 从二桥看厚德园，场地围网前为较低的幼树。
        if 40<x<117 and 364<y<379:k*=.458 if x<74 else .651
        h=k*rng.uniform(.936,1.18)
        if bank:
            data,name=bank_willow(seed),'水岸垂柳'
        else:
            data,name=street_tree(x,y,seed,kind)
        place(data,name,x,y,z,rng.random()*pi*2,(k,k,h))
        if staked:place(support(),'护树木撑',x,y,z,angle)
        nav.disk(name,x,y,.645 if staked else .205*k,z-.227,z+h*3.31)
        clear.append(((x,y),5.55 if bank else 3.95*k))
    def avenue(path,step=8.07,size=1.,flowers=0,stakes=False):
        for j,(x,y,a) in enumerate(intervals(path,step,2.42)):
            spring=flowers and j%flowers==0
            plant(x,y,size,'flower' if spring else 'row',a,stakes or spring)
    lanterns=[]
    def court_lamp(x,y,a):
        if not room(x,y,.226):return
        z=height_at(x,y)
        place(lantern(),'庭院灯',x,y,z,a)
        nav.disk('路灯',x,y,.13,z-.1,z+3.82)
        lanterns.append(nav.xyz((x+.56*cos(a),y+.56*sin(a),z+3.18)))
        clear.append(((x,y),2.073))
    def lamps(path,arm=None):
        for j,(x,y,a) in enumerate(intervals(path,25.6,5.87)):
            if arm is not None:
                court_lamp(x,y,a+arm)
            elif room(x,y,.226) or (court(x,y) and 115<x<116 and 242<y<243):
                # 保留展板北端原有分叉路灯，灯脚落在新铺面。
                lamp(x,y,height_at(x,y) if court(x,y) else 0,a,.861+.055*cos(j))
                clear.append(((x,y),2.073))
    roads={n:(w,path) for n,w,path in ROADS}
    # U15、A24。灯头在步道上方，杆身退到白路缘外。
    for key,side in [('东教学路',-1),('北区干路',-1),('运动区西路',1),('北侧横街',-1),('宿舍区横街',1),
                     ('西两院之间',1),('西区北支',-1),('球场南路',1),('汇德楼东路',1),('东北球场西路',-1),
                     ('北支桥东引道',1),('食堂东路',1),('田径场南环路',1),('东区辅路',-1),
                     ('汇德楼后路',1),('西桥引道',1),('门内环道东',-1),('门内环道西',1)]:
        w,path=roads[key]
        arm=-side*pi/2 if key in ('运动区西路','北侧横街') else None
        lamps(offset(path,side*(.5*w+2.335)),arm)
    # 北苑与培训楼前避开看台顶层，TY02 东沿步道外缘朝场内挑灯。
    for x,y in [(-178,496.64),(-138,498.15)]:court_lamp(x,y,pi/2)
    for y in (385,406,428,449):court_lamp(121.54,y,pi)
    for path in [[(-122,147.78),(-70,149.923)],[(70,151.18),(213,152.91)],
                 [(211.962,193),(211.962,326)],
                 [(-78.04,339),(-69.12,477)]]:
        lamps(path)
    # 分叉灯沿坡顶外侧落脚，给西岸下行石阶和北岸转弯处照明。坡面取实际高程。
    for x,y,a in [(-115.2,233,0),(-115.15,257,0),(-113.3,273,-.21),(-103.8,302,-.52),
                  (-80.95,328,-.83),(-56,344,-1.18),(-29.11,354,-1.39),
                  (38.41,283,0),(39.8,302,.08),(43.82,332,.09)]:
        if room(x,y,.317,True):
            lamp(x,y,height_at(x,y),a,.858)
            clear.append(((x,y),2.073))
    # U07 内广场尚有一列方池小乔。首棒沿另一侧的方池保留。
    for side in (-1,1):
        for j,x in enumerate((41.71,50.35,58.99,76.27,84.91,93.55,102.19,110.83,119.47,128.11)):
            tree(side*x,33.827,.028,.809+.022*sin(j),j,bloom=j in (1,5,9))
            clear.append(((side*x,33.827),3.11))
    # 航拍 4.3 秒，校墙外明德路紫荆和三角护树架。东门处断开。
    for a,b in ((5,122.79),(158.4,508.17)):
        path=[(227.34,a),(227.34,b)]
        for j,(x,y,k) in enumerate(intervals(path,8.28)):
            plant(x,y,1.062,'flower' if j%3!=2 else 'shade',k,True)
            if j%3!=2:
                place(hedge(),'明德路外侧花篱',x,y,0,pi/2,(1.18,1,.922))
                nav.block('明德路外侧花篱',x,y,1.061,5.718,0,.554)
    avenue([(-285.18,-18.26),(-45,-18.26)],8.642,1.09,6)
    avenue([(49.4,-18.26),(219.4,-18.26)],8.642,1.09,6)
    avenue([(254.51,-22),(254.51,524.8)],9.923,1.26)
    for y1,y2 in ((8,126),(159,221),(224,336),(349,468)):
        avenue([(211.156,y1),(210.414,y2)],7.64,1.035,5)
    # U02 跑道南缘与篮球场边双行树，植株错开进场与活动看台。
    for y in (223.118,302.069,313.105):
        avenue([(-263.5,y),(-145.01,y-.23)],6.36,.928,0,y==302.069)
    avenue([(-262.8,229),(-262.95,487)],7.82,1.064)
    # 东看台顶层比树池高 1.84 m，边线避让低垂树冠。
    avenue([(-97.73,363),(-98.33,471.25)],8.96,.919)
    avenue([(-71.09,358.91),(-69.83,486.27)],7.247,1.004,7)
    avenue([(-267.15,493.19),(-214.19,494.14),(-148,496.63),(-72.32,498.85)],7.74,.925)
    avenue([(-261.91,511.42),(-212,511.12),(-158,512.78),(-72.38,514.12)],8.38,.93,6)
    for y in (544.,554.31):
        avenue([(-259.43,y),(-161.69,y)],7.16,.92)
    # 楼间和道路两侧的行道树限在铺地外，路口、坡脚与临近镜头处不封闭。
    for key,side,gap,density,flowers in (
        ('田径场南环路',1,3.,8.963,5),('汇德楼东路',1,3.89,7.297,6),
        ('西两院之间',1,3.338,7.927,0),('西两院之间',-1,3.281,7.8,4),
        ('西区北支',1,3.17,6.725,5),('北区干路',-1,3.649,7.76,0),
        ('北区干路',1,4.596,8.93,6),('东北球场西路',1,3.16,7.114,0),
        ('东北球场西路',-1,3.16,7.114,6),('北支桥东引道',1,3.65,7.95,0),
        ('北支桥东引道',-1,3.65,8.223,4),('食堂东路',-1,3.24,7.81,6),
        ('汇德楼后路',1,3.97,7.23,0),('运动区西路',1,4.02,8.41,0),
        ('门内环道西',-1,2.637,8.177,3),('东教学路',1,3.52,7.61,4)):
        w,path=roads[key]
        avenue(offset(path,side*(w/2+gap)),density,1.087,flowers)
    for x,lo,hi in [(135.93,184.46,241),(130.55,248.83,331),(132.1,405,468),(135.5,347,357),
                    (57.35,234,307),(68.327,305,334),(100.41,304.88,327.16)]:
        avenue([(x,lo),(x,hi)],7.192,1.01,5)
    for y in (350.815,374.038,458.96):
        avenue([(59.64,y),(116.11,y+.08)],7.24,.956,4)
    for start,end in (((-121.69,150.066),(-68.62,151.11)), ((67.28,152.63),(207.821,153.928)),
                      ((-104,124.97),(-129.5,124.46)), ((117.241,126.907),(209.82,126.11)),
                      ((105.083,314.1),(83.264,322.46)), ((160.4,36.98),(197.51,37.171)),
                      ((-199.69,590.88),(-249.67,589.423)), ((-262.7,486),(-260.69,579.68))):
        avenue([start,end],7.849,1.017,6)

    # 按 U10/U17/U28 补齐河汊与北渠柳带。避开桥的投影、低平台和既有近景树。
    shore=offset(SHORE,-6.394,True)
    for j,(x,y,a) in enumerate(intervals(shore+[shore[0]],15.39)):
        if x< -276 or y>526:continue
        if any(dist((x,y),unpack(p))<.5*b['width']/S+5.144 for b in nav.info['bridges']
                for p in b['centerline']):continue
        if not (-108<x<33 and 192<y<344) and not (-57<x<10 and 482<y<495):
            plant(x,y,rng.uniform(.947,1.267),'willow',a)
    # 林荫带，镜头后景的疏植空地。组团地块内不随机散点。
    for x1,y1,x2,y2,count in (
        (-274,110,-163,154,31),(-273,172,-152,211,64),
        (-278,554,-250,584,12),(-202,512,-190,540,7),(-159,520,-153,566,9),
        (-50,370,-14,474,66),(-39,510,-17,539,19),(-44,202,38,254,17),
        (23,381,39,467,17),(55,517,132,529,8),(173,480,209,507,12),
        (-118,356,-68,495,17),(82,307,141,332,11),(-102,148,-68,195,11),
        (-279,326,-274,465,17),(197,159,211,177,4),(191,28,214,119,6)):
        for i in range(count):
            x,y=rng.uniform(x1,x2),rng.uniform(y1,y2)
            if any(a-.9<x<b+.9 and c-.9<y<d+.9 for a,c,b,d in LOTS.values()):continue
            plant(x,y,rng.uniform(.927,1.441),'row')
    # 旧手植位中实际生成过一株，保留其品种、冠幅、高度、旋转的抽样顺序，避免改变别区林相。
    rng.randrange(2)
    for _ in range(3):rng.random()
    # 汇德西路和东门内侧。东苑五处原手植位全部退为硬铺。
    for x,y in ((-71.21,150.309),(-72.331,158.73),(-70.24,166.433),(-77.1,178.97),(204.81,127.343)):
        plant(x,y,1.263 if x<0 else .954,'shade')
    # 9063 的护栏后树带。人行通道、看台梯口以实有路线校核。
    avenue([(-96.81,345.3),(-96.29,468.49)],6.384,1.285,6)
    avenue([(-194.38,312.42),(-135.8,312.41),(-112.94,329)],6.41,1.142,3)
    for i in range(3):
        avenue([(-276.82+i*4.72,35.1),(-276.18+i*4.72,108.7)],7.186,1.247,4)
    # 明德路马路牙和侧门两侧的低篱，4361 近景。
    curb=Mesh()
    for y0,y1 in [(4.,124.),(159.,509.)]:
        for j in range(round(y1-y0)):
            # 外侧黑白相间石帽跟着坡口变高，车行侧留出 8 mm 滴水线。
            a,c=y0+j+.006,y0+j+.994
            p=(230.86,a,height_at(230.86,a)+.003)
            q=(230.86,c,height_at(230.86,c)+.003)
            curb.beam(p,q,.264,.005,'Stone.Pearl' if j%2 else 'Stone.Basalt')
        for j in range(int((y1-y0-8)/8.33)):
            y=y0+6.+8.33*j
            if room(225.46,y,.33):
                place(hedge(),'校墙脚绿篱',225.46,y,0,pi/2,(1.15,1.35,1.21))
                nav.block('校墙脚绿篱',225.46,y,1.43,5.613,0,.686)
    curb.link('明德路 · 黑白侧石')
    # 东侧羽叶乔木位于球场和四德园两条步道之间，避开厚德园入口。
    for y in (392,399,422,436,443):
        plant(121.54,y)
    # B323：棒2北段花池东端，避开棒2既有植株及廊台侧栏。
    x,y=-56.8,204.15
    z=height_at(x,y)
    place(palm(True),'毛石花池苏铁',x,y,z)
    nav.disk('苏铁',x,y,.24,z-.2,z+1.6)
    # 漫游夜景分别按扁灯头和吊灯灯芯定位。
    from kit import scene
    nav.info['streetLights']=[nav.xyz((obj.location.x/S,obj.location.y/S,
                            obj.location.z/S+obj.scale.z/S*5.01))
            for obj in scene.objects if obj.type=='MESH' and obj.data.name.startswith('路灯 · 分叉')]+lanterns
    nav.routes({'宿舍前街至东苑正门':[(138.89,273.5),(121.93,273.5),(117.92,274.84),(113.4,285),(99.23,285)],
        '明德路春花行道':[(229.394,166.44),(229.394,474.81)]})
    print('PLANT',len(nav.info['streetLights']),'streetlights',sum(b['name'] in
          ('沿街乔木','春紫荆','水岸垂柳') for b in nav.info['blockers']),'new trees')

def _infill(ground,walls):
    '''最后一批共享实例。以实际铺装、全层导航及既有树位作退界。'''
    from collections import Counter
    from plan import FENCE,PARK_TOE
    from foliage import bush
    rng=Random(42127)
    def xy(p):return p[0]/S,-p[-1]/S
    def inside(x,y,poly):
        hit=False
        for (u,v),(w,t) in zip(poly,poly[1:]+poly[:1]):
            if (v>y)!=(t>y) and x<u+(y-v)*(w-u)/(t-v):hit=not hit
        return hit

    # 按 8 m 格索引。树干与低灌木按占地退让，楼体、连桥和高栏另留树冠空间。
    cells={}
    def reserve(poly,pad=0,tall=False):
        xs,ys=zip(*poly)
        l,r,b,t=min(xs),max(xs),min(ys),max(ys)
        margin=pad+5.2
        item=(l,r,b,t,poly,pad,tall)
        for i in range(int((l-margin)//8),int((r+margin)//8)+1):
            for j in range(int((b-margin)//8),int((t+margin)//8)+1):
                cells.setdefault((i,j),[]).append(item)
    def free(x,y,foot,crown):
        if not inside(x,y,FENCE):return False
        for l,r,b,t,p,extra,tall in cells.get((x//8,y//8),()):
            gap=extra+(crown if tall else foot)
            if x<l-gap or x>r+gap or y<b-gap or y>t+gap:continue
            if len(p)>2 and inside(x,y,p):return False
            for (u,v),(w,h) in zip(p,p[1:]+p[:1]):
                dx,dy=w-u,h-v
                f=max(0,min(1,((x-u)*dx+(y-v)*dy)/(dx*dx+dy*dy or 1)))
                if (x-u-f*dx)**2+(y-v-f*dy)**2<gap*gap:return False
        return True
    def line(path,pad,tall=False):
        for a,b in zip(path,path[1:]):reserve([a,b],pad,tall)
    for key in ('asphalt','plaza','lake'):
        for tri in ground[key]:reserve(tri)
    reserve(PARK_TOE)
    # 新广场已按实际三角面注册为 paving，补植同样避让。
    for a,b,c,d in ((139.5,181.5,144.5,185.0),LOTS['东门'],(-41,-12,41,19)):
        reserve([(a,b),(c,b),(c,d),(a,d)],.35,True)
    for s in nav.info['surfaces']+nav.info['upperSurfaces']:
        kind=s['kind']
        if kind=='terrain':continue
        pad=1.1 if kind in ('stairs','ramp','landing') else 0
        for tri in s['triangles']:
            reserve(list(map(xy,tri)),pad,kind in ('arcade','gallery','bridge','stand','corridor','dorm','teachingFloor'))
    for r in nav.info['routes']:line(list(map(xy,r['centerline'])),1.28)
    for op in nav.info['openings']:reserve([xy(op['left']),xy(op['right'])],1.75)
    for t in nav.info['teleports']:reserve([xy(t['position'])],2.1)
    stems=[]
    for b in nav.info['blockers']:
        name=b['name']
        if b['kind']=='circle':
            p=xy(b['center'])
            reserve([p],b['radius']/S+.12)
            if name in ('沿街乔木','春紫荆','乔木','院树','树池','垂柳','水岸垂柳','路灯','长坡树木支撑','临湖棕榈','羽叶乔木','黄花风铃木','苏铁'):
                stems.append(p)
        elif b['kind']=='polyline':
            line(list(map(xy,b['line'])),b['radius']/S+.17,not name.startswith('校界'))
        elif not name.startswith('龙湖水面'):
            reserve(list(map(xy,b['polygon'])),.24,b['maxY']>1.9)
    # 两层错植，先排整行树，再在树间和外侧补花灌。坡岸沿切线布置、逐株取高程。
    shrubs=[]
    def belt(path,step,size,style,spacing=1.88):
        wall=style=='墙'
        for j,(x,y,a) in enumerate(intervals(path,step,2.72)):
            willow=style=='柳' and j%4!=3
            flower=not willow and not wall and (j%3==1 or style=='花' and j%2==0)
            k=size*rng.uniform(.91,1.06)
            if wall and abs(height_at(x,y))>.01:continue
            if any((x-u)**2+(y-v)**2<(4.55 if willow else 3.69)**2 for u,v in stems):continue
            foot=.26 if wall else 1.36 if willow else .43
            if not free(x,y,foot,(4.6 if willow else 3.5)*k):continue
            z=height_at(x,y)
            seed=j%2
            kind='flower' if flower else 'shade' if wall or style=='岸' else 'row'
            mesh,name=(bank_willow(seed),'水岸垂柳') if willow else street_tree(x,y,seed,kind)
            h=rng.uniform(1.29,1.51) if wall else max(.91,k*rng.uniform(.98,1.16))
            place(mesh,name,x,y,z,a+j*2.4,(k,k,h))
            nav.disk(name,x,y,(.34 if willow else .24)*k,z-.28,z+3.31*h)
            stems.append((x,y))
            reserve([(x,y)],.31*k)
            counts[name]+=1
        if spacing:shrubs.append((path,spacing,style))

    def finish(label):
        for path,step,style in shrubs:
            for j,(x,y,a) in enumerate(intervals(path,step,1.1)):
                k=min(1.68,step*.86)
                if not free(x,y,.81*k,.81*k):continue
                bloom=style!='墙' and j%9<4
                color='Leaf.Wine' if not bloom and j%13<3 else 'Leaf.Moss'
                z=height_at(x,y)
                place(bush(color,bloom),'花灌木' if bloom else '低绿篱',x,y,z,a,
                      (k,min(1.04,k),rng.uniform(.82,1.21)))
                reserve([(x,y)],.28)
                counts['花灌木' if bloom else '低绿篱']+=1
        print('PLANT +',label,sum(counts.values()),dict(counts))
        counts.clear()
        shrubs.clear()
    counts=Counter()
    for gap,step,size,style in [(5.62,5.87,.95,'柳'),(10.06,6.21,1.03,'岸')]:
        bank=offset(SHORE,-gap,True)
        belt(bank+[bank[0]],step,size,style,1.62 if style=='柳' else 0)
    low=offset(SHORE,-1.92,True)
    shrubs.append((low+[low[0]],1.74,'岸'))
    finish('龙湖全岸')

    def streets(names):
        for name,w,path in ROADS:
            if name not in names:continue
            for side in (-1,1):
                belt(offset(path,side*(w/2+3.28)),5.34,.95,'街',1.51)
    streets(('运动区西路','田径场南环路','球场南路','球场北路'))
    for path in [[(-257,318),(-252,486)],[(-247,312.8),(-201,314.1)],
                 [(-248,492),(-201,493.4)],[(-265,205),(-155,205)]]:
        belt(path,5.4,1.11,'街')
    # 球场靠内一排位于球场前坪和人行道之间，不随车道弯入球场。
    belt([(-258,301.61),(-222,301.61),(-180,301.43)],4.85,.82,'街',.96)
    belt([(-260,223.67),(-226,223.65),(-151,222.9)],4.93,.85,'街',.97)
    finish('体育馆与运动区')

    streets(('宿舍区横街','宿舍区中路','东区辅路','食堂东路'))
    for x,lo,hi in [(137,188,241),(134,251,331),(119.9,348,374),(131.5,409,470),
                    (210.6,189,325),(201,350,466),(186.7,355,399),(198.8,421,467)]:
        belt([(x,lo),(x,hi)],5.04,.89,'花',1.55)
    for y,x1,x2 in [(238.9,144,208),(329.6,139,210),(353.5,128,206),
                    (404.7,125,204),(417.9,140,205),(470,142,206)]:
        belt([(x1,y),(x2,y)],5.09,.92,'花',1.57)
    belt([(142,251.04),(207,251.04)],4.87,.76,'花',.96)
    finish('四德园与东区街巷')

    # 校墙折线自南门西端顺时针，右侧为校内。沿实际断墙留出水口和两座校门。
    for path in walls:
        belt(offset(path,-2.52),5.52,1.18,'墙',0)
        belt(offset(path,-.72),5.48,.82,'墙',0)
        # 分段检查整条篱带，东、南墙贴近步道处收窄横向尺度。
        for p,q in zip(path,path[1:]):
            a=atan2(q[1]-p[1],q[0]-p[0])
            u,v=cos(a),sin(a)
            tight=(abs(v)>.7 and p[0]>180) or max(p[1],q[1])<3
            n=max(1,round(dist(p,q)/(1.91 if tight else 5.22)))
            step=dist(p,q)/n
            for j in range(n):
                x,y=mix(p,q,(j+.5)/n)
                for gap,width in ((1.26,.84),(.72,.31)):
                    X,Y=x+gap*v,y-gap*u
                    r=.85*width+.04
                    if abs(height_at(X,Y))>.01:continue
                    if all(free(X+step*i*u/22,Y+step*i*v/22,r,r) and
                           abs(height_at(X+step*i*u/22,Y+step*i*v/22))<.01
                           for i in range(-12,13)):
                        place(hedge(),'校墙内绿篱',X,Y,0,a,(step/5.3,width,1.07))
                        counts['绿篱段']+=1
                        break
    finish('四面校墙内侧')

def clear_exhibit_grove():
    # 展板模块先于街景生成。只撤东南角旧植株和被广场取代的弧形砖带，保留展板及北弧。
    import bpy
    def grove(x,y):return 101<x<115 and 232<y<250
    for o in list(bpy.data.collections['20 文苑 · 沿街展板及曲径'].objects):
        if o.name=='高校介绍弧形砖路' or (o.name.startswith(('行道树','文苑 · 落花小木'))
                and grove(o.location.x/S,o.location.y/S)):
            bpy.data.objects.remove(o,do_unlink=True)
    nav.info['blockers'][:]=[b for b in nav.info['blockers'] if not
        (b['name']=='乔木' and grove(b['center'][0]/S,-b['center'][1]/S))]
    nav.info['surfaces'][:]=[s for s in nav.info['surfaces'] if s['name']!='高校介绍弧形砖路']


def build():
    clear_exhibit_grove()
    group('21 道路 · 门坪与校园林带')
    aprons()
    pedestrian_squares()
    ground=json.loads(Path(__file__).with_name('ground.json').read_text('utf8'))
    crossings(ground['crossings'])
    road_details()
    planting(ground['mesh'])
    _infill(ground['mesh'],ground['wall'])
