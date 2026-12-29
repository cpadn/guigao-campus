"""同一模型的晴日与暮色。天空和远景仅为 Cycles 环境着色，不作为校外实测地物。
BLEND 存两个世界及整组灯位。glTF 中采用独立发光档，JSON 记录漫游可用的色温分组和实际灯位。
"""
from math import radians,pi,cos,sin
import bpy
from mathutils import Vector
from plan import S
from kit import rgb

EVENING='紫霞 · U07'
DAY='晴日 · 龙湖'
BOARD='总平 · 蓝灰底'
LAMPS='22 暮色 · 灯光'
# 夜间使用的线性强度和 sRGB 基色。采样时按开间实例作有限亮度变化。
SUN={
    'east':((-.794,.965,-.918),4.04,(1.,.905,.807),1.92),
    'west':((1.016,.621,-.761),4.11,(1.,.858,.713),1.87),
    'dusk':((1,.29,-.146),.395,(1.,.414,.144),5.45)
}
SKY_DAY=((0,(.782,.917,1.067)),(.30,(.269,.526,1.046)),(.74,(.123,.346,.786)),(1,(.065,.256,.598)))
SKY_DUSK=((0,(.815,.386,.253)),(.19,(.493,.211,.333)),(.55,(.159,.111,.287)),(1,(.055,.051,.213)))
CYCLES_DUSK={'Light.Room':('ffda96',16.),'Light.Hall':('ffdfae',23.2),'Light.Athletics':('ffedcf',35.),'Light.School':('ffedce',13.42)}
DUSK={
    'Glass.Window':('ffd08f',.802),'Glass.Study':('ffce8b',.936),
    'Glass.Shade':('ffe7be',.021),'Glass.Recess':('ffbc60',.033),
    'Glass.Curtain':('ffbe68',.277),'Glass.Span':('ffc071',.079),
    'Glass.Sky':('ffd680',.335),'Glass.Hall':('ffdb9b',.303),
    'Light.Cornice':('ffd078',3.219),'Light.Street':('fff4dc',8.551),
    'Light.Pole':('e3edff',4.17),'Light.Wash':('ffb53b',4.48),'Light.Hall':('fff0c8',2.13),
    'Light.Room':('ffda96',3.9),'Light.School':('ffedce',4.65),'Light.Athletics':('ffecd0',3.81),
    'Light.LakeArc':('ffca60',22.7),'Gold.Letters':('ffb950',.183)
}

