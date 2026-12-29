"""共用网格。模板在局部米制空间构造一次，place 重用 Mesh。实体及碰撞统一乘 plan.S。"""
import bpy
from math import sin, cos, pi, atan2, hypot, dist, radians
from mathutils import Vector
from pathlib import Path
from plan import S

scene=bpy.context.scene
M={}
coll=None
fonts={}
inscriptions={}
room_emitters={}

def group(name):
    global coll
    coll=bpy.data.collections.new(name)
    scene.collection.children.link(coll)
    return coll

def rgb(code):
    v=[int(code[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4 for x in v)+(1.,)

def material(key,code,rough=.68,metal=0.,grain=0.,emit=None):
    # 保留每个模板一个材质槽。实时端读基本 PBR，精细凹凸只进入 Cycles。
    if key=='Ref.Brick': code='b87957'
    if key=='Paving.Rose':code='ad6b5b'
    if key=='Ref.Porcelain': code,rough='dfddd5',.31
    if key=='Residence.Orange': code='b65c3f'
    if key=='Residence.Column': code='d3ac8d'
    if key.startswith('Glass.'): metal=min(.26,metal)
    m=bpy.data.materials.new(key)
    M[key]=m
    m.diffuse_color=rgb(code)
    m.use_nodes=True
    links=m.node_tree.links
    nodes=m.node_tree.nodes
    sh=nodes.get('Principled BSDF')
    sh.inputs['Base Color'].default_value=rgb(code)
    sh.inputs['Roughness'].default_value=rough
    sh.inputs['Metallic'].default_value=metal
    if emit:
        sh.inputs['Emission Color'].default_value=rgb(emit[0])
        sh.inputs['Emission Strength'].default_value=emit[1]
    # 颜色、金属度、粗糙度、微弱自发光直接导出到 glTF。细颗粒法线为 Cycles 细节。
    if key=='Light.Room':
        out=nodes.new('ShaderNodeOutputMaterial')
        out.target='CYCLES'
        light=nodes.new('ShaderNodeEmission')
        light.inputs[0].default_value=rgb('fff5e3')
        light.inputs[1].default_value=24.
        links.new(light.outputs[0],out.inputs[0])
    if grain:
        geo=nodes.new('ShaderNodeNewGeometry')
        geo.location=(-1010,-150)
        noise=nodes.new('ShaderNodeTexNoise')
        noise.location=(-708,-176)
        noise.inputs['Scale'].default_value=grain
        noise.inputs['Detail'].default_value=3.
        noise.inputs['Roughness'].default_value=.67
        bump=nodes.new('ShaderNodeBump')
        bump.location=(-380,-230)
        bump.inputs['Strength'].default_value=.42
        bump.inputs['Distance'].default_value=.011 if grain>=20 else .032
        pos=geo.outputs['Position']
        if key in ('Lake.Jade','Grass.Lawn','Grass.Sun','Grass.Hill','Grass.Shade'):
            if key=='Lake.Jade':
                node=nodes.new('ShaderNodeVectorMath')
                node.operation='MULTIPLY'
                node.inputs[1].default_value=(.86,4.65,1.)
                node.location=(-875,-134)
                links.new(pos,node.inputs[0])
                pos=node.outputs[0]
                bump.inputs['Strength'].default_value=.35
                bump.inputs['Distance'].default_value=.013
            else:
                bump.inputs['Strength'].default_value=.66
                bump.inputs['Distance'].default_value=.05
        links.new(pos,noise.inputs['Vector'])
        links.new(noise.outputs['Fac'],bump.inputs['Height'])
        # 通用输出保持贴图自包含，无需为实例生成 UV。
        # 保留默认输出供 glTF 读取。Cycles 用同样的 PBR 数值叠加石粒、草斑和波纹。
        baseout=nodes.get('Material Output')
        baseout.target='ALL'
        physical=nodes.new('ShaderNodeBsdfPrincipled')
        physical.location=(92,-640)
        physical.inputs['Roughness'].default_value=rough
        physical.inputs['Metallic'].default_value=metal
        cyout=nodes.new('ShaderNodeOutputMaterial')
        cyout.target='CYCLES'
        cyout.location=(494,-620)
        links.new(physical.outputs[0],cyout.inputs[0])
        links.new(bump.outputs['Normal'],physical.inputs['Normal'])
        tint=nodes.new('ShaderNodeValToRGB')
        tint.location=(-329,-718)
        lo,hi=.69,1.17
        signal=noise.outputs['Fac']
        if key.startswith(('Grass.','Leaf.')) or key in ('Lake.Jade','Asphalt','Stone.Gold','Wood.Cedar','Wood.Rose','Wood.Shadow'):
            mote=nodes.new('ShaderNodeTexNoise')
            mote.location=(-690,-654)
            mote.inputs['Scale'].default_value=.59
            mote.inputs['Detail'].default_value=5
            mote.inputs['Roughness'].default_value=.747
            links.new(geo.outputs['Position'],mote.inputs['Vector'])
            blend=nodes.new('ShaderNodeMixRGB')
            blend.location=(-388,-513)
            blend.inputs[0].default_value=.49
            links.new(mote.outputs['Fac'],blend.inputs[1])
            links.new(noise.outputs['Fac'],blend.inputs[2])
            signal=blend.outputs[0]
            lo,hi=(.73,1.19) if key=='Asphalt' else (.46,1.35)
        if key.startswith('Grass.'):
            # 草坪切割方向形成细短纹，疏密不同的草斑控制远景色阶。
            fine=nodes.new('ShaderNodeTexNoise')
            fine.location=(-869,-1414)
            fine.inputs['Scale'].default_value=93./S
            fine.inputs['Detail'].default_value=2.8
            fine.inputs['Roughness'].default_value=.774
            links.new(geo.outputs['Position'],fine.inputs[0])
            micro=nodes.new('ShaderNodeMixRGB')
            micro.location=(-448,-1310)
            micro.inputs[0].default_value=.41
            links.new(signal,micro.inputs[1])
            links.new(fine.outputs[0],micro.inputs[2])
            signal=micro.outputs[0]
            links.new(signal,bump.inputs['Height'])
            bump.inputs['Strength'].default_value=.53
            bump.inputs['Distance'].default_value=.018
            lo,hi=.259,1.513
        if key.startswith(('Stone.','Asphalt','Wall.','Paving.')) or key in ('Steel.Brushed','Tile.Ivory','Ref.Brick','Ref.Porcelain'):
            variation=nodes.new('ShaderNodeMapRange')
            variation.location=(-321,-957)
            variation.inputs[3].default_value=max(.05,rough-.114)
            variation.inputs[4].default_value=min(.99,rough+.114)
            links.new(noise.outputs['Fac'],variation.inputs[0])
            links.new(variation.outputs[0],physical.inputs['Roughness'])
            bump.inputs['Strength'].default_value=.225
            bump.inputs['Distance'].default_value=.005 if key.startswith('Asphalt') else .003
        if key=='Steel.Brushed':
            stretch=nodes.new('ShaderNodeVectorMath')
            stretch.location=(-913,-459)
            stretch.operation='MULTIPLY'
            stretch.inputs[1].default_value=(.16,.16,3.8)
            links.new(pos,stretch.inputs[0])
            links.new(stretch.outputs[0],noise.inputs[0])
            physical.inputs['Anisotropic'].default_value=.39
        if key in ('Tile.Ivory','Steel.Brushed','Wood.Birch'):
            lo,hi=.91,1.065
            bump.inputs['Strength'].default_value=.093
            bump.inputs['Distance'].default_value=.0015
        if key=='Lake.Jade':
            lo,hi=.366,1.43
            # 北岸看暖金弧带，保留横向涟漪，避免把倒影散成大块光斑。
            physical.inputs['Roughness'].default_value=.024
            physical.inputs['IOR'].default_value=1.333
            bump.inputs['Distance'].default_value=.0085
            bump.inputs['Strength'].default_value=.089
        if key.startswith('Wall.') or key in ('Brick.Slate','Ref.Brick','Residence.Orange','Ref.Porcelain','Paving.Rose'):
            lo,hi=.78,1.12
            # R11 和 A23 的错缝劈开砖，按米制世界坐标使不同 Mesh 横缝接续。
            sep=nodes.new('ShaderNodeSeparateXYZ')
            links.new(geo.outputs['Position'],sep.inputs[0])
            pos=nodes.new('ShaderNodeCombineXYZ')
            along=nodes.new('ShaderNodeMath')
            along.operation='ADD'
            links.new(sep.outputs[0],along.inputs[0])
            links.new(sep.outputs[1],along.inputs[1])
            links.new(along.outputs[0],pos.inputs['X'])
            links.new(sep.outputs['Z'],pos.inputs['Y'])
            brick=nodes.new('ShaderNodeTexBrick')
            grey=key=='Brick.Slate'
            tile=key=='Ref.Porcelain'
            terra=key in ('Ref.Brick','Residence.Orange')
            brick.offset=.5;brick.offset_frequency=2
            brick.inputs['Scale'].default_value=1./S
            brick.inputs['Brick Width'].default_value=.40 if grey else .254
            brick.inputs['Row Height'].default_value=.157 if grey else .074
            brick.inputs['Mortar Size'].default_value=.0042 if grey else .0029
            brick.inputs['Mortar Smooth'].default_value=.035
            if tile:
                # 餐厅水平整砖，墙砖按立面错缝。宿舍和教室使用实体分缝。
                brick.offset=0
                brick.inputs['Brick Width'].default_value=.60
                brick.inputs['Row Height'].default_value=.60
                brick.inputs['Mortar Size'].default_value=.0018
                lo,hi=.92,1.057
            elif key=='Paving.Rose':
                brick.inputs['Brick Width'].default_value=.28
                brick.inputs['Row Height'].default_value=.14
                brick.inputs['Mortar Size'].default_value=.0026
                lo,hi=.64,1.16
            elif not terra and not grey:
                brick.inputs['Brick Width'].default_value=.36
                brick.inputs['Row Height'].default_value=.114
            links.new(geo.outputs['Position'] if tile or key=='Paving.Rose' else pos.outputs[0],brick.inputs['Vector'])
            mult=nodes.new('ShaderNodeMath')
            mult.operation='MULTIPLY_ADD'
            mult.inputs[1].default_value=-.53
            links.new(brick.outputs['Fac'],mult.inputs[0])
            links.new(signal,mult.inputs[2])
            signal=mult.outputs[0]
            links.new(signal,bump.inputs['Height'])
            bump.inputs['Distance'].default_value=.002 if tile else .0055
            for j,node in enumerate((sep,along,pos,brick,mult)):node.location=(-1340+j*202,-1147)
        for elem,mult,location in zip(tint.color_ramp.elements,[lo,hi],[.259,.746]):
            elem.position=location
            elem.color=tuple(min(1.,v*mult) for v in rgb(code)[:3])+(1.,)
        links.new(signal,tint.inputs[0])
        links.new(tint.outputs[0],physical.inputs['Base Color'])
    return m

def palette():
    for spec in [
        ('Wood.Birch','cfa174',.4,.022,29),('Tile.Ivory','ebe8df',.244,.032,72),
        ('Mirror.Silver','e2ecef',.052,.951),('Fabric.Blue','457ab0',.86,0,87),
        ('Board.Green','19443c',.65,.012),('Steel.Brushed','c1cace',.293,.808,96),
        ('Light.Room','fff6e1',.39,.025,0,('fff3dc',.83)),
        ('Brick.Slate','565d61',.79,.01,51),('Brick.Joint','414850',.86),
        ('Clay.Trim','b87852',.8),('Clay.Sill','726058',.71,.09),
        ('Door.Vermilion','a73a2c',.49,.13,39),('Vent.Brown','47322d',.41,.33),
        ('HVAC.White','e3e2de',.46,.27),('HVAC.Fan','646b6a',.57,.32),
        ('Light.Wash','ffd48e',.32,.04,0,('ffb544',.022)),
        ('Light.LakeArc','ffdfa1',.29,.08,0,('ffb84e',.12)),
        ('Bridge.Paver','c2c4c0',.58,.04,46),('Bridge.Rib','959a95',.62,.05,36),
        ('Bridge.White','f2f2eb',.54,.03,48),('Bridge.Curb','e6e6de',.66,.03,44),
        ('Lake.Fascia','326953',.81,0,31),('Lake.Bronze','573527',.38,.38,33),
        ('Lake.Paver','c4947c',.6,.04,48),
        ('Light.Pole','f3f4fa',.39,.11,0,('eef2ff',.21)),
        ('Glass.Study','405569',.187,.36,0,('ffd892',.003)),
        ('Glass.Shade','222e38',.246,.37,0,('ffce87',.002)),
        ('Wall.Sand','c59f82',.76,0,49),('Wall.Honey','d5b495',.71,0,52),
        ('Wall.Light','e7d9c6',.71,0,42),('Wall.Ivory','eee8db',.59,0,58),
        ('Wall.Reveal','916e5a',.8,0,51),('Wall.Seam','ba835c',.85),
        ('Stone.Slate','585c5f',.63,.03,34),('Stone.Basalt','3c434a',.58,.04,24),
        ('Stone.Granite','9d9a95',.7,0,55),('Stone.Marble','ebe5d9',.38,.04,52),
        ('Stone.Pearl','bdbab3',.52,0,42),('Stone.Gold','c7ae83',.81,0,16),
        ('Stone.Charcoal','30343a',.74,.03,51),('Stone.Silt','bdac92',.82,0,25),
        ('Tile.Clay','a95440',.58,.04,38),('Tile.Red','913f30',.62,.02,30),
        ('Tile.Ridge','c6704d',.56,.05,39),('Tile.Grey','495360',.51,.19,42),
        ('Red.Grille','791d32',.42,.27,42),('Red.Rib','9c3143',.47,.24,32),
        ('Red.Wine','431525',.55,.16),('Red.Ceremony','d10d17',.521,.116),
        ('Red.Silk','e2151d',.69,0,65),('Gold.Letters','ffdb72',.26,.65,0,('ffbf41',.16)),
        ('Gold.Bronze','ad692b',.36,.69),('Gold.Star','ffde54',.46,.24),
        ('Metal.Frame','283442',.31,.59),('Metal.Iron','24242a',.4,.56),
        ('Metal.Black','181c23',.43,.42),('Metal.Zinc','a5adb1',.32,.69),
        ('Metal.Aluminium','d6d7d2',.28,.67),('Metal.White','f0f2eb',.38,.25),
        ('Metal.Blue','185499',.31,.41),('Metal.Teal','256998',.34,.43),('Sign.Navy','1e2e4b',.53,.22),
        ('Glass.Window','4c6270',.178,.441,0,('ffb65e',.004)),
        ('Glass.Recess','192a3c',.23,.38,0,('ffc782',.003)),
        ('Glass.Sky','839eb1',.157,.372,0,('ffcb79',.005)),
        ('Glass.Curtain','567b91',.143,.425,0,('ffb85f',.004)),
        ('Glass.Span','213955',.21,.4,0,('ffb85f',.003)),
        ('Light.Street','f4edcf',.28,.1,0,('ffdc88',.45)),
        ('Light.Cornice','ffe1a1',.32,.1,0,('ffd682',.16)),
        ('Asphalt','494b4f',.91,0,52),('Asphalt.Dark','31373e',.87,0,42),
        ('Paving.Edge','d5d1c3',.71,0,45),('Paving.Light','cdbfaa',.68,0,49),
        ('Paving.Ground','bfb3a1',.78,0,43),('Paving.Warm','b8a890',.74,0,46),
        ('Paving.Joint','8e8579',.76),('Paving.Rose','ad6956',.78,0,44),
        ('Paving.Fired','9c5846',.81,0,55),('Paving.Clay','be7e66',.78,0,58),
        ('Paving.RedGap','794a40',.83,0,34),
        ('Grass.Lawn','697f4e',.93,0,6.7),('Grass.Sun','8c9c5d',.92,0,7),
        ('Grass.Hill','6a853f',.92,0,6.4),('Grass.Shade','587439',.96,0,6.7),
        ('Leaf.Moss','526d35',.82,0,32),('Leaf.Fresh','869d4a',.84,0,32),('Leaf.Olive','607747',.8,0,33),('Leaf.Spring','8b9d57',.81,0,27),
        ('Leaf.Forest','375932',.86,0,30),('Leaf.Wine','6c2233',.8,0,24),
        ('Lake.Jade','294e50',.024,.19,2.4),('Lake.Edge','54786a',.31,.14,3.2),
        ('Wood.Cedar','8e4835',.58,.04,35),('Wood.Rose','683225',.49,.04,35),
        ('Wood.Shadow','45251f',.63,0,43),('Wood.Rail','b36948',.46,0,41),
        ('Lotus.Green','275654',.109,.17),('Lotus.Leaf','629a75',.139,.13),
        ('Lotus.Deep','2d665d',.135,.14),('Lotus.Rose','e56788',.144,.11),
        ('Lotus.Blossom','fab4c0',.162,.09),('Lotus.Pearl','ffe2e4',.181,.1),('Lotus.Bud','ffb376',.156,.085)
    ]: material(*spec)

def close_fonts():
    # 所有字形已转换为网格，无需将构建机器的字库路径写入文件。
    for f in fonts.values():
        bpy.data.fonts.remove(f,do_unlink=True)
    fonts.clear()

def place(data,name,x=0,y=0,z=0,rot=0,scale=(1,1,1)):
    obj=bpy.data.objects.new(name,data)
    coll.objects.link(obj)
    obj.location=(x*S,y*S,z*S)
    obj.rotation_euler[2]=rot
    obj.scale=tuple(u*S for u in scale)
    return obj

def mix(a,b,t): return tuple(i+(j-i)*t for i,j in zip(a,b))
def pt(p,z): return (p[0],p[1],z)
def xy(p,q,t): return (p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t)
def rect(x,y,w,d,a=0.):
    c,s=cos(a)*w/2,sin(a)*w/2
    u,v=-sin(a)*d/2,cos(a)*d/2
    return [(x-c-u,y-s-v),(x+c-u,y+s-v),(x+c+u,y+s+v),(x-c+u,y-s+v)]
def ring(x,y,r,n=48,a=0):
    return [(x+r*cos(a+2*pi*i/n),y+r*sin(a+2*pi*i/n)) for i in range(n)]
def ccw(points):
    return points if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(points,points[1:]+[points[0]]))>0 else points[::-1]

class Mesh:
    """一个有多材质插槽的静态批次，或一份可实例化构件。box 的 xyz 是中心。"""
    def __init__(self):
        self.v=[]; self.f=[]; self.mi=[]; self.mat={}; self.smooth=[]; self.fixtures=[]
    def face(self,inds,m,smooth=False):
        self.f.append(inds)
        self.mi.append(self.mat.setdefault(m,len(self.mat)))
        if smooth:self.smooth.append(len(self.f)-1)
    def patch(self,points,m):
        k=len(self.v)
        self.v.extend(points)
        self.face(tuple(range(k,len(self.v))),m)
    def flat(self,poly,z,m):
        self.patch([pt(p,z) for p in ccw(poly)],m)
    def loft(self,P,Q,m,cap=True,smooth=False):
        k,n=len(self.v),len(P)
        self.v.extend(P); self.v.extend(Q)
        for i in range(k,k+n):
            j=k if i==k+n-1 else i+1
            self.face((i,j,j+n,i+n),m,smooth)
        if cap:
            self.face(tuple(range(k+n-1,k-1,-1)),m)
            self.face(tuple(range(k+n,k+n*2)),m)
    def prism(self,poly,z0,z1,m):
        poly=ccw(poly)
        self.loft([pt(p,z0) for p in poly],[pt(p,z1) for p in poly],m)
    def box(self,x,y,z,w,d,h,m,a=0):
        if m=='Light.Room' or (m=='Light.Hall' and z>6):
            self.fixtures.append((m,x,y,z))
        p=rect(x,y,w,d,a)
        self.loft([pt(t,z-h/2) for t in p],[pt(t,z+h/2) for t in p],m)
    def tube(self,p,q,r,m,n=10,r2=None,smooth=True):
        a,b=Vector(p),Vector(q)
        v=(b-a).normalized()
        u=v.cross(Vector((0,0,1) if abs(v.z)<.9 else (0,1,0))).normalized()
        w=v.cross(u)
        if r2 is None:r2=r
        d=[u*cos(2*pi*i/n)+w*sin(2*pi*i/n) for i in range(n)]
        self.loft([tuple(a+r*x) for x in d],[tuple(b+r2*x) for x in d],m,True,smooth)
    def cyl(self,x,y,z,r,h,m,n=24,r2=None):
        self.tube((x,y,z-h/2),(x,y,z+h/2),r,m,n,r2)
    def ball(self,x,y,z,r,m,n=10,k=6,scale=(1,1,1)):
        base=len(self.v)
        a,b,c=(t*r for t in scale)
        self.v.append((x,y,z-c))
        for i in range(1,k):
            elev=pi*(i/k-.5)
            self.v.extend((x+a*cos(elev)*cos(2*pi*j/n),y+b*cos(elev)*sin(2*pi*j/n),z+c*sin(elev)) for j in range(n))
        top=len(self.v)
        self.v.append((x,y,z+c))
        for j in range(n):
            l=base+1+j
            o=base+1+(j+1)%n
            self.face((base,o,l),m,True)
            for _ in range(k-2):
                self.face((l,o,o+n,l+n),m,True)
                l+=n; o+=n
            self.face((l,o,top),m,True)
    def beam(self,p,q,w,h,m):
        x,y,z=p; X,Y,Z=q
        a=atan2(Y-y,X-x)
        u,v=-sin(a)*w/2,cos(a)*w/2
        def seg(x,y,z):
            return [(x-u,y-v,z-h/2),(x+u,y+v,z-h/2),(x+u,y+v,z+h/2),(x-u,y-v,z+h/2)]
        self.loft(seg(x,y,z),seg(X,Y,Z),m)
    def data(self,name):
        data=bpy.data.meshes.new(name)
        if self.fixtures:room_emitters[data.name]=self.fixtures
        data.from_pydata(self.v,[],self.f)
        for m in self.mat:data.materials.append(M[m])
        data.polygons.foreach_set('material_index',self.mi)
        for j in self.smooth:data.polygons[j].use_smooth=True
        data.update()
        return data
    def link(self,name,*args,**kw):
        return place(self.data(name),name,*args,**kw)

def lettering(text,x,y,z,width,height,depth=.095,mat='Gold.Letters',font='STXINGKA.TTF',spacing=1.29,angle=0):
    """本机字形转为实体，导出后无字库依赖。默认面向 -Y，xyz 是字面中心。"""
    key=(text,mat,font,spacing)
    extent=(width,depth,height)
    if key in inscriptions:
        return place(inscriptions[key],'铭文 · '+text,x,y,z,angle,extent)
    if font not in fonts:
        fonts[font]=bpy.data.fonts.load(str(Path('C:/Windows/Fonts')/font))
    curve=bpy.data.curves.new(text,'FONT')
    curve.font=fonts[font]
    curve.body=text
    curve.align_x='CENTER'
    curve.align_y='CENTER'
    curve.space_character=spacing
    curve.extrude=.04
    curve.resolution_u=4
    # 细笔画不倒角，避免汉字内孔被过宽斜面封住。
    o=bpy.data.objects.new(text,curve)
    coll.objects.link(o)
    dg=bpy.context.evaluated_depsgraph_get()
    data=bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    while data.uv_layers: data.uv_layers.remove(data.uv_layers[0])
    bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.curves.remove(curve)
    lo=[min(v.co[i] for v in data.vertices) for i in range(3)]
    hi=[max(v.co[i] for v in data.vertices) for i in range(3)]
    for v in data.vertices:
        a,b,c=[(v.co[i]-(lo[i]+hi[i])/2)/(hi[i]-lo[i]) for i in range(3)]
        v.co=(a,-c,b)
    data.materials.append(M[mat])
    data.name='铭文 · '+text
    inscriptions[key]=data
    return place(data,'铭文 · '+text,x,y,z,angle,extent)
