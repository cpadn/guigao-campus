"""1045 四德园 · 局部 +Y 朝走廊。202 室内由网页独立挂载。"""
from functools import lru_cache
from math import cos, sin, pi
import blf, bpy, imbuf
import numpy as np
from kit import Mesh, place, rect, material
import navdata as nav

FRAME, WHITE = 'Metal.Frame', 'Metal.White'


def squat_pan(b,x,y,angle=0):
    """共用白瓷蹲位，局部 -Y 指向水箱。"""
    start=len(b.v)
    def rim(w,d,cy,h):
        return [(w*cos(i*pi/6),cy+d*sin(i*pi/6),h) for i in range(12)]
    rings=[rim(.25,.364,0,.007),rim(.248,.36,0,.073),
           rim(.137,.301,0,.078),rim(.114,.265,0,.034),rim(.063,.072,-.158,.009)]
    for p,q in zip(rings,rings[1:]):
        b.loft(p,q,WHITE,cap=False,smooth=True)
    b.patch(rings[-1],FRAME)
    for u in (-.182,.182):
        b.box(u,0,.043,.119,.584,.08,WHITE)
        for i in range(6):
            b.box(u,-.23+i*.09,.086,.095,.017,.007,'Stone.Pearl')
    c,s=cos(angle),sin(angle)
    b.v[start:]=[(x+c*u-s*v,y+s*u+c*v,h) for u,v,h in b.v[start:]]



def palette():
    material('SD.Frame','263438',.46,.26)
    material('SD.Petrol','245254',.49,.15)
    material('SD.Reveal','102f30')
    material('SD.Tile','e7e7e1',.24,.03,32)


def _front(b,r):
    # 1045 廊面，门净宽 0.95，窗宽随开间调整。墙裙只加在实体墙上。
    c,w=(.53+r)/2,r-.53
    for u,h in ((-c,1.18),(c,.9)):
        b.box(u,3.093,h/2,w,.014,h,'SD.Tile')
        b.box(u,3.104,.089,w,.018,.178,'Stone.Basalt')
        for j in range(1,3):
            b.box(u+(j/3-.5)*w,3.101,h/2,.005,.003,h,'Stone.Pearl')
        b.box(u,3.101,.60,w,.003,.005,'Stone.Pearl')
    for u,z,width,h in [(-c,1.495,w,2.99),(0,2.798,1.06,.384),(c,.478,w,.956),
                         (c,2.777,w,.426),(.575,1.76,.09,1.608),(r-.045,1.76,.09,1.608)]:
        b.box(u,2.994,z,width,.184,h,'Wall.Ivory')
    b.box(c,2.979,1.76,w-.18,.025,1.608,'Glass.Study')
    for j in range(-2,3):
        b.box(c+j*(w-.204)/4,3.067,1.76,.021,.024,1.608,'Metal.Frame')
    b.box(c,3.067,1.74,w-.18,.024,.029,'Metal.Frame')
    b.box(c,3.011,.949,w-.07,.262,.055,'Stone.Pearl')
    for u in (-.503,.503):
        b.box(u,2.99,1.303,.059,.221,2.606,'SD.Frame')
    for z in (2.174,2.579):
        b.box(0,2.998,z,.976,.199,.055,'SD.Frame')
    b.box(0,2.991,2.382,1.02,.019,.426,'Glass.Window')
    b.box(0,3.04,2.376,.036,.084,.385,'SD.Frame')
    b.box(0,3.014,.013,1.05,.24,.026,'Stone.Pearl')
    b.box(0,3.023,1.085,.95,.06,2.139,'SD.Petrol')
    for z,h in ((.65,.966),(1.632,.66)):
        b.box(0,3.055,z,.758,.015,h+.043,'SD.Reveal')
        b.box(0,3.067,z,.716,.015,h,'SD.Petrol')
    b.box(-.411,3.072,1.005,.069,.04,.205,'Metal.Aluminium')
    b.box(-.352,3.139,1.036,.162,.042,.037,'Steel.Brushed')
    b.box(-.411,3.108,1.036,.032,.093,.033,'Steel.Brushed')