def sky(dusk=False):
    """用同一出射方向生成天光、卷云、低空积云和远山。相机朝下时仅输出远山色。"""
    world=bpy.data.worlds.new(EVENING if dusk else DAY)
    world.use_nodes=True
    world.use_fake_user=True
    graph=world.node_tree
    nodes=graph.nodes
    link=graph.links.new
    def node(kind,x,y):
        a=nodes.new('ShaderNode'+kind);a.location=(x,y)
        return a
    def feed(sock,v):
        if isinstance(v,bpy.types.NodeSocket):link(v,sock)
        elif isinstance(v,tuple) and len(v)==3:sock.default_value=(*v,1)
        else:sock.default_value=v
    def calc(op,a,b,c=0,x=-600,y=0):
        q=node('Math',x,y)
        q.operation=op
        for i,v in enumerate((a,b,c)):feed(q.inputs[i],v)
        return q.outputs[0]
    def math3(a,b,c,x,y):return calc('MULTIPLY_ADD',a,b,c,x,y)
    def noise(src,freq,det,rough,x,y):
        n=node('TexNoise',x,y)
        n.inputs['Scale'].default_value=freq
        n.inputs['Detail'].default_value=det
        n.inputs['Roughness'].default_value=rough
        link(src,n.inputs['Vector'])
        return n.outputs[0]
    def mix(fac,a,b,x,y):
        blend=node('MixRGB',x,y)
        for i,v in enumerate((fac,a,b)):feed(blend.inputs[i],v)
        return blend.outputs[0]
    def fade(fac,mn,mx,x,y):
        m=node('MapRange',x,y)
        m.interpolation_type='SMOOTHERSTEP'
        link(fac,m.inputs[0])
        m.inputs[1].default_value=mn
        m.inputs[2].default_value=mx
        return m.outputs[0]
    def ramp(fac,stops,x,y):
        r=node('ValToRGB',x,y)
        c=r.color_ramp
        c.interpolation='EASE'
        c.elements.remove(c.elements[1])
        for i,(p,col) in enumerate(stops):
            it=c.elements.new(p) if i else c.elements[0]
            it.position=p
            it.color=(*col,1.)
        link(fac,r.inputs[0])
        return r.outputs[0]
    vec=node('TexCoord',-2860,0).outputs['Generated']
    sep=node('SeparateXYZ',-2610,220)
    link(vec,sep.inputs[0])
    z=sep.outputs['Z']
    # 近地平线薄雾，低空更暖，向天顶过渡到清冷的蓝紫色。
    height=math3(z,2.166,.014,-2380,190)
    base=ramp(height,SKY_DUSK if dusk else SKY_DAY,-2010,210)
    p=node('VectorMath',-2570,747);p.operation='MULTIPLY'
    link(vec,p.inputs[0])
    p.inputs[1].default_value=(1,1,1.74 if dusk else 1.18)
    v=node('VectorMath',-2320,756);v.operation='ADD'
    link(p.outputs[0],v.inputs[0])
    v.inputs[1].default_value=(.97,.272,.12) if dusk else (.51,1.741,.01)
    c=noise(v.outputs[0],5.21 if dusk else 4.91,6.7,.588,-2130,843)
    wisps=noise(v.outputs[0],13.49,4.73,.545,-2150,481)
    low=fade(z,.014,.128,-2010,-41)
    f=calc('MULTIPLY',fade(c,.553 if dusk else .539,.661,-1830,657),low,0,-1588,697)
    cloudTint=ramp(c,((.428,(.361,.15,.224)),(.561,(.784,.33,.416)),(.69,(1.451,.715,.574))) if dusk else
                        ((.459,(.647,.789,1.06)),(.573,(1.128,1.317,1.667)),(.704,(2.405,2.56,2.813))),-1664,1048)
    sky1=mix(f,base,cloudTint,-1320,622)
    thin=calc('MULTIPLY',fade(wisps,.521,.677,-1660,324),.169,0,-1384,331)
    ray=mix(thin,sky1,(.967,.507,.606) if dusk else (1.481,1.75,2.156),-1112,519)
    if dusk:
        # U07 门塔上方的积云轮廓。视向 X 近水平，中心在东南偏东。
        shifted=node('VectorMath',-2317,1578);shifted.operation='MULTIPLY'
        link(vec,shifted.inputs[0]);shifted.inputs[1].default_value=(.41,1,1.27)
        m=shifted.outputs[0]
        cloud=noise(m,8.901,6.81,.633,-1840,1393)
        interval=calc('SUBTRACT',z,.095,0,-1714,1712)
        roll=calc('ABSOLUTE',interval,0,0,-1453,1714)
        density=math3(roll,-2.946,cloud,-1153,1624)
        c1=fade(density,.38,.514,-882,1512)
        c2=fade(z,.039,.09,-900,1244)
        cap=calc('MULTIPLY',c1,c2,0,-567,1354)
        tone=calc('ADD',cloud,math3(z,1.61,-.253,-884,995),0,-544,1037)
        puffs=ramp(tone,((.139,(.342,.149,.219)),(.447,(.818,.307,.38)),(.624,(1.251,.527,.448)),(.843,(1.743,.878,.572))),-278,1238)
        ray=mix(cap,ray,puffs,61,858)
    if dusk:
        # 西南余晖同时进入高光射线，湖面和玻璃随视角反射天空。
        facing=node('VectorMath',192,1731)
        facing.operation='DOT_PRODUCT'
        link(vec,facing.inputs[0])
        facing.inputs[1].default_value=-Vector(SUN['dusk'][0]).normalized()
        glow=fade(facing.outputs['Value'],.81,1.,424,1652)
        ray=mix(calc('MULTIPLY',glow,.54,0,618,1480),ray,(2.34,.922,.274),822,1344)
    horizon=ray
    # 低角度几层独立山影。仅用于校界外背景，日间由浅蓝灰收至林地绿色。
    for j,(freq,amp,edge) in enumerate(((3.398,.038,.011),(8.54,.019,.004),(34.1,.014,-.002),(117.33,.012,-.009))):
        y=-488-j*352
        n=noise(vec,freq,5.408,.693,-2126,y)
        h=math3(n,amp,edge-.5*amp,-1822,y)
        rel=calc('SUBTRACT',h,z,0,-1581,y)
        mask=fade(rel,-.0011,.0018,-1370,y)
        land=ramp(n,((.259,((.059,.048,.086),(.042,.031,.063),(.022,.021,.049),(.012,.013,.021))[j]),
                     (.697,((.129,.087,.139),(.088,.054,.093),(.065,.049,.072),(.043,.028,.047))[j])) if dusk else
                    ((.227,((.262,.392,.512),(.17,.287,.335),(.172,.247,.195),(.152,.217,.163))[j]),
                     (.713,((.587,.687,.82),(.307,.47,.533),(.238,.321,.27),(.231,.289,.211))[j])),-1109,y)
        horizon=mix(mask,horizon,land,-691+j*282,y)
    # 冠层下的纹理和雾化只落在场地边界以外。
    under=math3(z,-1.,0,-2480,-2216)
    up=calc('MAXIMUM',under,.009,0,-2178,-2216)
    projection=node('VectorMath',-1930,-2200)
    projection.operation='SCALE'
    link(vec,projection.inputs[0])
    link(calc('DIVIDE',1.,up,0,-1990,-2542),projection.inputs['Scale'])
    floor=noise(projection.outputs[0],2.34,6.14,.612,-1622,-2153)
    fog=ramp(floor,((.207,(.029,.023,.041)),(.672,(.068,.052,.083))) if dusk else
                   ((.241,(.114,.179,.109)),(.703,(.235,.29,.179))),-1204,-2178)
    mist=mix(fade(under,.027,.291,-969,-2376),(.067,.053,.082) if dusk else
             (.241,.322,.246),fog,-541,-2147)
    horizon=mix(fade(under,.004,.059,32,-2216),horizon,mist,512,-1592)
    camera=node('LightPath',813,399)
    ambient=(.342,.235,.326) if dusk else (.806,.893,1.023)
    diffuse=mix(camera.outputs['Is Diffuse Ray'],ray,ambient,1010,878)
    out=mix(camera.outputs['Is Camera Ray'],diffuse,horizon,1317,31)
    bg=nodes.get('Background');bg.location=(1586,31)
    link(out,bg.inputs[0]);bg.inputs[1].default_value=.731 if dusk else .964
    nodes.get('World Output').location=(1819,31)
    return world


