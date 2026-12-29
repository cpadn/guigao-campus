"""一次性平面预处理。修改路网、岸线或坡口后用系统 Python 重算，建模直接读 ground.json。"""
import json
from pathlib import Path
from shapely import MultiPoint, delaunay_triangles, contains_xy, covers, box, Polygon, LineString, Point, constrained_delaunay_triangles, get_parts
from shapely.ops import unary_union
from shapely import STRtree, set_precision
from math import dist
from functools import lru_cache
from plan import DONG_COURT, BOUNDARY, SHORE, ROADS, BRIDGES, BANK, PLAZA, FENCE, offset, LOW_DOCK, GARAGE, ARC_DECK, WEST_DECK, LOTS, oval

from plan import (PARK_PATHS, PARK_Z, PARK_WEST, PARK_TOE, PARK_TOP,
                  COURT_WALK, GATE_EDGE, GATE_BACK, GATE_WIDTH, GATE_LINK, SHOULDER, SHOP_COURT, SHOP_Z)

root=Path(__file__).resolve().parent
def loops(g):
    return [list(p.exterior.coords)[:-1] for p in get_parts(g) if p.geom_type=='Polygon']
def tri(g, elev=None):
    tris=[]
    for t in constrained_delaunay_triangles(g).geoms:
        v=list(t.exterior.coords)[:-1]
        if not t.exterior.is_ccw: v.reverse()
        tris.append([[round(x,5),round(y,5)]+([] if elev is None else [round(elev(x,y),5)]) for x,y in v])
    return tris
def ribbon(path,w):
    return LineString(path).buffer(w/2,quad_segs=4,cap_style='flat',join_style='round')
def hilltop():
    """路径两缘为受约束边。路肩、汀步和花坪下的土层共边，避免三角网横切 S 弯。"""
    foot=Polygon(PARK_TOE)
    crown=Polygon(PARK_TOP)
    trail=[]
    profiles={}
    under=[]
    for _,path,width,levels in PARK_PATHS+[('西阶',PARK_WEST,2.34,[0.,PARK_Z])]:
        left,right=offset(path,width/2),offset(path,-width/2)
        trail.append(Polygon(left+right[::-1]))
        for i,h in enumerate(levels):
            profiles[left[i]]=profiles[right[i]]=h
            if not i:continue
            a,b,c,d=(*left[i-1],levels[i-1]),(*right[i-1],levels[i-1]),(*right[i],h),(*left[i],h)
            under.extend(((a,b,c),(a,c,d)))
    cover=unary_union(trail)
    assert foot.contains(cover) and foot.contains(crown)
    # 路缘、台边及坡脚取高程样线，薄板样条平滑约束中间的土方。
    # 只细分有高差的带状区域，走道下仍逐横截面共用两端标高。
    import numpy as np
    from scipy.interpolate import RBFInterpolator
    (x0,y0),(x1,_)=PARK_WEST
    for x in np.linspace(x0,x1,15):
        for y in (y0-1.17,y0+1.17):
            profiles[x,y]=PARK_Z*(x-x0)/(x1-x0)
    for p in crown.exterior.segmentize(1.6).coords:
        if Point(p).distance(cover)>.27:profiles[p]=PARK_Z
    for p in foot.exterior.segmentize(1.55).coords:profiles[p]=0.
    smooth=RBFInterpolator(np.array(list(profiles)),np.array(list(profiles.values())),smoothing=.005)
    soil=foot.difference(cover)
    field=soil.difference(crown)
    xs,ys=np.mgrid[-25:43:1.0,206:283:1.0]
    mask=contains_xy(field.buffer(-.37),xs,ys)
    points=list(zip(xs[mask],ys[mask]))
    for part in get_parts(field):
        for line in [part.exterior,*part.interiors]:
            points.extend(line.segmentize(1.4).coords)
    faces=get_parts(delaunay_triangles(MultiPoint(points)))
    sheet=faces[covers(field,faces)]
    # 凹边余区仍按约束三角化，不越过路缘。对相同的平面点只求一次高度。
    patch=field.difference(unary_union(sheet))
    pieces=[t for t in [*sheet,*get_parts(constrained_delaunay_triangles(patch))] if t.area>1.e-8]
    xy=list(dict.fromkeys(q for t in pieces for q in list(t.exterior.coords)[:3]))
    value=dict(zip(xy,np.clip(smooth(np.array(xy)),0.,PARK_Z)))
    for q in xy:
        p=Point(q)
        if q in profiles:value[q]=profiles[q]
        elif x0<=p.x<=x1 and abs(abs(p.y-y0)-1.17)<1e-6:value[q]=PARK_Z*(p.x-x0)/(x1-x0)
        elif p.distance(foot.exterior)<.00001:value[q]=0.
        elif p.distance(crown.exterior)<.00001:value[q]=PARK_Z
        else:
            # 高台边与坡脚以二次曲线渐平。坡路收口和石阶边保留原断面。
            clearance=p.distance(cover)
            edge=min(p.distance(foot.exterior),p.distance(crown.exterior))
            if edge<2.1:
                u=min(1.,clearance/1.75)
                w=u*u*(3.-2.*u)*(1.-edge/2.1)**2
                rim=PARK_Z if p.distance(crown.exterior)<p.distance(foot.exterior) else 0.
                value[q]+=w*(rim-value[q])
    out=[]
    for t in pieces:
        v=list(t.exterior.coords)[:3]
        if not t.exterior.is_ccw:v.reverse()
        out.append([[round(x,5),round(y,5),round(float(value[x,y]),5)] for x,y in v])
    out+=tri(soil.intersection(crown),lambda x,y:float(value.get((x,y),profiles.get((x,y),PARK_Z))))
    out+=[[[round(a,5) for a in p] for p in face] for face in under]
    assert abs(sum(Polygon([p[:2] for p in t]).area for t in out)-foot.area)<.002
    return out

