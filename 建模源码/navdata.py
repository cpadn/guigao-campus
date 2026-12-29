"""由建模端同步写出三维表面和阻挡。外部全部按 Three.js Y-up。"""
from math import degrees, pi
import json
from plan import (S,LANES,STRAIGHT,INNER,RADIUS,LANE,TRACK,TRACK_ROT,STAIRS,
                  AZIMUTH,BOUNDARY,FENCE,LOTS,SHORE,WATER,ROADS,oval)
from kit import rect
def metric(v):return round(v*S,5)
def xz(p):return [metric(p[0]),metric(-p[1])]
def xyz(p):return [metric(p[0]),metric(p[2]),metric(-p[1])]
def path2(points):return [xz(p) for p in points]
def path3(points):return [xyz(p) for p in points]

# name 保留分区键供源模块引用，title 供导览直接显示。
TITLES={'教学西一':'启德楼','教学西二':'明德楼','教学东':'立德楼','弘德楼':'弘德楼报告厅',
    '东南球场':'南苑食堂南侧球场','看台体育馆':'体育馆','篮球场十片':'十片篮球场','露天球场':'露天篮球场',
    '北侧周转房':'教职工周转房','培训楼':'培训楼','北苑食堂':'北苑食堂','湖东北球场':'湖东北排球场',
    '食堂南':'南苑食堂','食堂北':'东苑食堂','宿舍组南':'尚德园','宿舍组中':'坤德园','宿舍组北':'厚德园与乾德园'}
info={
 'version':4, 'units':'m', 'up':'Y', 'fromBlender':'[x,z,-y]', 'origin':'南门中线',
 'calibration':{'lanes':LANES,'scale':S,'axisClockwiseDeg':degrees(AZIMUTH),
                'gate':[0,0,0],'firstRiser':xyz((0,STAIRS,0))},
 'ground':{'boundary':path2(BOUNDARY),'height':0,'fence':path2(FENCE)},
 'track':{'center':xyz((*TRACK,0)),'rotationY':TRACK_ROT,'straight':STRAIGHT,'innerRadius':INNER,
          'laneWidth':LANE,'lanes':LANES,'outerLength':round(STRAIGHT+2*RADIUS,2),
          'outerWidth':round(2*RADIUS,2),'outline':path2(oval())},
 'zones':[{'name':n,'title':TITLES.get(n,n),'polygon':path2([(x,y),(u,y),(u,v),(x,v)])} for n,(x,y,u,v) in LOTS.items()],
 'water':{'name':'龙湖','height':metric(WATER),'polygon':path2(SHORE)},
 'roads':[{'name':name,'width':metric(w),'centerline':path2(line)} for name,w,line in ROADS],
 'materials':{'windows':['Glass.Window','Glass.Sky','Glass.Curtain','Glass.Recess','Glass.Span','Glass.Study','Glass.Shade','Glass.Hall'],
              'street':['Light.Street','Light.Pole'],'cornice':['Light.Cornice'],
              'lakeArc':['Light.LakeArc'],'interior':['Light.Hall','Light.Athletics','Light.Room','Light.School'],'wash':['Light.Wash'],'water':['Lake.Jade']},
 'surfaces':[], 'upperSurfaces':[], 'blockers':[], 'openings':[], 'teleports':[], 'bridges':[]
}
def _surface(name,kind,faces):
    """每面 3 点或 4 点。四边形按 0-2 对角线拆三角，网页按三角形重心插值。"""
    triangles=[]
    for p in faces:
        v=path3(p)
        for i in range(1,len(v)-1):triangles.append([v[0],v[i],v[i+1]])
    return dict(name=name,kind=kind,triangles=triangles)
def surface(name,kind,faces):
    info['surfaces'].append(_surface(name,kind,faces))
def upper_surface(name,kind,faces):
    # 上下层投影可重叠，保留每个梯级的三角面与原始高度。
    info['upperSurfaces'].append(_surface(name,kind,faces))
def deck(name,kind,poly,height):
    surface(name,kind,[[(x,y,height) for x,y in poly]])
def upper_deck(name,kind,poly,height):
    upper_surface(name,kind,[[(x,y,height) for x,y in poly]])
