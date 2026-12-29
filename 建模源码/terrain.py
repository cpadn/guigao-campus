"""场地、道路与水体。ground.json 是平面布尔与三角化缓存，由 pave.py 在建模前离线生成。"""
from pathlib import Path
import json
from plan import *
from kit import Mesh,group,pt,rect,material
import navdata as nav

def build():
    group('01 地形 · 交通骨架')
    g=json.loads(Path(__file__).with_name('ground.json').read_text('utf8'))
    material('Dongyuan.Granite','c3c2be',.69,0,49)
    material('Dongyuan.Grout','898986',.81)
    colors={'dongCourt':'Dongyuan.Granite','park':'Grass.Lawn','grass':'Grass.Lawn','asphalt':'Asphalt','kerb':'Stone.Pearl','walk':'Paving.Rose',
            'gate':'Stone.Granite','shop':'Paving.Rose',
            'plaza':'Paving.Ground','lake':'Lake.Jade','low':'Grass.Shade','slope':'Grass.Hill'}
    raised={'dongCourt','kerb','walk','gate','shop'}
    labels={'dongCourt':'东苑至弘德楼 · 花岗岩广场','gate':'南门 · 石球路肩与坡口','shop':'汇德楼西翼 · 赤陶砖扇形广场'}
    _bank_tri.clear()
    street_edges={}
    nav.info['shoulderHeight']=nav.metric(g['shoulder'])
    for key,triangles in g['mesh'].items():
        if key not in raised and key not in ('slope','park'):
            z={'low':BANK,'lake':WATER}.get(key,0.)
            triangles=[[pt(p,z) for p in t] for t in triangles]
        b=Mesh()
        if key in ('slope','park'):
            # 共享相邻草面顶点以连续计算法线。实际高程面与导航仍是同一批三角形。
            points={}
            for tri in triangles:
                face=[]
                for v in tri:
                    p=tuple(v)
                    if p not in points:
                        points[p]=len(b.v)
                        b.v.append(p)
                    face.append(points[p])
                b.face(tuple(face),colors[key],True)
        else:
            for tri in triangles:b.patch(tri,colors[key])
        name=labels.get(key,'场地 · '+key)
        if key in raised:
            # 仅对道路侧和草坪侧的外边补立面，抵消三角网内边及侧石和人行道的共边。
            for tri in triangles:
                for a,c in zip(tri,tri[1:]+tri[:1]):
                    u,v=tuple(a),tuple(c)
                    if (v,u) in street_edges:del street_edges[v,u]
                    else:street_edges[u,v]=key
            nav.surface(name,'paving',triangles)
        b.link(name)
        if key in raised or key in ('slope','low','park'):
            for t in triangles:
                x,y,_=zip(*t)
                for i in range(int(min(x)//5),int(max(x)//5)+1):
                    for j in range(int(min(y)//5),int(max(y)//5)+1):
                        _bank_tri.setdefault((i,j),[]).append(t)
            if key not in raised:nav.surface({'slope':'草坡','low':'低滩','park':'荷花亭高草坡'}[key],'terrain',triangles)
    b=Mesh()
    for (a,c),key in street_edges.items():
        b.patch([pt(a,-.038),pt(c,-.038),c,a],'Stone.Pearl' if key=='kerb' else 'Stone.Granite')
    b.link('道路 · 花岗岩侧石立面及步道收边')
    b=Mesh()
    for tri in g['dongJoints']:b.flat(tri,.045,'Dongyuan.Grout')
    b.link('东苑 · 广场大砖灰缝')
    b=Mesh()
    for tri in g['edgeLine']:b.flat(tri,.008,'Paving.Edge')
    b.link('礼仪横街 · 灰石缘内白线')
    # 在缓存水域的东岸沿新弧台的实际弧线退让，水面与原缓存均保持连续。
    from lake_decks import EAST_EDGE
    for i,p in enumerate(g['waterBlocks']):
        if list(SHORE[108]) in p:
            a,c=p.index(list(SHORE[108])),p.index(list(SHORE[105]))
            p=p[:a]+EAST_EDGE+p[c+1:]
        nav.poly('龙湖水面 '+str(i+1),p,-5,4)
    b=Mesh()
    for path,z0,z1,m in [(BOUNDARY,-4.9,0,'Stone.Slate'),(SHORE,-3.15,BANK,'Stone.Granite')]:
        for i,(p,q) in enumerate(zip(path,path[1:]+path[:1])):
            if path is SHORE and i in CANAL:continue
            row=[pt(p,z0),pt(q,z0),pt(q,z1),pt(p,z1)]
            b.patch(row if path is BOUNDARY else row[::-1],m)
    b.link('场地 · 外缘与挡墙')
    canal()
    walls(g['wall'])
    for i,line in enumerate(g['wall']):
        nav.barrier('校界 '+str(i+1),line,.198,-3,3.04)

def height_at(x,y):
    """树根、台阶接地用实际坡面重心插值。入参/返回值均为八道底图米。"""
    for a,b,c in _bank_tri.get((x//5,y//5),()):
        if min(a[0],b[0],c[0])-.0001<=x<=max(a[0],b[0],c[0])+.0001 and min(a[1],b[1],c[1])-.0001<=y<=max(a[1],b[1],c[1])+.0001:
            dx,dy=b[0]-a[0],b[1]-a[1]; ex,ey=c[0]-a[0],c[1]-a[1]
            den=dx*ey-dy*ex
            if abs(den)<1.e-10: continue
            u,v=((x-a[0])*ey-(y-a[1])*ex)/den,((y-a[1])*dx-(x-a[0])*dy)/den
            if u>=-.0002 and v>=-.0002 and u+v<=1.0002:
                return a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])
    return 0.
_bank_tri={}

def walls(lines):
    """IMG_4361 浅砖墙脚和过梁、黑铁艺双横杆、独立四坡墩帽与通长瓦顶。"""
    from kit import place,material
    from functools import lru_cache
    material('Wall.Boundary','e8e1d4',.75,.02,46)
    material('Wall.BrickPier','c48366',.75,.02,52)
    def pier(b,x):
        b.box(x,0,1.357,.527,.538,2.714,'Wall.BrickPier')
        for z,w,d,h,m in [(.095,.611,.615,.19,'Stone.Pearl'),(2.42,.569,.606,.071,'Stone.Pearl'),
                            (2.604,.61,.653,.287,'Wall.Boundary'),(2.76,.744,.717,.13,'Wall.Light'),
                            (2.832,.752,.742,.041,'Stone.Marble')]:
            b.box(x,0,z,w,d,h,m)
        b.loft([pt(p,2.856) for p in rect(x,0,.763,.751)],
               [pt(p,3.002) for p in rect(x,0,.257,.243)],'Tile.Clay')
        b.box(x,0,3.017,.301,.297,.042,'Tile.Red')
    @lru_cache(None)
    def panel(n):
        b=Mesh()
        for j in range(n):
            x=j*4.1
            pier(b,x)
            b.box(x+2.05,0,.236,4.10,.298,.49,'Wall.Boundary')
            b.box(x+2.05,0,.096,4.10,.346,.211,'Stone.Pearl')
            b.box(x+2.05,0,.481,4.1,.382,.083,'Stone.Marble')
            for z in (.619,1.621,1.796):
                b.box(x+2.05,0,z,3.714,.073,.059,'Metal.Black')
            for k in range(17):
                u=x+.41+3.28*k/16
                b.box(u,0,1.179,.044,.045,1.338,'Metal.Black')
            b.box(x+2.05,0,2.023,4.103,.284,.389,'Wall.Boundary')
            b.box(x+2.05,0,2.233,4.103,.387,.066,'Stone.Marble')
            b.box(x+2.05,0,2.293,4.103,.463,.057,'Wall.Ivory')
            for s in (-1,1):
                low=[(x,.291*s,2.337),(x+4.1,.291*s,2.337)]
                roof=[*low,(x+4.1,0,2.552),(x,0,2.552)]
                b.patch(roof if s<0 else roof[::-1],'Tile.Clay')
                b.beam(*low,.067,.068,'Tile.Red')
                for k in range(19):
                    u=x+.286+.196*k
                    b.beam((u,0,2.555),(u,s*.302,2.352),.052,.032,'Tile.Ridge')
            b.tube((x,0,2.561),(x+4.1,0,2.561),.067,'Tile.Red',8)
        return b.data('校界 · %d跨白基铁艺与红瓦帽'%n)
    for line in lines:
        for p,q in zip(line,line[1:]):
            length=dist(p,q)
            a=atan2(q[1]-p[1],q[0]-p[0])
            count=max(1,round(length/4.1))
            for j in range(0,count,4):
                n=min(4,count-j)
                x=p[0]+j*length*cos(a)/count
                y=p[1]+j*length*sin(a)/count
                place(panel(n),'校界矮墙',x,y,0,a,(length/count/4.1,1,1))
    b=Mesh()
    for line in lines:
        end=Mesh()
        pier(end,0)
        end.link('校界 · 收墩',*line[-1])
    # 对外道路标线，校内礼仪横街和双桥保留实拍无遮挡的黑色路面
    for s in (-1,1):
        b.flat(rect(-26,-33+s*.114,537,.084),.012,'Gold.Star')
        b.flat(rect(241+s*.114,255,.084,589),.012,'Gold.Star')
        for j in range(61):
            x=-287+8.38*j
            if abs(x)>38:b.flat(rect(x,-33+s*4.571,3.81,.128),.013,'Paving.Edge')
        for j in range(67):
            y=-18+8.38*j
            if abs(y-143)>13:b.flat(rect(241+s*4.86,y,.121,3.81),.013,'Paving.Edge')
    b.link('明德路及纬七路 · 路面细部')


# B84–87、109。陆侧保留缓存的高草坡，低滩贴水的一段以斜面入水。
CANAL=(*range(3,40),*range(124,149),*range(251,277),*range(350,389))
def canal():
    from random import Random
    from kit import mix
    rng=Random(109)
    toe=offset(SHORE,.96,True)
    inner=offset(SHORE,-1.53,True)
    outer=offset(SHORE,-2.81,True)
    b=Mesh()
    faces=[]
    for i in CANAL:
        j=i+1
        b.patch([pt(SHORE[i],BANK),pt(SHORE[j],BANK),pt(toe[j],WATER-.18),pt(toe[i],WATER-.18)],'Grass.Hill')
        a,c,p,q=inner[i],inner[j],outer[i],outer[j]
        faces.append([pt(x,BANK+.038) for x in (a,p,q,c)])
        b.prism([a,p,q,c],BANK-.027,BANK+.031,'Stone.Slate')
        n=round(dist(a,c)/.28)
        for k in range(n):
            u,v=(k+.018)/n,(k+.982)/n
            b.flat([mix(a,c,u),mix(a,c,v),mix(p,q,v),mix(p,q,u)],BANK+.038,rng.choice(('Stone.Granite','Bridge.Paver','Stone.Pearl')))
        for k in range(6):
            x,y=mix(toe[i],toe[j],(k+.45)/6)
            b.ball(x,y,WATER+.018,rng.uniform(.27,.41),rng.choice(('Stone.Slate','Stone.Silt','Stone.Granite')),7,4,(1.22,1,.72))
    b.link('水渠 · 梯形草坡、毛石护脚与灰砖检修道')
    nav.surface('水渠维护道','path',faces)