def plinth(clear):
    """总平和鸟瞰只给出模型范围。底色仅对主相机可见，光照和玻璃反射仍取晴日世界。"""
    world=clear.copy()
    world.name=BOARD
    world.use_fake_user=True
    graph=world.node_tree
    add=graph.nodes.new
    link=graph.links.new
    bg=graph.nodes.get('Background')
    old=bg.inputs[0].links[0].from_socket
    cam=add('ShaderNodeLightPath')
    coord=add('ShaderNodeTexCoord')
    dist=add('ShaderNodeVectorMath')
    dist.operation='DISTANCE'
    dist.inputs[1].default_value=(.504,.565,0)
    link(coord.outputs['Window'],dist.inputs[0])
    fade=add('ShaderNodeValToRGB')
    for stop,p,c in zip(fade.color_ramp.elements,(.205,.762),((.277,.343,.37,1),(.031,.059,.082,1))):
        stop.position=p
        stop.color=c
    link(dist.outputs['Value'],fade.inputs[0])
    mix=add('ShaderNodeMixRGB')
    link(cam.outputs['Is Camera Ray'],mix.inputs[0])
    link(old,mix.inputs[1])
    link(fade.outputs[0],mix.inputs[2])
    link(mix.outputs[0],bg.inputs[0])
    for n,x,y in ((cam,1390,-365),(coord,823,-860),(dist,1082,-824),
                  (fade,1334,-859),(mix,1695,-220),(bg,1958,51),(graph.nodes.get('World Output'),2246,51)):
        n.location=x,y
    return world