def poly(name,points,low=-4,high=3):
    info['blockers'].append(dict(name=name,kind='polygon',polygon=path2(points),minY=metric(low),maxY=metric(high)))
def block(name,x,y,w,d,low=-.5,high=3,a=0):
    poly(name,rect(x,y,w,d,a),low,high)
def disk(name,x,y,r,low=-.5,high=3):
    info['blockers'].append(dict(name=name,kind='circle',center=xz((x,y)),radius=metric(r),minY=metric(low),maxY=metric(high)))
def barrier(name,points,r=.08,low=-4,high=5):
    info['blockers'].append(dict(name=name,kind='polyline',line=path2(points),radius=metric(r),minY=metric(low),maxY=metric(high)))
def opening(name,a,b,z,clear):
    info['openings'].append(dict(name=name,left=xyz((*a,z)),right=xyz((*b,z)),clearHeight=metric(clear)))
def teleport(name,feet,look):
    info['teleports'].append(dict(name=name,position=xyz(feet),target=xyz(look)))
def routes(lines):
    info.setdefault('routes',[]).extend(dict(name=name,centerline=path2(line)) for name,line in lines.items())

def upper_routes(lines,z):
    info.setdefault('routes',[]).extend(dict(name=name,centerline=path2(line),startY=metric(z))
        for name,line in lines.items())

def interiors():
    from kit import scene,room_emitters
    from mathutils import Vector
    # 同一次建模中的实际灯管中心，按共享网格加对象变换导出，不能把层高再乘一次。
    room_lights={}
    for obj in scene.objects:
        if obj.type!='MESH' or obj.data.name not in room_emitters:continue
        for mat,x,y,z in room_emitters[obj.data.name]:
            a,b,h=obj.location+obj.rotation_euler.to_matrix()@Vector((x*obj.scale.x,y*obj.scale.y,z*obj.scale.z))
            room_lights.setdefault(mat,[]).append([round(a,5),round(h,5),round(-b,5)])
    info['roomLights']=room_lights
    from athletics import xy,GALLERY,HALL_LIGHTS
    info['athleticsLights']=path3(HALL_LIGHTS)
    teleport('木地板综合球馆',(*xy(-62.6,-52),GALLERY),(*xy(-83,-43),5.25))
    teleport('蓝砖游泳馆',(*xy(-62.4,31.84),GALLERY),(*xy(-79.35,54.13),4.76))

def indoor_routes():
    # 直接串接模块给出的梯段、外廊和房内折点，在同一条路径内跨层和进出门。
    from teaching import SITES
    paths={r['name']:r['centerline'] for r in info['routes']}
    for _,school,*_ in SITES:
        for wing in '南中北':
            title=school+' · '+wing+'翼'
            for f in range(2,6):
                stairs=paths[title+str(f)+'层北门上外廊']
                room=paths[title+str(f)+'01教室前门经中过道出后门']
                info['routes'].append(dict(name=title+str(f)+'层从庭院上楼穿过教室',centerline=stairs+room))

def save(dst):
    from compositions import shots,PAIRS,CHECKPOINT,NANYUAN
    info['views']={}
    for key,(eye,aim,focal,light,ev,*scale) in shots.items():
        projection='ORTHO' if light=='plan' else 'PERSP'
        info['views'][key]=dict(eye=xyz(eye),target=xyz(aim),focalMM=focal,sensorWidth=36,projection=projection,
            aspect=1 if projection=='ORTHO' else 16/9,light=light,exposure=ev)
        if projection=='ORTHO':info['views'][key]['width']=metric(697)
    info['checkpoint']=list(CHECKPOINT)+list(NANYUAN)
    info['pairs']=PAIRS
    info['walk']={'radius':.34,'bodyHeight':1.70,'upStep':.205,'maxSampleStep':.193,'spawnHeight':'startY','eyeHeight':1.56,'verticalFov':50}
    for key,title in [('lakeArc','汇德楼北观景廊'),('westDeck','西岸孤树挑台')]:
        info['zones'].append(dict(name=title,title=title,kind='pier',polygon=info[key]['outline']))
    info['zones'].append(dict(name='荷花亭高台',title='荷花亭与荷花坪',polygon=info['lotus']['plateau']))
    (dst/'campus.json').write_text(json.dumps(info,ensure_ascii=False,separators=(',',':')),'utf8')