def shore_easing(rim,flat):
    """按每块岸坡的实际坡长分带。首尾 5.2% 在断面内以抛物线缓接，保留道路和低滩边界。"""
    span=.052
    # 分肩、脚各三段取样，减少驳岸高光在贴水处的折线感。
    uv=(0.,span/3,span*2/3,span,1-span,1-span*2/3,1-span/3,1.)
    def at(a,b,t):
        u=(t*t/(2*span) if t<span else 1-span-(1-t)**2/(2*span) if t>1-span else t-span/2)/(1-span)
        return [round(a[0]+(b[0]-a[0])*t,5), round(a[1]+(b[1]-a[1])*t,5),round(a[2]+(b[2]-a[2])*u,5)]
    for face in tri(rim,lambda x,y:BANK if Point(x,y).distance(flat)<.001 else 0.0):
        if len(set(p[2] for p in face))==1:
            yield face
            continue
        i=next(k for k in range(3) if face[k-2][2]==face[k-1][2])
        a,b,c=face[i],face[i-2],face[i-1]
        p=q=a
        for t in uv[1:]:
            u,v=at(a,b,t),at(a,c,t)
            yield [p,u,v]
            if p!=q:yield [p,v,q]
            p,q=u,v

# 过街中心、过街方向（0 沿 X，1 沿 Y）、车行道宽、标线带宽。与 streets 共用。
CROSSINGS=[
    ('纬七路西',-51.,-33.,1,18.,4.8),('纬七路东',51.,-33.,1,18.,4.8),
    ('东门南',241.,122.,0,20.,4.8),('东门北',241.,164.,0,20.,4.8),
    ('启明两院',-150.,28.,0,11.,4.2),('南苑西门',144.,80.3,0,10.5,4.2),
    ('东苑西门',44.81,268.,0,6.2,3.6),('培训楼南门',-106.,505.87,1,8.,4.2),
    ('北苑南门',-170.79,503.25,1,8.,4.2),
    ('排球场西口',47.,416.,0,5.4,3.6)]