def rigs(s,street):
    """和镜头无关的实灯，坐标为八道底图米。灯具阵列存入 BLEND 和 JSON。"""
    from gate import INNER_X,OUTER_X,STONE_LIGHTS
    from plaza import PLAZA_LIGHTS
    from hongde import WASH,SIGN_LIGHTS
    from teaching import SITES,BASE,SPACE,START,PITCH,ROOF
    scale=s.get('campusScale',S)
    coll=bpy.data.collections.new(LAMPS)
    s.collection.children.link(coll)
    coll.hide_render=True
    coll.hide_viewport=True
    fixtures={}
    emitters=[]
    washes=[]
    eaves=[]
    def source(tag,t,p,power,c,soft,to=None,spread=65):
        spec=(tag,t,power,c,soft,spread)
        if spec not in fixtures:
            lamp=bpy.data.lights.new(tag,t)
            lamp.color=c
            lamp.energy=power*scale**2
            lamp.shadow_soft_size=soft*scale
            if t=='SPOT':
                lamp.spot_size=radians(spread)
                lamp.spot_blend=.803
            fixtures[spec]=lamp
        obj=bpy.data.objects.new(tag,fixtures[spec])
        coll.objects.link(obj)
        obj.location=Vector(p)*scale
        if to:obj.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler()
        entry=dict(name=tag,type=t,position=loc(p),color=c,watts=round(power*scale**2,4),radius=round(soft*scale,5))
        if to:entry.update(target=loc(to),angle=spread,blend=.803)
        emitters.append(entry)
        return obj
    def loc(p):return [round(p[0]*scale,5),round(p[2]*scale,5),round(-p[1]*scale,5)]
    def beam(x,y,z,nx,ny,inner):
        p=(x,y,z)
        t=(x-.82*nx,y-.82*ny,z+2.13)
        power=345 if inner else 73
        source('四塔洗墙' if inner else '教学楼洗墙','SPOT',p,power,(1,.499,.093),.133,t,69 if inner else 62)
        washes.append({'position':loc(p),'target':loc(t),'zone':'gate' if inner else 'school'})
    def glow(x,y,z,power):
        source('角楼檐下','POINT',(x,y,z),power,(1,.568,.193),.368)
        eaves.append(loc((x,y,z)))
    for sign in (-1,1):
        for px,w,d,base,h in [(INNER_X,9.48,10.10,4.58,15.86),(OUTER_X,7.58,8.25,4.02,11.14)]:
            for a in (0,pi/2,pi,3*pi/2):
                depth=(d if a in (0,pi) else w)*.5+.481
                for off in (-.327*w,0,.327*w):
                    x=px*sign+off*cos(a)+depth*sin(a)
                    y=off*sin(a)-depth*cos(a)
                    beam(x,y,base+.181,sin(a),-cos(a),True)
                glow(px*sign+sin(a)*(depth-1.653),-cos(a)*(depth-1.653),h+2.51,145)
        for x in (sign*3.93,sign*8.362):
            p=x,-.71,11.283
            source('南门梁底筒灯','SPOT',p,760,(1,.681,.327),.23,(x,-3.861,0),78)
            eaves.append(loc(p))
        p=16.48*sign,-5.911,3.56
        source('值守灯','SPOT',p,95,(1,.805,.523),.18,(16.48*sign,-6.914,.612),89)
        eaves.append(loc(p))
    for site,name,edge,side,first in SITES:
        for j in range(3):
            for u in ([4.4] if j==0 else [4.4,START+6*PITCH+4.4]):
                x=edge+side*u;y=first+j*SPACE-.546
                for d in (-1,1):
                    for k in (-1,1):
                        beam(x+k*2.635,y+d*5.392,BASE+.169,0,d,False)
                        beam(x+k*4.734,y+d*3.118,BASE+.169,k,0,False)
                    glow(x+d*2.911,y,ROOF+2.216,66)
    for x,h,z in street:
        p=x/scale,-z/scale,h/scale-.31
        source('分叉路灯','SPOT',p,279.,(1.,.877,.688),.362,(p[0],p[1],p[2]-4),127)
    from plan import ARC_R,ARC_A,ARCADE,ARC_Z,polar
    arc=[]
    for i in range(10):
        p=(*polar(ARCADE,ARC_R-1.17,ARC_A+(i+.5)*pi/10),ARC_Z+3.375)
        source('临湖廊架下照','POINT',p,87,(1,.46,.094),.41)
        arc.append(loc(p))
    def accent(zone,title,lights,power,spread):
        for p,t in lights:
            source(title,'SPOT',p,power,(1,.767,.498),.084,t,spread)
            washes.append({'position':loc(p),'target':loc(t),'zone':zone})
    accent('stone','校名石脚灯',STONE_LIGHTS,19,102)
    accent('sculpture','双环投光',PLAZA_LIGHTS,97,86)
    accent('hongde','报告厅廊柱', [((x,y-.16,h+.135),(x,y+.18,5.65)) for x,y,h in WASH],69,67)
    accent('hongde','弘德楼横匾',SIGN_LIGHTS,64,74)
    # 灯位抬到玻璃雨棚上方。沿招牌左右各一盏，避免雨棚挡住笔画。
    for pos,aim in [((162.57,80.3,4.187),(163.642,80.3,4.644)),
                    ((99.61,285,4.187),(98.458,285,4.644)),
                    ((-170.79,515.91,4.187),(-170.79,517.142,4.644)),
                    ((-106,516.32,3.202),(-106,517.683,3.842))]:
        dx,dy=(0,1.) if pos[0]>0 else (1.,0)
        accent('training' if pos[0]==-106 else 'refectory','培训楼门楣' if pos[0]==-106 else '三苑门楣',[
            ((pos[0]+dx*t,pos[1]+dy*t,pos[2]),(aim[0]+dx*t,aim[1]+dy*t,aim[2]))
            for t in (-3,-1,1,3)],18,117)
    from plan import PAVILION,PARK_Z
    x,y=PAVILION
    source('荷花亭宫灯','POINT',(x,y,PARK_Z+3.907),175,(1,.622,.254),.407)
    # 真实的灯管和天窗仍是面光源。球馆和报告厅在大顶下以少量宽角下照补足场地。
    from athletics import xy,HALL_X,HALL_Y
    for sgn in (-1,1):
        for dy in (-20,0,20):
            for dx in (-7,7):
                p=xy(HALL_X+dx,sgn*HALL_Y+dy)
                source('球馆场地灯' if sgn<0 else '泳馆场地灯','SPOT',(*p,11.63),422,(1,.895,.731),.721,(*p,2.14),119)
    for y in (-12.,-5.,2.,9.,15.):
        source('主席台檐下','SPOT',(*xy(-49.18,y),10.64),605,(1,.794,.539),.39,(*xy(-57.1,y),2.18),101)
    # 图 09：前桁架向两翼投光，保留中央大屏上方栏杆剪影。
    for sign in (-1,1):
        source('舞台梯口侧光','SPOT',(*xy(-58.13,sign*9),9.53),795,
               (1,.63,.276),.26,(*xy(-56.7,sign*11.6),2.16),67)
        source('舞台银架面光','SPOT',(*xy(-51.,sign*5.8),9.6),537,
               (1,.83,.68),.34,(*xy(-59.,sign*6.3),6.5),76)
    for x in (84.62,93,101.38):
        source('报告厅舞台灯','SPOT',(x,204.6,8.18),172,(1,.786,.519),.34,(x,208.34,2.45),84)
    for x in (87.27,98.73):
        source('报告厅中庭','SPOT',(x,192.61,5.75),147,(1,.798,.485),.293,(x,188.17,1.807),101)
    return {'wash':washes,'lakeArc':arc,'pavilion':eaves,'emitters':emitters,
            'evening':{k:{'hex':v[0],'strength':v[1]} for k,v in DUSK.items()}}