@lru_cache(None)
def _shell(width,opened):
    b=Mesh()
    half=width/2
    r=half-.076
    if not opened:
        # 瓷墙裙上方控制盒与应急照明，立管贴分户墙，避开门牌及拉手。
        b.box(-r+.161,3.157,1.334,.204,.119,.271,'Metal.Zinc')
        b.box(-r+.161,3.22,1.373,.137,.01,.055,FRAME)
        b.cyl(-r+.036,3.185,1.495,.047,2.99,WHITE,9)
        for z in (.27,1.91,2.61):
            b.cyl(-r+.036,3.185,z,.054,.037,'Metal.Zinc',9)
        b.box(.783,3.138,2.742,.353,.082,.137,WHITE)
        for dx in (.694,.866):
            b.box(dx,3.187,2.742,.124,.029,.078,'Light.Cornice')
        _front(b,r)
        for side in (-1,1):
            b.box(side*(half-.038),-1.045,1.495,.076,8.17,2.99,'Wall.Ivory')
        b.box(0,-2.48,1.49,2*r,.108,2.98,'Wall.Light')
        b.box(-.354,-2.546,1.658,2*r-.94,.035,1.62,'Glass.Recess')
        b.box(.254,-3.777,1.495,.12,2.59,2.99,'Wall.Sand')
        b.box((r+.254)/2,-5.01,1.495,r-.254,.15,2.99,'Wall.Light')
        c,w=(.196-r)/2,.196+r
        b.box(c,-5.104,.521,w,.202,1.042,'Wall.Honey')
        b.box(c,-5.105,1.067,w,.266,.066,'Stone.Pearl')
        b.box(c,-5.11,2.841,w,.18,.294,'Residence.Blue')
        b.box(c,-5.084,1.211,w,.049,.039,'Metal.Aluminium')
        for u in (-r+.022,.167):
            b.box(u,-5.084,1.897,.047,.049,1.587,'Metal.Aluminium')
    # 202 只留外檐、百叶、廊灯和门牌座。分户墙、入户扇都属于 Dorm_Envelope。
    for side in (-1,1):
        b.box(side*(half-.04),-5.196,1.495,.08,.216,2.99,'Wall.Sand')
    u,w=(r+.317)/2,r-.354
    b.box(u,-5.132,1.891,w,.06,1.61,'SD.Frame')
    for j in range(12):
        b.box(u,-5.216,1.148+j*.132,w,.139,.071,'Residence.Louver')
    u=-.858 if opened else -.872
    b.box(u,3.116,1.655,.528,.036,.284,'SD.Frame')
    b.box(u,3.137,1.778,.492,.009,.011,'Gold.Bronze' if opened else 'Metal.Aluminium')
    b.box(0,4.256,2.923,.54,.187,.047,'Light.Room')
    # 转成 1045 房间局部坐标（glTF +Z 向廊）；翻面时同步绕序和灯心。
    b.v=[(x,-y,z) for x,y,z in b.v]
    b.f=[face[::-1] for face in b.f]
    b.fixtures=[(m,x,-y,z) for m,x,y,z in b.fixtures]
    return b.data('四德园 · '+('202 开门样板外檐' if opened else '标准宿舍门窗及阳台')+f' {width:.3f}')