EASE=2.85

def lowered(routes):
    """按实铺边界取交汇区。T 字路同时给对侧留过街口，桥堍同样归零。"""
    zones=[]
    for i,r in enumerate(routes):
        for other in routes[:i]:
            if r.intersects(other):
                zones.append(r.intersection(other).buffer(3.45,quad_segs=3))
    for _,w,line in ROADS:
        for p in (line[0],line[-1]):
            if any(p==q for _,_,_,path in BRIDGES for q in (path[0],path[-1])):continue
            zones.append(Point(p).buffer(min(13,w*.5+3.6),quad_segs=8))
    for _,w,_,path in BRIDGES:
        for p in (path[0],path[-1]):zones.append(Point(p).buffer(w*.5+3.65))
    for _,x,y,vertical,w,d in CROSSINGS:
        a,b=w*.5+2.55,d*.5+.58
        if vertical:a,b=b,a
        zones.append(box(x-a,y-b,x+a,y+b))
    # 门口与门坪按实际宽度分开收坡，给侧街保留原高的连续段。
    windows=[
        (-39,-1,39,8),(211,131,233,154),(-34,130,34,136),
        (-103.7,125,-88.6,133.2),(-17,145,17,150.1),
        (-47,144,-40,151),(40,144,47,151),(-80,171.5,-55,176.3),(-66,144,-60,150),
        (-94,142,-87,148),(-65,189,-51,203),(37,281,46,287),
        (-163,24,-137,32),(-157,13,-141,22),(131,14,155,21),
        (80.5,124,102,136),(80.5,146,107,158),(60,184,68,192),
        (118,171,128,193),(86,217,100,232),(73,226,84,232),
        (47,263,57,273),(46,290,56,297),(73,330,84,341),
        (97,227,120,232),(113,231,120,250),(109,254,118,273),
        (102,273,111,300),(113,269,126,278),(106,300,117,309),
        (127,208,140,217),(135,242,143,251),
        (120,333,127,347),(135,333,142,347),(133,469,141,478),
        (83,346,93,355),(48,410,59,422),(176,116,189,138),
        (148,65,158,96),(211,101,219,110),(-115,507,-97,519),
        (-78,536,-63,543),(-181,501,-165,516),(-243,307,-215,315),
        (-117,224,-112,233)]
    for x in (-238.76,-219.14,-200.27,-181.47,-160.6,-154.04):
        windows.extend([(x-1.9,215,x+1.9,225),(x-1.9,298,x+1.9,308)])
    for x in (-233,-181,-232):
        windows.extend([(x-3.6,543,x+3.6,556),(x-3.6,503,x+3.6,512)])
    return STRtree(zones+[box(*bounds) for bounds in windows])

def raised_walk(area,drops):
    """只细分过渡带。相邻侧石和人行道以相同端点、距离场和缓坡断面共边。"""
    @lru_cache(None)
    def distance(p):
        q=Point(p)
        return q.distance(drops.geometries[drops.nearest(q)])
    def edge(a,b,da,db,out):
        # 到降坡区的距离为 1-Lipschitz，远离坡口的长直段不必逐砖切分。
        length=dist(a,b)
        if length>.52 and da+db<length+2*EASE and (da+db>0 or length>2):
            c=((a[0]+b[0])*.5,(a[1]+b[1])*.5)
            dc=distance(c)
            edge(a,c,da,dc,out)
            edge(c,b,dc,db,out)
        else:out.append(a)
    def refine(loop):
        pts=list(loop.coords)
        d=[distance(p) for p in pts]
        out=[]
        for a,b,u,v in zip(pts,pts[1:],d,d[1:]):edge(a,b,u,v,out)
        return out
    def height(x,y):
        u=min(1.,distance((x,y))/EASE)
        return .004+(SHOULDER-.004)*u*u*(3.-2.*u)
    faces=[]
    for part in get_parts(set_precision(area,.0001)):
        if part.geom_type!='Polygon' or part.is_empty:continue
        ring=Polygon(refine(part.exterior),[refine(h) for h in part.interiors])
        for face in tri(set_precision(ring,.0001),height):
            a,b,c=face
            # 避免狭缝中数值共线的面在 float32 / 六道缩放后翻转。
            twice=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
            if twice>2.e-6:faces.append(face)
    return faces