def hue(c):
    return ''.join(f'{round(255*(12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055)):02x}' for x in c[:3])

def parameters(lighting):
    # 直接读取打包的 PBR、双输出节点和实际灯位，避免 GLB 与 Cycles 的日间参数漂移。
    day={}
    for name in DUSK:
        nt=bpy.data.materials[name].node_tree
        sh=nt.nodes['Principled BSDF'].inputs
        day[name]={'hex':hue(sh['Emission Color'].default_value),'strength':round(sh['Emission Strength'].default_value,6)}
        if name in CYCLES_DUSK:
            light=next(n for n in nt.nodes if n.type=='EMISSION')
            day[name]['cycles']={'hex':hue(light.inputs[0].default_value),'strength':light.inputs[1].default_value}
            c,p=CYCLES_DUSK[name]
            lighting['evening'][name]['cycles']={'hex':c,'strength':p}
    lighting['day']=day
    lighting['sun']={key:{'direction':[d[0],d[2],-d[1]],'energy':e,'linearRGB':c,'angleDeg':angle}
                     for key,(d,e,c,angle) in SUN.items()}
    lighting['sky']={'day':SKY_DAY,'dusk':SKY_DUSK,'domain':'2.166*viewY+0.014','space':'linear RGB',
                     'strength':[.964,.731],'ambient':[(.806,.893,1.023),(.342,.235,.326)]}
    lighting['roomVariation']={'random':[.18,.68],'gain':[.17,1.12]}
    lighting['windowVariation']={'instance':[.311,.593,.051,1.12],'noiseRange':[.288,.656],'exclude':['Glass.Hall','Glass.Athletics']}
    nt=bpy.data.materials['Lake.Jade'].node_tree
    nodes=nt.nodes
    sh=nodes['Principled BSDF'].inputs
    lighting['water']=dict(base=hue(sh['Base Color'].default_value),roughness=round(sh['Roughness'].default_value,4),
        metalness=round(sh['Metallic'].default_value,4),noiseScale=round(nodes['Noise Texture'].inputs['Scale'].default_value,4),
        waveAxis=list(nodes['Vector Math'].inputs[1].default_value)[:2],bumpStrength=round(nodes['Bump'].inputs['Strength'].default_value,5),
        bumpDistance=round(nodes['Bump'].inputs['Distance'].default_value,5))