def _atlas():
    # 8 列 × 10 行，同号共用一格。在内存生成并打包，复建不读旧 GLB。
    buf=imbuf.new((2048,1280))
    with buf.with_buffer(write=True) as pixels:
        a=np.asarray(pixels).reshape(10,128,8,256,4)
        a[:]=(17,57,58,255)
        a[:,(6,121),:,10:246]=(175,190,170,255)
        a[:,10:118,:,(7,248)]=(175,190,170,255)
        for u in (20,236):
            a[:,62:66,:,u-2:u+2]=(224,216,174,255)
    font=blf.load('C:/Windows/Fonts/ariblk.ttf')
    blf.size(font,97)
    blf.color(font,1,.98,.77,1)
    with blf.bind_imbuf(font,buf):
        for i in range(80):
            text=str((i//16+2)*100+i%16+1)
            w,h=blf.dimensions(font,text)
            blf.position(font,256*(i%8)+(256-w)/2,128*(9-i//8)+(128-h)/2,0)
            blf.draw_buffer(font,text)
    img=bpy.data.images.new('四德园门牌 201–616',2048,1280,alpha=False)
    with buf.with_buffer() as pixels:
        img.pixels.foreach_set((np.asarray(pixels,dtype=np.float32)/255).ravel())
    img.pack()
    m=material('墨绿搪瓷门牌','ffffff',.39,.12)
    nodes=m.node_tree.nodes
    tex=nodes.new('ShaderNodeTexImage')
    tex.image=img
    m.node_tree.links.new(tex.outputs['Color'],nodes['Principled BSDF'].inputs['Base Color'])
    return m.name


def build(wings,levels):
    plates=Mesh()
    mat=_atlas()
    uv=[]
    for wing in wings:
        name,x,y,sign,w=wing['name'],wing['x'],-wing['z'],wing['sign'],wing['length']
        a=0 if sign==1 else pi
        def loc(u,v):
            return x+sign*u,y+sign*v
        special=name=='尚德园1栋'
        for f,z in enumerate(levels,2):
            nav.upper_deck(name[:-1]+str(f)+'层寝室外廊','dorm',rect(*loc(w/2,0),w,10.8,a),z)
            left=0
            for j in range(16):
                opened=special and f==2 and j==1
                width=(3.75 if opened else 3.11) if special and f==2 else w/16
                u=left+width/2
                left+=width
                number=f*100+j+1
                obj=place(_shell(width,opened),name+str(number)+(' · 样板门廊' if opened else ' · 封闭宿舍'),*loc(u,0),z,pi if sign==1 else 0)
                obj['wing'],obj['roomNumber'],obj['showroom']=name,number,opened
                c=u+(.858 if opened else .872)
                plates.patch([(*loc(c+dx,3.139),z+h) for dx,h in
                              ((.252,1.525),(-.252,1.525),(-.252,1.763),(.252,1.763))],mat)
                col,row=j%8,2*(f-2)+j//8
                uv.extend(((col+i)/8,1-(row+k)/10) for i,k in ((.01,.99),(.99,.99),(.99,.01),(.01,.01)))
        def closed(tag,l,r,low,high):
            nav.block(name+tag+'封闭宿舍',*loc((l+r)/2,-1.0955),r-l,8.389,low,high,a)
        if special:
            closed('二层西段',0,3.11,4.24,7.24)
            closed('二层东段',6.86,w,4.24,7.24)
            closed('三至六层',0,w,7.47,20.2)
        else:
            closed('',0,w,4.24,20.2)
    obj=plates.link('四德园门牌')
    obj.data.uv_layers.new().data.foreach_set('uv',np.array(uv,dtype=np.float32).ravel())
    obj['residence'],obj['count']='plates',len(plates.f)
    _navigation(wings)


def _navigation(wings):
    # 正式 1045 门槛、阳台及家具碰撞为 Three.js 世界米，勿再做二次转轴。
    sample='尚德园1栋202'
    path=[[155.785, 4.24, -201.14], [155.785, 4.24, -198.92714], [156.085, 4.24, -197.9849], [156.104, 4.24, -193.21934], [156.275, 4.24, -193.01096]]
    nav.info["residence"]=dict(floors=[2,3,4,5,6],roomsPerFloor=16,sample=sample,
        center=[155.785, 4.24, -196.49],entry=[155.785, 4.24, -199.98716],
        balcony=[156.104, 4.24, -194.18876],path=path,wings=wings)
    line=[[x,z] for x,_,z in path]
    nav.info['routes'].extend([
        dict(name=sample+'外廊经床间至镜台',startY=4.24,centerline=line),
        dict(name=sample+'镜台返回西梯',startY=4.24,centerline=line[::-1]+[[147.84,-201.14]])])
    for tag,pos,target,key in (
        ('样板寝室', [155.78, 4.24, -199.55228], [156.107, 5.33, -194.18876], 'bed'),
        ('双厕镜台', [156.275, 4.24, -193.01096], [155.355, 5.6, -193.06532], 'bath'),
        ('二层门外', [155.785, 4.24, -201.14], [155.785, 5.74, -197.849], 'door'),
    ):
        nav.info['teleports'].append(dict(name=sample+' '+tag,position=pos,target=target,dorm=key))
    for tag,l,r,h in (
        ('房门', [155.35, 4.24, -199.98716], [156.265, 4.24, -199.98716], 2.18),
        ('阳台门', [155.707, 4.24, -194.225], [156.497, 4.24, -194.225], 2.1),
        ('外卫门', [155.54, 4.24, -192.8207], [155.54, 4.24, -192.16838], 2.13),
    ):
        nav.info['openings'].append(dict(name=sample+tag,left=l,right=r,clearHeight=h))
    for tag,x0,z0,x1,z1,h in (
        ('分户墙', 157.475, -200.09588, 157.66, -191.86034, 7.22),
        ('分户墙', 153.91, -200.09588, 154.095, -191.86034, 7.22),
        ('入户墙', 156.265, -200.0687, 157.525, -199.90562, 7.22),
        ('入户墙', 154.045, -200.0687, 155.305, -199.90562, 7.22),
        ('开门扇', 155.27, -199.99622, 155.35, -199.12646, 6.43),
        ('左床柜', 156.543, -198.54118, 157.485, -194.43882, 6.4),
        ('右床柜', 154.085, -198.54118, 155.027, -194.43882, 6.4),
        ('行李', 156.695, -199.68818, 157.365, -198.74594, 5.32),
        ('盆桶', 154.215, -199.40732, 154.745, -198.99056, 4.71),
        ('阳台窗墙', 156.497, -194.32013, 157.525, -194.17064, 7.22),
        ('阳台隔墙', 154.045, -194.32013, 155.655, -194.17064, 7.22),
        ('玻璃门', 155.654, -194.19782, 155.707, -193.49114, 6.35),
        ('阳台护栏', 155.545, -192.00711, 157.525, -191.85128, 5.46),
        ('镜台', 156.875, -194.1344, 157.525, -192.00983, 5.42),
        ('后墙', 154.045, -192.01436, 155.565, -191.92376, 7.22),
        ('卫浴隔墙', 154.045, -193.11968, 155.572, -193.02908, 7.22),
        ('近室白门', 155.453, -194.19782, 155.581, -193.0019, 6.42),
        ('外卫门框', 155.475, -193.07438, 155.595, -192.86056, 7.22),
        ('外卫门框', 155.475, -192.16838, 155.595, -191.96906, 7.22),
        ('外卫白门', 154.695, -192.92036, 155.485, -192.82251, 6.38),
    ):
        nav.info['blockers'].append(dict(name=sample+tag,kind='polygon',minY=4.24,maxY=h,
            polygon=[[x0,z0],[x1,z0],[x1,z1],[x0,z1]]))