def gate_shoulder():
    """南门整排石球下为同一水平带，端部向侧跨、背面向广场各自平顺归零。"""
    def smooth(t):
        return t*t*(3-2*t)
    # 17.60 以内留实心石座，4 m 侧坡接两处边门，北向 3 m 退坡止于题名石前。
    xs=[(17.6+i*.4,1-smooth(i/10)) for i in range(11)]
    xs=[(-x,h) for x,h in reversed(xs)]+xs
    ys=[(GATE_EDGE,1.),(GATE_EDGE+.27,1.)]+[(GATE_BACK-3+i*.3,1-smooth(i/10)) for i in range(11)]
    cap,walk=[],[]
    for (x,u),(X,U) in zip(xs,xs[1:]):
        for (y,v),(Y,V) in zip(ys,ys[1:]):
            def point(x,y,h):return [round(x,5),round(y,5),round(SHOULDER*h,5)]
            a,b=point(x,y,u*v),point(X,y,U*v)
            c,d=point(X,Y,U*V),point(x,Y,u*V)
            (cap if y==GATE_EDGE else walk).extend([[a,b,c],[a,c,d]])
    return cap,walk

def build_ground():
    land=Polygon(BOUNDARY)
    lake=Polygon(SHORE)
    routes=[ribbon(p,w) for n,w,p in ROADS]
    corridors=[]
    for n,w,h,p in BRIDGES:
        # 保留一个路面节段在两端引板下，斜接处没有三角缺口。
        def apron(a,b):
            return ribbon([(2*a[0]-b[0],2*a[1]-b[1]),b],w)
        aprons=[apron(p[0],p[1]),apron(p[-1],p[-2])]
        routes+=aprons
        corridors.append(Polygon(offset(p,w/2)+offset(p,-w/2)[::-1]))
    # 直接删支路会改变全校多边形的简化起点。沿用原网的外区轮廓，仅在南坪换入新路界。
    def outline(parts):
        return unary_union(parts).buffer(.85,quad_segs=3).buffer(-.85,quad_segs=3).simplify(.016)
    old=outline(routes+[ribbon([(51,224.8),(129,225)],6.4)])
    patch=box(47,219.47,125,235.15)
    roads=old.difference(patch).union(outline(routes).intersection(patch))
    assert roads.buffer(.001).covers(ribbon(GATE_LINK,GATE_WIDTH))
    assert not roads.intersects(box(136,177,213,186.9))
    # 东门和周转房界内含既有内部道路，其他楼地及球场包络禁止侵入。
    for name,lot in LOTS.items():
        if name not in ('东门','北侧周转房'):
            assert roads.intersection(box(*lot)).area<1.e-6,name
    assert roads.disjoint(Polygon(oval()))
    # 07 横街车道边实线随实际缘石向弯道折入，交叉口不画贯穿线。
    edge_line=roads.buffer(-.175,quad_segs=3).difference(roads.buffer(-.293,quad_segs=3))
    edge_line=edge_line.intersection(box(-111,129,207,151)).difference(box(-33,129,33,151))
    # 北支桥东堍和西侧校界的窄处先收浅滩，给护坡留足水平进深。
    flat=lake.buffer(3.8,quad_segs=3).difference(roads.buffer(4.83,quad_segs=5)).intersection(land.buffer(-4.5))
    assert flat.covers(lake)
    hill=lake.buffer(11.8,quad_segs=4).difference(roads.buffer(.15)).intersection(land)
    rim=hill.difference(flat)
    assert lake.is_valid and hill.covers(flat)
    x1,x2,y1,y2=GARAGE
    cut=box(x1,y1,x2,y2)
    base=land.difference(hill).difference(cut)
    primary=Polygon(PLAZA).intersection(base).difference(roads)
    court=Polygon(DONG_COURT).intersection(base).difference(roads)
    # 同一灰缝网跨过旧车道。先裁线再出面，避免弧边向车道漏出短线。
    joints=[]
    for i in range(42):
        x=47+i*1.89
        joints.append(box(x-.008,219.47,x+.008,304))
    for j in range(1,85):
        y=219.47+j
        joints.append(box(45,y-.008,127,y+.008))
    joints=tri(unary_union(joints).intersection(court))
    curb=roads.buffer(.29,quad_segs=3).difference(roads).intersection(base).difference(primary).difference(court)
    pavement=roads.buffer(1.92,quad_segs=4).intersection(base).difference(unary_union([roads,curb,primary,court]))
    turf=base.difference(unary_union([roads.buffer(1.92,quad_segs=4),primary,court]))
    shop=turf.intersection(Polygon(SHOP_COURT))
    turf=turf.difference(shop)
    # 台面和桥板均在水面之上。只切实体投影内的阻挡，湖的网格连续以保留倒影。
    decks=[Polygon(p) for p in (LOW_DOCK,ARC_DECK,WEST_DECK)]
    assert all(p.is_valid and p.intersects(lake) and not p.within(lake) for p in decks)
    assert turf.contains(Polygon(PARK_TOE))
    turf=turf.difference(Polygon(PARK_TOE))
    blocked=lake.difference(unary_union(corridors+decks))
    assert all(not g.interiors for g in get_parts(blocked))
    assert abs(sum(Polygon(p).area for p in loops(blocked))-blocked.area)<.0001
    drops=lowered(routes)
    threshold=box(-21.6,GATE_EDGE,21.6,GATE_BACK)
    assert primary.buffer(.001).covers(threshold)
    cap,gate=gate_shoulder()
    # 西渠与外边界相切处的共线点量化后可能重合。剔除高不足 0.02 mm 的零宽草面。
    grass=[]
    for a,b,c in tri(turf):
        cross=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if cross>.00002*max(dist(a,b),dist(b,c),dist(c,a)):grass.append([a,b,c])
    mesh={'dongCourt':tri(court,lambda x,y:.043),'park':hilltop(),'grass':grass,'asphalt':tri(roads.intersection(base)),'kerb':raised_walk(curb,drops)+cap,
          'walk':raised_walk(pavement,drops),'gate':gate,'shop':tri(shop,lambda x,y:SHOP_Z),
          'plaza':tri(primary.difference(threshold)),'lake':tri(lake),
          'low':tri(flat.difference(lake)),
          'slope':list(shore_easing(rim,flat))}
    assert abs(sum(sum(Polygon([p[:2] for p in face]).area for face in faces) for faces in mesh.values())-land.area+cut.area)<.1
    edges=LineString(FENCE).difference(lake.buffer(10.2)).difference(Polygon([(218,132),(230,132),(230,153),(218,153)]))
    print('Land m²',land.area,'Lake m²',lake.area,'walk barrier parts',len(loops(blocked)))
    print({key:len(faces) for key,faces in mesh.items()})
    return {'mesh':mesh,'dongJoints':joints,'edgeLine':tri(edge_line),'crossings':CROSSINGS,'shoulder':SHOULDER,'waterBlocks':loops(blocked),'bank':loops(flat)[0],
            'wall':[list(a.coords) for a in get_parts(edges)]}

def main():
    obj=build_ground()
    (root/'ground.json').write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')),'utf8')
if __name__=='__main__': main()