def set_sun(s,key):
    d,e,c,angle=SUN[key]
    sun=next(o for o in s.objects if o.type=='LIGHT' and o.data.type=='SUN')
    sun.data.energy=e
    sun.data.color=c
    sun.data.angle=radians(angle)
    sun.rotation_euler=Vector(d).to_track_quat('-Z','Y').to_euler()

def install(s,nav):
    s.world=sky()
    plinth(s.world)
    sky(True)
    nav['lighting']=rigs(s,nav['streetLights'])
    parameters(nav['lighting'])
    s['dayWorld']=DAY
    s['eveningWorld']=EVENING

def sunshine(s,west=False,exposure=.124):
    s.world=bpy.data.worlds[DAY]
    s.view_settings.exposure=exposure
    set_sun(s,'west' if west else 'east')

def twilight(s):
    # 仅切换当前复开的内存场景，不回写原始 BLEND。
    s.world=bpy.data.worlds[EVENING]
    coll=bpy.data.collections[LAMPS]
    coll.hide_render=False
    coll.hide_viewport=False
    set_sun(s,'dusk')
    s.view_settings.exposure=.287
    for key,(tint,power) in DUSK.items():
        m=bpy.data.materials.get(key)
        if not m:continue
        graph=m.node_tree
        sh=graph.nodes.get('Principled BSDF')
        sh.inputs['Emission Color'].default_value=rgb(tint)
        fac=sh.inputs['Emission Strength']
        fac.default_value=power
        if key in CYCLES_DUSK:
            for n in graph.nodes:
                if n.type=='EMISSION':
                    c,watts=CYCLES_DUSK[key]
                    n.inputs[0].default_value=rgb(c)
                    n.inputs[1].default_value=watts
                    if key=='Light.Room':
                        # 同一房间使用同一模板对象，按房间错开夜间亮度。
                        ran=graph.nodes.new('ShaderNodeObjectInfo')
                        gain=graph.nodes.new('ShaderNodeMapRange')
                        gain.interpolation_type='SMOOTHERSTEP'
                        for i,v in enumerate((.18,.68,.17*watts,1.12*watts),1):
                            gain.inputs[i].default_value=v
                        graph.links.new(ran.outputs['Random'],gain.inputs[0])
                        graph.links.new(gain.outputs[0],n.inputs[1])
        elif key.startswith('Glass.') and key!='Glass.Hall':
            ran=graph.nodes.new('ShaderNodeObjectInfo')
            ran.location=(-686,-401)
            band=graph.nodes.new('ShaderNodeMapRange')
            band.location=(-451,-343)
            for i,v in enumerate((.311,.593,power*.051,power*1.12),1):
                band.inputs[i].default_value=v
            graph.links.new(ran.outputs['Random'],band.inputs[0])
            # 柔化整片均匀的发光，幕墙用较疏的楼层变化，低强度暗窗保留玻璃反射。
            geo=graph.nodes.new('ShaderNodeNewGeometry')
            geo.location=(-1410,-737)
            vec=graph.nodes.new('ShaderNodeVectorMath')
            vec.operation='MULTIPLY'
            vec.inputs[1].default_value=(.57,.57,.872) if key=='Glass.Curtain' else (2.051,2.051,.381)
            vec.location=(-1184,-749)
            graph.links.new(geo.outputs['Position'],vec.inputs[0])
            noise=graph.nodes.new('ShaderNodeTexNoise')
            noise.inputs['Scale'].default_value=1.1
            noise.inputs['Detail'].default_value=2.47
            noise.location=(-936,-749)
            graph.links.new(vec.outputs[0],noise.inputs[0])
            roll=graph.nodes.new('ShaderNodeMapRange')
            roll.location=(-612,-821)
            for i,v in enumerate((.288,.656,.079 if key=='Glass.Curtain' else .331,1.24),1):
                roll.inputs[i].default_value=v
            graph.links.new(noise.outputs[0],roll.inputs[0])
            lum=graph.nodes.new('ShaderNodeMath')
            lum.operation='MULTIPLY'
            lum.location=(-210,-315)
            graph.links.new(band.outputs[0],lum.inputs[0])
            graph.links.new(roll.outputs[0],lum.inputs[1])
            graph.links.new(lum.outputs[0],fac)
        elif key=='Light.Cornice':
            fac.default_value=power
    s['duskActive']=True

