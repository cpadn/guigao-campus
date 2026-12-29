"""三苑食堂、培训楼与周转房。地面坐标按 U26/U28 配准，kit 与 navdata 各自应用 S。
A24–26 看檐口、砖柱、遮阳和字色，U09 与航拍 8.3/12.3 s 看侧入口。
4366 照片与视频按门厅、长桌、排队带、玻璃堂口和备餐实墙分层还原。
三轮 01/03 校正白栅后梯向与瓷砖做法。净宽、平台与培训楼内部按地块及通行需求估算。
U02/U10/A43 看北区轮廓及窗带。层高、进深、背面、室内和通道净宽均为估计。
"""
from functools import lru_cache
from math import sin, cos, pi
from kit import Mesh, group, place, rect, ring, pt, lettering, material
from details import hip
from foliage import tree, bush
import navdata as nav

EAST, NORTH, WEST = pi/2, pi, -pi/2
APRON, F, U = .043, .16, 4.64
SAND, LIGHT, WHITE = 'Wall.Sand', 'Wall.Light', 'Wall.Ivory'
GLASS, STEEL = 'Glass.Hall', 'Steel.Brushed'
STAIR_HALF = 3.10
RAIL_OFFSET, RAIL_RADIUS = .15, .03
STICKER_Y = .54
FRAME, SLATE = 'Metal.Frame', 'Stone.Slate'
BRICK, SCARLET, MAROON = 'Ref.Brick', 'Ref.Scarlet', 'Ref.Mulberry'
BIRCH, CEILING, LAMP = 'Ref.Birch', 'Ref.Porcelain', 'Light.Cornice'
HOUSES = (('西北', -233, 571), ('东北', -181, 572), ('西南', -232, 527))


def _floor(b, name, x0, y0, x1, y1, top=F, mat=CEILING, base=.019):
    p = rect((x0+x1)/2, (y0+y1)/2, x1-x0, y1-y0)
    b.prism(p, base, top, mat)
    nav.deck(name, 'landing', p, top)


def _slab(b, name, bounds, holes, bottom, top, mat=CEILING):
    """梯井与阶梯、平台共边。铺地、首层台基和楼板均不在梯下登记可走面。"""
    panels=[bounds]
    for x0,y0,x1,y1 in holes:
        rest=[]
        for l,d,r,u in panels:
            a,c=max(x0,l),min(x1,r)
            k,t=max(y0,d),min(y1,u)
            if a>=c or k>=t:
                rest.append((l,d,r,u))
                continue
            rest.extend(p for p in ((l,d,a,u),(c,d,r,u),(a,d,c,k),(a,t,c,u))
                        if p[2]-p[0]>.001 and p[3]-p[1]>.001)
        panels=rest
    for i,(l,d,r,u) in enumerate(panels):
        poly=rect((l+r)/2,(d+u)/2,r-l,u-d)
        b.prism(poly,bottom,top,mat)
        tag=name if not i else name+str(i+1)
        if top>F:
            nav.upper_deck(tag,'landing',poly,top)
            nav.poly(tag+'楼板',poly,bottom,top-.006)
        else:
            nav.deck(tag,'landing',poly,top)


def _flights(count, top):
    """沿局部 +X 上行。半层休息台计入下段最后一级。"""
    u=0.
    for i in range(count):
        # 最后一级与梯厅同高，进深覆盖行走半径及一步预判距离。
        end=u+(1.636 if i+1==count//2 else .56 if i+1==count else .308)
        yield u,end,F+(top-F)*(i+1)/count
        u=end


@lru_cache(None)
def _stair_mesh(count, top, half):
    """局部 +X 上行，Y 是踏面横向。休息台两端的扶手、墙裙、玻璃共同折转。"""
    b=Mesh()
    steps=list(_flights(count,top))
    dz=(top-F)/count
    width=2*half
    for j,(u,v,z) in enumerate(steps):
        m=(u+v)/2
        b.box(m,0,(z+.019)/2,v-u,width,z-.019,'Ref.Tread')
        # 两道压纹止滑条。踏鼻和踢面交错排砖，避开绿贴。
        for dx in (.031,.054):
            b.flat(rect(u+dx,0,.010,width-.16),z+.002,SLATE)
        for k in range(-int(half/.6),int(half/.6)+1):
            y=(k+.25 if j%2 else k-.25)*.6
            if abs(y)<half-.08:
                b.flat(rect(m,y,v-u-.002,.004),z+.001,'Ref.Grout')
                b.box(u-.001,y,z-dz/2,.002,.004,dz,'Ref.Grout')
        if v-u>.4:
            for k in (1,2):
                b.flat(rect(u+k*(v-u)/3,0,.004,width-.16),z+.0015,'Ref.Grout')
        if j in (1,7,13,18,24):
            b.box(u-.004,STICKER_Y,z-dz/2,.006,.418,.122,'Ref.Exit')
            b.box(u-.008,STICKER_Y-.133,z-dz/2,.003,.008,.101,WHITE)
            # 贴纸朝向 -X，站在梯脚能读到正面。
            b.tube((u-.008,STICKER_Y-.171,z-.047),(u-.012,STICKER_Y-.171,z-.047),.012,WHITE,8)
            for y,h,yy,hh in ((-.17,.06,-.19,.09),(-.18,.074,-.155,.074),
                              (-.19,.09,-.153,.106),(-.19,.09,-.204,.106)):
                b.beam((u-.01,STICKER_Y+y,z-h),(u-.01,STICKER_Y+yy,z-hh),.006,.007,WHITE)
    i=count//2-1
    u,v,h=steps[i]
    end=steps[-1][1]
    # 第一、末级各设水平回弯，半层中间保持水平。
    knots=[(0,F+dz),(u,h),(v-.308,h),(steps[-1][0],top),(end,top)]
    for side in (-1,1):
        rail=side*(half-RAIL_OFFSET)
        for (x,z),(xx,zz) in zip(knots,knots[1:]):
            wall=side*(half-.05)
            b.beam((x,wall,z+.50),(xx,wall,zz+.50),.098,1.34,WHITE)
            pane=side*(half-.107)
            n=max(1,round((xx-x)/1.42))
            for k in range(n):
                a,c=k/n,(k+1)/n
                l,r=x+(xx-x)*a, x+(xx-x)*c
                low,hi=z+(zz-z)*a, z+(zz-z)*c
                b.beam((l+.003,pane,low+.64),(r-.003,pane,hi+.64),.012,1.23,GLASS)
                # 斜墙上方封到二楼井口栏，白栅一侧保留透光。
                if low<top-.01:
                    for d in (-.005,.005):
                        b.patch([(l,pane+d,low+1.25),(r,pane+d,hi+1.25),
                                 (r,pane+d,top+1.32),(l,pane+d,top+1.32)],GLASS)
                    b.box(l,pane,(top+low)/2+1.29,.029,.032,top-low+.068,FRAME)
                mid=(l+r)/2
                anchor=(low+hi)/2+.828
                b.tube((mid,wall,anchor),(mid,rail,anchor),.016,STEEL,10)
                b.tube((mid,pane,anchor),(mid,pane-side*.021,anchor),.046,STEEL,12)
                b.cyl(mid,rail,anchor+.041,.015,.082,STEEL,10)
            b.tube((x,rail,z+.91),(xx,rail,zz+.91),RAIL_RADIUS,STEEL,16)
            b.tube((x,pane,z+1.258),(xx,pane,zz+1.258),.016,STEEL,10)
        for x,z in knots:
            b.ball(x,rail,z+.91,RAIL_RADIUS,STEEL,10,6)
        for x,z in (knots[0],knots[-1]):
            b.tube((x,rail,z+.91),(x,side*(half-.07),z+.91),RAIL_RADIUS,STEEL,12)
        b.box(end/2,side*(half-.104),top+1.318,end,.052,.048,STEEL)
    b.box(-.069,0,top+.62,.032,width,1.24,GLASS)
    b.box(-.069,0,top+.07,.098,width,.14,FRAME)
    b.tube((-.069,-half,top+1.24),(-.069,half,top+1.24),.032,STEEL,12)
    return b.data(('三苑' if top==U else '培训楼')+' · 玻璃护板与防滑砖梯')


def _stair(b, name, x, y, a, top=U, count=28):
    """踏步与井口同边，末级之后整个楼板直接作梯厅，净宽以扶手内沿计。"""
    f=_Face(b,x,y,a)
    half=STAIR_HALF if top==U else 1.17
    place(_stair_mesh(count,top,half),name+'大楼梯',x,y,0,a)
    faces=[]
    for j,(u,v,z) in enumerate(_flights(count,top)):
        faces.append([pt(f.xy(p,q),z) for p,q in ((u,-half),(v,-half),(v,half),(u,half))])
        if j in (1,7,13,18,24):
            lettering('小心地滑',*f.xy(u-.011,STICKER_Y+.035),z-(top-F)/count/2,.283,.074,.003,WHITE,angle=a+WEST)
    east=name=='东苑东'
    nav.upper_surface('东苑白栅内梯二十八级' if east else name+'梯段','step',faces)
    for s in (-1,1):
        d=s*(half-RAIL_OFFSET)
        nav.barrier(name+'梯侧护栏',[f.xy(0,d),f.xy(v,d)],RAIL_RADIUS,.01,top+1.34)
    mid=(count//2-1)*.308+.55
    for l,r,cap in ((.55,mid,F+.119),(mid,v,faces[count//2-1][0][2]-.222)):
        nav.block(name+'封闭梯基',*f.xy((l+r)/2),r-l,2*half,.01,cap,a)
    nav.block(name+'梯下端墙',*f.xy(v-.074),.148,2*half,.01,top-.26,a)
    nav.block(name+'二层井口横栏',*f.xy(-.069),.098,2*half,top,top+1.272,a)
    clear=half-RAIL_OFFSET-RAIL_RADIUS
    nav.opening('东苑白栅梯脚' if east else name+'梯脚',f.xy(-.5,-clear),f.xy(-.5,clear),F,
                (4.25 if top==U else 3.297)-F)
    nav.opening('东苑梯顶' if east else name+'梯顶',f.xy(v+.6,-clear),f.xy(v+.6,clear),top,
                (8.73 if top==U else 7.38)-top)
    xs,ys=zip(f.xy(0,-half),f.xy(v,half))
    return tuple(round(k,5) for k in (min(xs),min(ys),max(xs),max(ys)))


def _paving(b, name, x0, y0, x1, y1, holes=()):
    _slab(b,name+'铺地',(x0,y0,x1,y1),holes,-.025,APRON,'Stone.Pearl')
    for i in range(1, round((x1-x0)/2)):
        x = x0+(x1-x0)*i/round((x1-x0)/2)
        b.flat(rect(x, (y0+y1)/2, .022, y1-y0), APRON+.002, 'Paving.Joint')
    for j in range(1, round((y1-y0)/2)):
        y = y0+(y1-y0)*j/round((y1-y0)/2)
        b.flat(rect((x0+x1)/2, y, x1-x0, .022), APRON+.003, 'Paving.Joint')


class _Face:
    """局部 X 沿墙向右，Y 向楼内。门框、墙段、开口取同一坐标。"""
    def __init__(self, b, x, y, a=0):
        self.b, self.x, self.y, self.a = b, x, y, a
        self.c, self.s = round(cos(a)), round(sin(a))

    def xy(self, u, v=0):
        return self.x+u*self.c-v*self.s, self.y+u*self.s+v*self.c

    def box(self, u, v, z, w, d, h, m):
        self.b.box(*self.xy(u, v), z, w, d, h, m, self.a)

    def solid(self, name, u, v, w, d, lo, hi, m):
        self.box(u, v, (lo+hi)/2, w, d, hi-lo, m)
        nav.block(name, *self.xy(u, v), w, d, lo, hi, self.a)

    def opening(self, name, u, v, w, clear, z=F):
        nav.opening(name, self.xy(u-w/2, v), self.xy(u+w/2, v), z, clear)

    def sign(self, name, u=0, z=4.41, width=7.96, h=.97, ink=SCARLET, v=-.458):
        lettering(name, *self.xy(u, v), z, width, h, .095, ink, spacing=1.92, angle=self.a)


def _gatewall(face, name, width, doors, ceiling=4.25, pitch=5.8, trim=BRICK, base=F, half=1.65):
    """玻璃在柱列后，门中留空，两扇带拉手的门沿左右窗格推开。"""
    f = face
    top = min(base+2.96, ceiling-.54)
    ends = [-width/2] + [u+off for u in sorted(doors) for off in (-half, half)] + [width/2]
    for i in range(0, len(ends), 2):
        left, right = ends[i:i+2]
        span, mid = right-left, (right+left)/2
        n = max(1, round(span/pitch))
        w = span/n
        nav.block(name+'玻璃隔墙', *f.xy(mid), span, .36, base-.12, ceiling, f.a)
        f.box(mid, 0, base+.10, span, .32, .20, SLATE)
        for j in range(n):
            u = left+(j+.5)*w
            f.box(u, .008, (base+.2+top)/2, w-.055, .072, top-base-.2,
                  'Glass.Hall')
            f.box(u, .052, (top+ceiling)/2, w-.055, .066, ceiling-top, 'Glass.Hall')
            f.box(u, 0, (base+ceiling)/2, .074, .17, ceiling-base, FRAME)
            for s in (-1,1):
                f.box(u+s*w*.25,0,(top+base+.2)/2,.055,.141,top-base-.2,FRAME)
            f.box(u,0,top-.684,w-.024,.131,.058,FRAME)
            if j:
                f.box(u-w/2, 0, (base+ceiling)/2, .35, .36, ceiling-base, trim)
            for z in (base+.24, top, ceiling-.135):
                f.box(u, 0, z, w, .161, .087, FRAME)
        for u in (left+.075, right-.075):
            f.box(u, 0, (base+ceiling)/2, .15, .31, ceiling-base, trim)
    for j, u in enumerate(doors):
        tag = name + ('入口' if len(doors) == 1 else '入口'+str(j+1))
        f.opening(tag, u, 0, 2*half-.12, top-.079-base, base)
        f.box(u, 0, (ceiling+top)/2, 2*half, .091, ceiling-top, 'Glass.Hall')
        f.box(u, 0, top, 2*half, .32, .134, FRAME)
        f.box(u, -.1, top+.24, .73, .165, .24, 'Ref.Exit')
        if base>F:
            lettering('二层',*f.xy(u,-.197),top+.24,.54,.171,.025,WHITE,spacing=1.54,angle=f.a)
        for side in (-1, 1):
            nav.block(tag+'门框拉手',*f.xy(u+side*(half+.087),-.122),.294,.244,base,top,f.a)
            f.box(u+side*(half-.03), 0, (top+base)/2, .06, .295, top-base, FRAME)
            reach = min(1.53, width/2-side*u-half-.12)
            f.box(u+side*(half+.04+reach/2), -.122, (top+base)/2, reach, .047, top-base-.19, GLASS)
            for x in (.074, reach+.006):
                f.box(u+side*(half+x), -.14, (top+base)/2, .061, .072, top-base-.14, FRAME)
            f.box(u+side*(half+.17), -.21, base+1.29, .042, .067, .82, 'Metal.Aluminium')
        f.box(u, -.05, base+.006, 2*half-.15, .52, .012, 'Stone.Granite')


def _colonnade(f, name, width, count, style, label='', start_post=True, label_u=0):
    """A24 的双排镀锌夹胶栏板、A25 朱红细片、A26 紫红格栅与窄开窗。"""
    bay = width/count
    left = -width/2
    # 沿四周逆时针排布。交点归下一跨，白栅两端单设连续高柱。
    for i in range(count):
        u = left+i*bay
        if i or start_post:
            nav.block(name+'砖柱',*f.xy(u),.82,.82,F,4.00,f.a)
            f.box(u, 0, 2.182, .82, .82, 3.636, BRICK)
            f.box(u, 0, F+.102, .82, .82, .204, 'Stone.Granite')
        f.opening(name+'柱间'+str(i+1), u+bay/2, 0, bay-.82, 3.84)
        f.box(u+bay/2, .62, 4.093, 1.46, .157, .062, LAMP)
    # 廊板统一按梯井分块。连续砖腰和楼上外栏的碰撞起面高于首层。
    nav.block(name+'二层外栏', *f.xy(0), width, .82, 4., 5.84 if style=='rail' else 8.73, f.a)
    # 梁带止于端柱侧面，避免相邻梁带和柱正面重面发黑。
    f.box(0, -.05, 4.65, width-.82, .72, 1.30, BRICK)
    f.box(0, 0, 9.236, width-.82, .81, 1.016, BRICK)
    f.box(0, -.423, 8.738, width-.82, .12, .103, 'Metal.Aluminium')
    if start_post:
        f.box(left, 0, 6.872, .82, .82, 5.744, BRICK)
    if style in ('red', 'wine'):
        n = round((width-.82)/(.213 if style=='red' else .192))
        for i in range(n):
            u = (i+.5-n/2)*(width-.82)/n
            f.box(u, -.294, 7.014, .071, .154, 3.438, SCARLET if style=='red' else MAROON)
        for z in (5.39, 8.61):
            f.box(0, -.169, z, width-.82, .119, .132, 'Red.Wine')
    elif style == 'slot':
        n = round(width/2.1)
        for j in range(n):
            w = (width-.82)/n
            u = left+.41+(j+.5)*w
            f.box(u, .15, 7.014, w, .076, 3.428, 'Glass.Window' if j%3 else 'Glass.Sky')
            f.box(u, .02, 7.67, w, .30, .09, FRAME)
            for s in (-1, 1):
                f.box(u+s*.445, .025, 7.014, .064, .29, 3.428, FRAME)
                f.box(u+s*(w+.955)/4, 0, 7.014, (w-.955)/2, .82, 3.428, BRICK)
    else:
        for i in range(count):
            u = left+(i+.5)*bay
            if i:
                f.box(u-bay/2, 0, 7.014, .82, .82, 3.428, BRICK)
            for j in range(5):
                f.box(u+(j-2)*(bay-.85)/5, -.18, 5.485, (bay-.85)/5-.023, .044, .524, 'Glass.Window')
            for j in range(6):
                f.box(u+(j-2.5)*(bay-.85)/5, -.211, 5.485, .052, .085, .604, FRAME)
            f.box(u, -.235, 5.792, bay-.8, .12, .078, FRAME)
    if label:
        f.sign(label, label_u, z=4.644, h=.876)
        f.b.tube((*f.xy(label_u+4.657,-.419),4.602),(*f.xy(label_u+4.657,-.498),4.602),.187,'Metal.Teal',14)
        for i in range(3):
            _sheet(f,label_u+5.82,-.447,4.487+i*.091,1.645-.167*i,.045,'Metal.Blue')
        f.box(0, -1.063, 4.015, width+.28, 1.42, .071, 'Metal.Aluminium')
        for j in range(2*count+1):
            f.box(left+j*bay/2, -1.011, 3.928, .065, 1.53, .105, 'Metal.Zinc')


def _screen(f, name, width, count):
    """通高细柱分段，砖柱和白色横腰带在细柱后方。"""
    pitch = width/count
    for i in range(count+1):
        u = -width/2+i*pitch
        f.solid(name+'边柱', u, 0, .82, .82, F, 8.632, BRICK)
        f.box(u, 0, 4.658, .84, .84, .34, WHITE)
        f.box(u, 0, 8.621, .94, .94, .106, 'Stone.Marble')
        if i:
            n = round((pitch-.78)/.397)
            for j in range(n):
                off = (j+.5)*(pitch-.78)/n
                f.box(u-.39-off, -.284, 4.352, .102, .166, 8.384, 'Metal.White')
    # z7_022 浅色横腰在竖栅外压边，留出看见斜梁的缝隙。
    for z,h,d,m in ((.329,.338,.379,SLATE),(4.554,.342,.484,WHITE),
                    (4.761,.072,.522,'Stone.Pearl'),(8.527,.196,.528,LIGHT)):
        f.box(0,-.249,z,width+.148,d,h,m)
    for z in (.248, 4.64, 8.413):
        f.box(0, -.134, z, width-.78, .152, .126, 'Metal.White')
    nav.block(name+'白色细柱', *f.xy(0, -.252), width-.78, .23, F, 8.544, f.a)
    f.box(0, 0, 9.189, width+.82, .778, 1.11, BRICK)


@lru_cache(None)
def _tables():
    """4366：一对连桌、八把弯背浅黄椅。沿 X 排长桌，边带、连架及脚套为深色。"""
    b=Mesh()
    for cx in (-.897,.897):
        b.box(cx,0,.732,1.783,.816,.045,'Metal.Black')
        b.box(cx,0,.759,1.776,.809,.022,BIRCH)
        b.box(cx,0,.663,1.708,.092,.102,FRAME)
        # 桌上的绿色小圆标与椅背共用色，不引入外部图像。
        b.flat(ring(cx+.58,.256,.071,12),.771,'Ref.Exit')
        for sign in (-1,1):
            x=cx+sign*.444
            b.box(x,0,.368,.066,.093,.692,'Metal.Black')
            b.box(x,0,.103,.064,1.474,.068,'Metal.Black')
            for side in (-1,1):
                b.box(x,side*.704,.253,.062,.064,.466,'Metal.Black')
                b.box(x,side*.704,.038,.08,.081,.069,FRAME)
                b.box(x,side*.704,.439,.428,.317,.052,'Metal.Black')
                b.box(x,side*.704,.475,.492,.431,.036,BIRCH)
                # 单板从座面微曲至靠背，收窄底端，边缘保留黑色托架。
                b.beam((x,side*.733,.376),(x,side*.925,.486),.065,.055,'Metal.Black')
                b.beam((x,side*.925,.486),(x,side*1.015,.843),.066,.053,'Metal.Black')
                b.loft([pt(p,.479) for p in rect(x,side*.883,.444,.032)],
                       [pt(p,.948) for p in rect(x,side*.992,.485,.035)],BIRCH)
    return b.data('食堂 · 连排曲背餐椅与浅木桌')


@lru_cache(None)
def _fixtures():
    """两排灯之间留给白色三叶扇，灯管横跨桌排，扇叶低于支管。"""
    b=Mesh()
    for x in (-1.61,1.61):
        for d in (-1,1):
            b.box(x,.529*d,-.405,.013,.013,.81,'Metal.Zinc')
            b.box(x+.047*d,0,-.876,.042,1.418,.038,'Light.Hall')
            b.box(x,.716*d,-.861,.166,.037,.083,'Metal.White')
        b.box(x,0,-.823,.175,1.496,.059,'Metal.White')
    for z,r,h in ((-.056,.087,.112),(-.461,.019,.76),(-.79,.065,.11),(-.86,.146,.083),
                  (-.914,.125,.034),(-.94,.083,.018)):
        b.cyl(0,0,z,r,h,'Metal.White' if z!=-.914 else 'Metal.Zinc',10)
    for i in range(3):
        a=2*pi*i/3
        blade=[(.093,-.029),(.61,-.079),(.746,-.076),(.763,.041),(.55,.079),(.093,.037)]
        b.prism([(u*cos(a)-v*sin(a),u*sin(a)+v*cos(a)) for u,v in blade],-.902,-.883,'Metal.White')
    return b.data('食堂 · 悬挂双管灯与吊扇')


@lru_cache(None)
def _wall_fan():
    b = Mesh()
    b.box(0, -.155, -.181, .085, .292, .107, 'Metal.Iron')
    b.tube((0, -.092, 0), (0, -.38, 0), .099, 'Metal.Iron', 10)
    for j in range(4):
        a = j*pi/2
        b.tube((0, -.306, 0), (.313*cos(a), -.306, .313*sin(a)), .026, SLATE, 5, .071)
    for j in range(20):
        a, c = j*pi/10, (j+1)*pi/10
        rim = (.39*cos(a), -.38, .39*sin(a))
        b.tube(rim, (.39*cos(c), -.38, .39*sin(c)), .013, 'Metal.Iron', 4)
        b.tube((0, -.43, 0), rim, .006, FRAME, 4)
    return b.data('食堂 · 柱装壁扇')


@lru_cache(None)
def _post(height):
    # 白漆方柱、瓷砖柱脚、蓝绿公益画和消防按钮。画面只按色块概括。
    b=Mesh()
    b.box(0,0,height/2,.566,.566,height,CEILING)
    b.box(0,0,.092,.588,.588,.184,SLATE)
    b.box(0,0,height-.198,.707,.707,.396,WHITE)
    for a in (0,EAST,NORTH,WEST):
        f=_Face(b,0,0,a)
        _sheet(f,0,-.285,1.251,.565,.895,'Ref.Poster')
        _sheet(f,0,-.287,2.071,.565,.11,'Ref.Exit')
        _sheet(f,0,-.287,1.254,.565,.138,'Metal.Teal')
        for i in range(7):
            x=(i-3)*.065
            _sheet(f,x,-.289,1.335,.053,.083+.041*(i%3),'Stone.Marble')
        for i in (-1,0,1):
            _sheet(f,.042*i,-.289,1.592,.012,.296-.025*i,'Sign.Navy')
        _sheet(f,0,-.288,1.251,.565,.035,FRAME)
    b.box(0,.308,1.078,.123,.064,.129,SCARLET)
    b.box(0,.346,1.079,.072,.024,.049,WHITE)
    return b.data('食堂 · 白瓷方柱与蓝绿宣传画')


def _seats(name, base, xs, ys, angle=0):
    for x in xs:
        for y in ys:
            place(_tables(),name+'餐桌',x,y,base+.004,angle)
            nav.block(name+'餐桌椅',x,y,3.578,2.088,base,base+.952,angle)


def _dining(b, name, xs, ys, ceiling, columns=(), lamps=None, base=F):
    for x in xs:
        angle=EAST if name.startswith('北苑') and x>-174 else 0
        _seats(name,base,(x,),ys,angle)
    if lamps is None:
        lamps=[(x,y) for i,x in enumerate(xs) for j,y in enumerate(ys) if i%2==j%2]
    for x,y in lamps:
        place(_fixtures(),name+'吊扇灯具',x,y,ceiling)
        nav.info.setdefault('hallLights',[]).extend(nav.xyz((x+u,y,ceiling-.876)) for u in (-1.61,1.61))
    for i,(x,y) in enumerate(columns):
        place(_post(round(ceiling-base,4)),name+'白柱',x,y,base)
        nav.block(name+'白柱',x,y,.59,.596,base,ceiling)
        if i%3==0:
            place(_wall_fan(),name+'柱扇',x,y-.276,ceiling-.994)


@lru_cache(None)
def _fire_pipe():
    """标准四米管段。主管在梁底，支管在梁间，吊卡与缩口钢箍独立。"""
    b=Mesh()
    b.tube((-2,0,-.496),(2,0,-.496),.063,SCARLET,9)
    b.tube((-2,1.126,-.351),(2,1.126,-.351),.019,MAROON,6)
    for x in (-1.37,1.37):
        b.tube((x-.038,0,-.496),(x+.038,0,-.496),.078,MAROON,8)
        b.box(x,0,-.244,.034,.031,.488,MAROON)
        b.box(x,1.126,-.172,.024,.024,.344,SCARLET)
        b.box(x,1.126,-.015,.112,.074,.03,FRAME)
    b.box(0,1.126,-.429,.042,.044,.17,SCARLET)
    b.box(0,1.126,-.53,.078,.076,.032,'Metal.Aluminium')
    return b.data('食堂 · 消防明管吊卡与喷头')


def _pipes(b, x0, y0, x1, y1, z, xs, ys, rise):
    # 两端先上翻入顶板，不让水平管插进堂口字面或穿过外窗。
    x0+=.68
    x1-=.68
    n=round((x1-x0)/4)
    d=(x1-x0)/n
    for y in ys:
        b.box((x0+x1)/2,y,z-.189,x1-x0+1.36,.401,.378,CEILING)
        for x in (x0,x1):
            for yy,h,r in ((y+.437,.496,.063),(y+1.563,.351,.019)):
                b.cyl(x,yy,z-h/2,r,h,SCARLET,8)
                b.cyl(x,yy,z-h+.046,r*1.22,.087,MAROON,8)
        for i in range(n):
            for height in (z,z+rise):
                place(_fire_pipe(),'食堂 · 红色消防主管',x0+(i+.5)*d,y+.437,height,0,(d/4,1,1))
    for x in xs:
        b.box(x,(y0+y1)/2,z-.182,.424,y1-y0,.364,CEILING)
        b.tube((x+.46,y0+.21,z-.496),(x+.46,y1-.21,z-.496),.062,SCARLET,9)
        for y in (y0+.21,y1-.21):
            b.cyl(x+.46,y,z-.248,.062,.496,SCARLET,8)
        for y in ys:
            q=x+.46
            b.tube((q,y+.316,z-.496),(q,y+.558,z-.496),.075,MAROON,8)
            b.box(q,y+.437,z-.232,.038,.038,.464,MAROON)
            b.tube((q,y+1.563,z-.496),(q,y+1.563,z-.351),.025,SCARLET,6)


def _steel_bowl(b,x,y,z,r=.14):
    # 薄壁翻口碗，叠放时能看清最上层开口。
    def section(k,h):
        return [pt(p,z+r*h) for p in ring(x,y,r*k,12)]
    foot=section(.57,0)
    lip=section(1,.637)
    inside=section(.934,.637)
    base=section(.53,.086)
    b.loft(foot,lip,STEEL,False)
    b.loft(lip,inside,'Metal.Aluminium',False)
    b.loft(inside,base,STEEL,False)
    b.patch(base,STEEL)
    b.patch(foot[::-1],STEEL)


def _warmer(b,u,i):
    """不锈钢保温水槽。双排六盆共用一只柜体，折边、内壁和菜面分别放样。"""
    b.box(u,.538,.451,1.216,1.024,.856,STEEL)
    b.box(u,.551,.878,1.226,1.034,.088,'Metal.Zinc')
    b.box(u,.58,.967,1.19,.879,.052,STEEL)
    b.box(u,.129,.987,1.186,.026,.042,SCARLET)
    colors=('Leaf.Olive','Clay.Trim','Door.Vermilion','Stone.Gold','Wall.Honey','Leaf.Moss')
    for row in range(2):
        for col in range(3):
            x,y=u+(col-1)*.386,.367+row*.415
            def rim(a,c,h):
                k=.038
                return [(x+dx,y+dy,h) for dx,dy in
                        ((-a+k,-c),(a-k,-c),(a,-c+k),(a,c-k),
                         (a-k,c),(-a+k,c),(-a,c-k),(-a,-c+k))]
            outer=rim(.188,.202,.994)
            rolled=rim(.18,.195,1.036)
            inner=rim(.158,.173,1.034)
            bottom=rim(.145,.162,.999)
            b.loft(outer,rolled,STEEL,False)
            b.loft(rolled,inner,'Metal.Aluminium',False)
            b.loft(inner,bottom,STEEL,False)
            k=(i+3*row+col)%6
            b.patch(bottom,colors[k])
            for j in range(3):
                t=2*pi*(j/3+k*.071)
                b.flat(ring(x+.082*cos(t),y+.093*sin(t),.046-.006*j,5,t),1.004,
                       ('Stone.Gold','Leaf.Olive','Clay.Trim')[(j+k)%3])
    # 传菜口前缘电子秤与立杆读卡机，屏框向外，留出中间递餐净宽。
    b.box(u-.21,-.246,.985,.487,.385,.059,FRAME)
    b.box(u-.21,-.243,1.029,.452,.346,.036,STEEL)
    b.box(u-.21,-.444,.985,.224,.015,.037,'Ref.Exit')
    b.box(u-.502,-.117,1.246,.039,.061,.583,'Metal.Black')
    b.box(u-.437,-.165,1.434,.264,.109,.212,'Metal.Black')
    b.box(u-.437,-.225,1.461,.212,.016,.093,'Glass.Curtain')
    b.box(u-.437,-.237,1.464,.141,.009,.033,'Ref.Header')
    b.box(u-.437,-.222,1.376,.164,.009,.022,'Ref.Exit')
    for x in (u-.31,u+.31):
        b.tube((x,-.164,.741),(x,-.224,.741),.053,'Metal.Black',8)
        b.box(x,-.232,.759,.009,.021,.039,WHITE)
    if i%2:
        b.tube((u+.285,.466,1.03),(u+.417,.951,1.211),.014,STEEL,6)
        b.cyl(u+.285,.466,1.049,.063,.034,STEEL,9,.082)
    else:
        for j in range(3):
            _steel_bowl(b,u+.31,-.221,.957+j*.032,.146)


@lru_cache(None)
def _utensils():
    """V02 门旁的蓝底白字牌、绿周转筐和两层不锈钢碗叠。"""
    b=Mesh()
    for x in (-1.105,1.105):
        for y in (-.303,.303):
            b.box(x,y,.453,.055,.055,.906,STEEL)
            b.box(x,y,.037,.074,.074,.074,FRAME)
    for z in (.182,.897):
        b.box(0,0,z,2.33,.697,.052,STEEL)
    b.box(0,-.339,.738,2.33,.061,.259,'Sign.Navy')
    for x in (-.768,0,.768):
        b.box(x,0,.936,.641,.506,.026,'Ref.Exit')
        b.loft([pt(p,.928) for p in rect(x,0,.641,.506)],
               [pt(p,1.19) for p in rect(x,0,.713,.582)],'Ref.Exit',False)
        for s in (-1,1):
            b.box(x,s*.291,1.185,.739,.029,.059,'Ref.Lime')
            b.box(x+s*.355,0,1.185,.031,.584,.059,'Ref.Lime')
        for k in range(-4,5):
            b.box(x+k*.068,-.279,1.057,.021,.027,.146,'Lotus.Green')
        for side in (-1,1):
            for j in range(5):
                _steel_bowl(b,x+.158*side,0,.949+.047*j,.142)
    for x in (-.867,-.58,-.293,0,.293,.58,.867):
        for j in range(4):
            _steel_bowl(b,x,-.073,.209+.061*j,.127)
    return b.data('食堂 · 洁净餐具不锈钢架与绿筐')


# 门旁储存架、取用位置与同层入口轴线。东南两苑互为镜像，北苑靠西侧梯厅。
RACKS={
    '东苑':(90.24,249.9,WEST,246),
    '南苑':(171.86,85.04,EAST,80.3),
    '北苑':(-172.54,523.4,EAST,521.19),
}


def _rack(b,name,title,base):
    x,y,a,axis=RACKS[name]
    f=_Face(b,x,y,a)
    place(_utensils(),title+'洁净餐具架',x,y,base,a)
    f.sign('洁净餐具存放处',0,base+.74,1.981,.191,WHITE,-.389)
    nav.block(title+'洁净餐具架',x,y,2.35,.814,base,base+1.29,a)
    take=f.xy(0,-1.03)
    route={title+'门厅取餐具':[(take[0],axis),take]}
    if base==F:
        nav.routes(route)
    else:
        nav.upper_routes(route,base)
    return nav.xyz((*take,base))


@lru_cache(None)
def _counter():
    """4366 八联堂口，X 横向，Y 正向进后厨。上部是真玻璃，下部八个开放取餐槽。"""
    b=Mesh()
    w=10.4
    b.box(0,.153,.448,w,.597,.896,STEEL)
    b.box(0,.104,.071,w,.752,.142,SLATE)
    b.box(0,.042,.917,w,1.026,.077,STEEL)
    b.box(0,-.469,.918,w,.054,.089,FRAME)
    for z in (.201,.842):
        b.box(0,-.152,z,w,.034,.019,SCARLET)
    for j in range(-3,4):
        b.box(1.254*j,-.148,.495,.015,.028,.613,FRAME)
    # 4366 白楣红字，两道绿包边，端部弧形色带和深青圆标。
    b.box(0,.012,2.818,w,.342,.866,CEILING)
    b.box(0,-.166,3.214,w,.044,.099,'Ref.Exit')
    b.box(0,-.171,2.414,w,.056,.101,'Ref.Lime')
    b.box(0,.012,2.327,w,.177,.084,FRAME)
    b.box(0,.011,1.536,w,.124,.074,FRAME)
    b.box(0,.018,2.047,w,.104,.051,FRAME)
    for x in (-4.615,.586):
        b.tube((x,-.157,2.813),(x,-.183,2.813),.226,'Sign.Navy',20)
        b.tube((x,-.184,2.813),(x,-.191,2.813),.141,'Ref.Exit',16)
        for side in (-1,1):
            b.beam((x,-.205,2.728),(x+side*.091,-.205,2.854),.018,.081,WHITE)
        b.patch([(x-.563,-.189,3.101),(x+.533,-.189,3.161),
                 (x+.533,-.189,3.206),(x-.563,-.189,3.206)],'Ref.Lime')
    for i in range(9):
        x=(i-4)*1.254
        b.box(x,0,1.654,.056,.139,1.453,FRAME)
        if i==8:
            continue
        u=x+.627
        b.box(u,.017,1.921,1.204,.032,.759,GLASS)
        _warmer(b,u,i)
        if i%2==0:
            b.box(u,-.026,1.759,.692,.031,.327,'Metal.Teal')
            b.box(u,-.047,1.759,.662,.017,.299,WHITE)
            b.tube((u-.204,-.056,1.755),(u-.204,-.062,1.755),.102,'Stone.Pearl',12)
            for j in range(5):
                a=2*pi*j/5
                x0,z=u-.204+.048*cos(a),1.755+.04*sin(a)
                b.tube((x0,-.062,z),(x0,-.068,z),.034,('Leaf.Olive','Clay.Trim','Gold.Star','Tile.Ridge','Leaf.Moss')[j],6)
            for j in range(4):
                b.box(u+.108,-.061,1.683+.052*j,.303-.022*j,.01,.015,SCARLET if j==3 else FRAME)
        b.flat(rect(x,-1.956,.037,2.703),.009,'Gold.Bronze')
    # 白柱切分大跨，末端贴合封墙，不给顾客留下穿入后厨的空隙。
    for u in (-5.109,5.109):
        b.box(u,.039,1.669,.182,.553,3.338,CEILING)
        b.box(u,.039,.113,.182,.567,.226,SLATE)
    b.box(0,2.838,.446,10.359,.756,.892,'Metal.Zinc')
    b.box(0,2.816,.922,10.384,.857,.072,'Metal.Aluminium')
    for i in range(-4,5):
        u=i*1.118
        b.box(u,2.433,.477,1.085,.086,.738,'Metal.Aluminium')
        b.box(u,2.374,.72,.391,.058,.039,FRAME)
        if i%2==0:
            for z in (1.004,1.079,1.154):
                b.cyl(u,2.756,z,.139,.083,'Stone.Marble',10,.168)
    b.box(0,2.87,2.432,w,1.114,.347,'Metal.Zinc')
    b.box(0,2.308,2.34,w,.05,.091,'Metal.Aluminium')
    for u in (-3.77,-1.25,1.25,3.77):
        b.box(u,1.469,2.939,1.424,.101,.059,'Light.Hall')
        for side in (-1,1):
            b.box(u+side*.511,1.469,3.152,.015,.015,.401,'Metal.White')
    return b.data('食堂 · 八联取餐窗与称重保温台')


def _serve(b, name, x, y0, y1, a, rear, ceiling, n, base, rack):
    """内墙连续堂口。实墙与两道端墙围出独立备餐带，侧门落在整排端墙外。"""
    # 南苑档口朝 +Y，东苑档口朝 -Y。两排都沿 X 展开。
    if a in (0,NORTH):
        f=_Face(b,(y0+y1)/2,x,a)
    else:
        f=_Face(b,x,(y0+y1)/2,a)
    width=y1-y0
    pitch=width/n
    depth=abs(rear-x)
    # 南苑两层后厨共用完整南墙，见 nanyuan_hall._southern_wall。
    if a!=NORTH:
        f.solid(name+'后厨实墙',0,depth,width,.342,base,ceiling,BRICK)
        f.box(0,depth-.184,(base+ceiling)/2,width,.042,ceiling-base,CEILING)
        f.box(0,depth+.176,base+.35,width,.04,.7,SLATE)
    for side in (-1,1):
        if a==0 and side==-1 and base==U: continue  # 东苑西端由通高玻璃墙封闭
        f.solid(name+'备餐端墙',side*(width/2-.115),depth/2-.076,.23,depth+.406,base,ceiling,CEILING)
    f.box(0,.10,(ceiling+base+3.247)/2,width,.524,ceiling-base-3.247,CEILING)
    f.box(0,1.71,base+3.353,width,3.29,.073,CEILING)
    f.box(0,-.212,base+3.322,width,.141,.083,'Metal.Zinc')
    f.box(0,-.278,base+3.396,width,.202,.047,SLATE)
    # 一整排共用碰撞面，前缘与台面外边平齐。内侧两条操作台分别登记。
    nav.block(name+'取餐台',*f.xy(0,.289),width,1.574,base,ceiling,a)
    nav.block(name+'备餐台',*f.xy(0,2.816),width,.86,base,base+.958,a)
    slogans=('规范管理','服务至上','安全第一','规范管理','服务至上','安全第一')
    for i in range(n):
        u=(i+.5-n/2)*pitch
        place(_counter(),name+'取餐台',*f.xy(u),base,a,(pitch/10.4,1,1))
        for j in range(2):
            txt=slogans[(2*i+j)%len(slogans)]
            lettering(txt,*f.xy(u+(-.205+j*.5)*pitch,-.183),base+2.822,
                      pitch*.327,.512,.048,SCARLET,spacing=2.23,angle=a)
    nav.info.setdefault('refectories' if base==F else 'upperRefectories',[]).append({
        'name':name,'counter':[nav.xyz((*f.xy(u,-.496),base)) for u in (-width/2,width/2)],
        'windows':8*n,'basins':48*n,'scales':8*n,'utensils':rack,
        'prepDepth':nav.metric(depth),'floor':nav.metric(base),
        'queue':nav.xyz((*f.xy(0,-1.85),base))})
    if a in (0,NORTH):
        row=nav.info['refectories' if base==F else 'upperRefectories'][-1]
        row['facing']='north' if a==NORTH else 'south'
        row['normal']=[0,0,-1 if a==NORTH else 1]  # Blender +Y 朝北，GLB 和网页 -Z 朝北
        row['rearWall']=nav.xyz((*f.xy(0,depth),base))


def _dining_floors(b, name, second, ceiling, serving, pipe_area, cx, cy, xs, ys, lamps, upper_rows, upper_serving=None):
    """Ref.Porcelain 楼板直接出砖缝，梯顶与堂口之间留出无餐桌的迎宾区。"""
    shell=Mesh()
    _pipes(shell,*pipe_area,ceiling,cx,cy,second-F)
    fabric=shell.data(name+' · 消防梁管')
    columns=[(x,y) for x in cx for y in cy]
    for base,title in ((F,name),(second,name+'二层')):
        height=ceiling+(base-F)
        place(fabric,title+'消防梁管',0,0,base-F)
        rack=_rack(b,name,title,base)
        sx,lo,hi,side,back,bays=upper_serving if base==second and upper_serving else serving
        _serve(b,title,sx,lo,hi,side,back,height,bays,base,rack)
        # 图16：二层独立排桌，跨过原玻璃线，保留柱网、灯具及取餐动线。
        _dining(b,title,xs if base==F else (),ys,height,columns,lamps,base)
        if base==second:
            for row in upper_rows:
                _seats(title,base,*row)


def _bed(b, name, x, y, w, d, seed):
    b.box(x, y, F+.144, w, d, .288, SLATE)
    b.box(x, y, F+.33, w+.11, d+.11, .112, 'Stone.Marble')
    b.box(x, y, F+.4, w-.24, d-.24, .055, 'Grass.Shade')
    nav.block(name+'树池', x, y, w+.11, d+.11, F, F+.54)
    tree(x, y, F+.418, 1.08, seed, basin=False)
    for i in (-1, 1):
        place(bush('Leaf.Olive', True), name+'花灌木', x+i*(w/2-.59), y, F+.414, i*.73)


def _soffit(b, x, y, z, w, d):
    for dz, dw, h, m in ((-.322, -.71, .405, WHITE), (-.137, 0, .094, 'Metal.Aluminium'),
                         (-.078, -.02, .052, 'Red.Wine')):
        b.box(x, y, z+dz, w+dw, d+dw, h, m)


def _vent(b, x, y, z, w=1.13):
    b.box(x, y, z+.13, w, w, 1.19, LIGHT)
    b.box(x, y, z+.84, w-.1, w-.1, .23, FRAME)
    for s in (-1, 1):
        for t in (-1, 1):
            b.box(x+s*(w/2-.051), y+t*(w/2-.051), z+.837, .10, .10, .248, WHITE)
    b.box(x, y, z+.997, w+.21, w+.21, .094, 'Stone.Pearl')


def _lights(f, width, count, bottom=5.16, height=3.49):
    # 上层实窗后退，窄窗和遮阳片前另留 2.7m 外廊。
    bay = width/count
    for i in range(count):
        u = (i+.5-count/2)*bay
        f.box(u, -.014, bottom+height/2, bay-.55, .102, height,
              ('Glass.Span', 'Glass.Window', 'Glass.Recess')[i%3])
        for j in range(5):
            f.box(u+(j-2)*(bay-.59)/4, -.116, bottom+height/2, .061, .126, height, FRAME)
        for z in (bottom, bottom+height*.74, bottom+height):
            f.box(u, -.13, z, bay-.5, .163, .068, FRAME)
        f.box(u, -.115, bottom-.074, bay-.37, .308, .147, LIGHT)


def _south_roof(b):
    """U28 的南侧平屋面与两列机电，北部重檐及西梯低檐见 nanyuan。"""
    b.box(185.3,66.531,9.802,44.187,39.578,.451,'Tile.Grey')
    b.box(185.3,66.535,10.043,44.395,39.645,.117,'Wall.Light')
    # 南部平屋面有错落的女儿墙、检修罩和排烟风管。
    b.box(185.3,66.432,10.128,43.771,38.877,.112,'Stone.Pearl')
    for sx in (-1,1):
        length=11.5 if sx<0 else 39.239
        b.box(185.3+sx*21.398,47.008+length/2,10.507,.326,length,.84,'Wall.Sand')
        b.box(185.3+sx*21.398,47.008+length/2,10.954,.437,length+.065,.093,'Tile.Grey')
        b.box(185.3+(5 if sx>0 else 0),66.613+sx*19.323,10.511,42.775-(10 if sx>0 else 0),.31,.818,'Wall.Sand')
        b.box(185.3+(5 if sx>0 else 0),66.613+sx*19.323,10.943,42.892-(10 if sx>0 else 0),.411,.092,'Tile.Grey')
        for j in range(3):
            y=53.064+j*3.647
            b.box(185.33+sx*8.42,y,10.576,3.427,2.011,.829,'Metal.Zinc')
            b.box(185.33+sx*8.42,y,11.007,3.55,2.033,.083,'Metal.Aluminium')
            for i in (-1,1):
                b.cyl(185.33+sx*8.42+i*.893,y,11.057,.622,.077,'HVAC.Fan',16)
                for k in range(9):
                    b.box(185.33+sx*8.42+i*.893+(k-4)*.134,y,11.106,.027,1.088,.02,'Metal.Zinc')
        b.box(185.33+sx*6.3,62.371,10.423,.51,20.884,.523,'Metal.Aluminium')
        for k in range(10):
            b.box(185.33+sx*6.3,53.27+k*1.98,10.463,.597,.045,.595,'Metal.Zinc')
    for j in range(8):
        b.box(185.3,51.45+j*4.27,10.188,42.47,.03,.009,'Stone.Granite')


def _south():
    group('17 南苑食堂 · 西窗北栅与双重檐')
    b=Mesh()
    # 首层保留玻璃门廊，二层敞开至外柱网。
    holes=(_stair(b,'南苑西',167.71,70.1,WEST),_stair(b,'南苑北',186,107.59,0))
    _paving(b,'南苑',157.16,41.5,212.76,118.6,holes)
    _slab(b,'南苑通廊和餐厅',(163.41,46.93,207.19,111.87),holes,.019,F)
    _slab(b,'南苑二层通廊和餐厅',(164.1,47.6,206.5,111.2),holes,4.25,U)
    import nanyuan, nanyuan_hall
    nanyuan.build()
    nanyuan_hall.build()
    # C05/C09，吊顶与退台使用同一通光口，厅内保留原梁管与灯具。
    nanyuan.rim(b,164.1,47.6,206.5,111.2,8.73,9.67,CEILING)
    # 两层同向。南侧 5×8 联取餐窗口，北面排队。西梯顶和柜台间保留 56.45 横向通道。
    rows=(58.68,61.88,65.25,68.42,71.76,75.06,78.35,82.18,85.18,87.98,90.78,93.54,96.68,100.30)
    inner=(175.1,178.7,185.3,188.9,193.65)
    _dining_floors(b,'南苑',U,4.25,
        nanyuan_hall.SERVING,(171.22,52.90,199.34,104.05),
        (177.01,181.2,191.31),(55.41,63.58,73.39,83.68,95.04),
        inner,rows,
        [(x,55.02+5.11*i) for x in (173.62,180.75,188.16,196.23) for i in range(10)],
        upper_rows=(
            (inner,rows),
            ((167.55,),rows[4:]),
            ((171.35,),rows[4:7]+rows[9:]),
            ((167.55,171.35,175.1,178.7),(104.45,108.1)),
            ((199.5,),rows[1:6]+rows[8:13]),
        ))
    # 南苑双层满铺，西、北梯外净空。绿化只落在南面室外步道旁。
    for j,x in enumerate((167.,172.3,185.93,191.2,196.5,201.8,207.1)):
        _bed(b,'南苑南缘',x,42.89,4.04,1.987,j)
    b.link('南苑 · 台基与双层餐厅')
    b=Mesh()
    _south_roof(b)
    b.link('南苑 · 南侧设备平屋面')
    nav.teleport('南苑食堂',(149.128,80.3,0),(164.1,80.3,4.4))
    nav.teleport('南苑西门竖窗',(148.65,99.36,0),(164.1,99.23,6.41))
    nav.teleport('南苑北门格栅',(179.51,132.62,0),(176.46,111.2,6.42))


def _east_roof(b):
    # C030 南半双坡檐，中间高窗带，北半低围檐。北西角井最高。
    x,y=78.5,249.15
    _soffit(b,x,y,10.78,40.62,27.73)
    hip(b,x,y,10.78,40.62,27.73,1.19,inset=4.35,ribs=.213,well=True)
    for a,c,d,w,n in ((0,x,y-9.51,31.9,9),(NORTH,x,y+9.51,31.9,9),
                      (EAST,x+15.95,y,19.02,6),(WEST,x-15.95,y,19.02,6)):
        f=_Face(b,c,d,a)
        for j in range(n):
            u=w*((j+.5)/n-.5)
            f.box(u,0,12.47,w/n,.135,1.19,'Glass.Study')
            f.box(u-w/n/2,-.031,12.47,.33,.39,1.19,LIGHT)
            for k in (-1,0,1):
                f.box(u+k*w/n/4,-.089,12.47,.045,.058,1.11,FRAME)
    _soffit(b,x,y,13.46,34.21,21.4)
    hip(b,x,y,13.46,34.21,21.4,1.82,ribs=.201)
    _soffit(b,x,281.47,10.76,40.56,37.39)
    hip(b,x,281.47,10.76,40.56,37.39,1.12,inset=3.45,well=True,ribs=.207)
    b.box(x,281.47,10.84,33.59,30.46,.089,'Stone.Pearl')
    for s in (-1,1):
        b.box(x+s*16.83,281.47,11.34,.16,30.5,1.045,BRICK)
        b.box(x,281.47+s*15.25,11.34,33.76,.16,1.045,BRICK)
    for i in range(1,8):
        b.box(x+(i-4)*4.2,281.47,10.887,.032,30.15,.008,'Paving.Joint')
    for x,y,w,d,h in ((64.92,293.3,5.4,4.36,3.27),(78.5,292.93,4.44,3.34,2.09),
                      (91.19,276.3,3.68,3.45,1.94)):
        for s in (-1,1):
            b.box(x+s*(w-.24)/2,y,10.88+h/2,.24,d,h,BRICK)
            b.box(x,y+s*(d-.24)/2,10.88+h/2,w-.48,.24,h,BRICK)
            b.box(x+s*(w-.24)/2,y,10.89+h,.39,d+.13,.12,LIGHT)
            b.box(x,y+s*(d-.24)/2,10.89+h,w-.63,.39,.12,LIGHT)


def _east():
    group('17 东苑食堂 · 双屋面、东西廊与室外南梯')
    b = Mesh()
    import dongyuan
    holes=(_stair(b,'东苑东',94.38,256.7,EAST),dongyuan.outside_stair(b))
    # 敞梯南移至楼板外沿，首层台基退让，二层西廊直抵平台。广场由 terrain 连铺。
    _slab(b,'东苑大厅',(58.15,235.15,98.85,300.85),holes,.019,F)
    _slab(b,'东苑二层通廊和餐厅',(59,236,98,300),holes,4.25,U)
    dongyuan.build()
    _colonnade(_Face(b,82.25,236),'东苑南廊',31.5,4,'wine')
    _colonnade(_Face(b,98,246,EAST),'东苑侧门',20,3,'slot')
    _screen(_Face(b,98,263,EAST),'东苑东楼梯',14,2)
    _colonnade(_Face(b,59,246,WEST),'东苑临湖廊',20,4,'rail')
    _screen(_Face(b,59,261.675,WEST),'东苑西中段',11.35,2)
    b.box(78.5,268,9.222,39,64,.984,CEILING)
    b.box(78.5,268,10.137,39,64,.882,BRICK)
    # 入口两侧不锈钢导向设施分置，留出主门轴线。
    for y in (286.58,299.18):
        f = _Face(b,99.64,y,EAST)
        f.solid('东苑导向栏座',0,0,.39,1.29,F-.118,1.068,'Metal.Zinc')
        f.box(0,0,1.085,.41,1.32,.079,FRAME)
        f.box(0,-.39,1.134,.216,.366,.037,'Glass.Curtain')
    dongyuan.dining(b)
    b.link('东苑 · 西南直梯与临湖廊、两层朝南取餐台及就餐区')
    b = Mesh()
    _east_roof(b)
    b.link('东苑 · 南段双重檐和北段围瓦设备井')
    nav.teleport('东苑食堂',(119,281,0),(98,281,4.66))
    nav.teleport('东苑一楼沿街铺面',(101.82,288.42,0),(94.68,288.42,1.72))
    nav.teleport('东苑二楼西侧玻璃墙',(61.21,263.46,U),(65.3,269.85,6.45))


# D/007、035、075。首层另建，2F 与 15–16F 浅石，3–14F 橙砖。
HBASE, STOREY = 3.78, 3.035


def _sheet(f, x, y, z, w, h, m):
    a, b = f.xy(x-w/2,y), f.xy(x+w/2,y)
    f.b.patch([pt(a,z),pt(b,z),pt(b,z+h),pt(a,z+h)],m)


def _glazed(f, x, w, lo, hi, tint, n=2):
    """玻璃设在结构外 7 cm，四周的抹灰窗洞深 21 cm。"""
    _sheet(f,x,.21,lo,w,hi-lo,tint)
    for j in range(n+1):
        u = x+(j/n-.5)*(w-.057)
        _sheet(f,u,.175,lo,.055,hi-lo,FRAME)
    for h in (.033,hi-lo-.033,(hi-lo)*.695):
        _sheet(f,x,.159,lo+h-.03,w,.06,FRAME)


def _residential_windows(f, x, span, wall, tint, narrow=False):
    # 水平窗台、独立砖壁与内凹的分格玻璃。窄窗向背阳侧集中。
    width = .65 if narrow else (span-.954)/2
    gap = .37
    jamb = (span-2*width-gap)/2
    f.box(x,.151,.378,span,.302,.756,wall)
    f.box(x,.151,2.8955,span,.302,.279,wall)
    f.box(x,.15,1.756,gap,.30,2,wall)
    for s in (-1,1):
        f.box(x+s*(span-jamb)/2,.153,1.756,jamb,.306,2,wall)
        u = x+s*(width+gap)/2
        _glazed(f,u,width,.756,2.756,tint,1 if narrow else 2)
        f.box(u,.074,.751,width+.054,.263,.059,SLATE)
        if not narrow:
            _sheet(f,u,.083,.947,width,.054,FRAME)
    if not narrow:
        f.box(x,-.061,STOREY/2,.127,.166,STOREY,wall)


def _balcony(f, x, w, tint):
    """转角深窗及挑出阳台。外框、分段压条和横杆有实际厚度，内层窗梃为窄面。"""
    f.box(x,-.414,.118,w,1.394,.236,SLATE)
    f.box(x,-.409,STOREY-.056,w,1.392,.112,FRAME)
    _glazed(f,x,w,.236,STOREY-.112,tint,3)
    for s in (-1,1):
        u = x+s*(w/2-.055)
        f.box(u,-.412,STOREY/2,.11,1.363,STOREY,FRAME)
        f.box(u,-1.107,STOREY/2,.077,.073,STOREY,'Metal.Zinc')
        f.box(x+s*w/6,-1.045,1.62,.053,.068,2.753,FRAME)
    for z in (.336,1.18,2.391):
        f.box(x,-1.076,z,w,.074,.064,FRAME)
    for i in range(1,12):
        _sheet(f,x+(i/12-.5)*w,-1.082,.364,.028,.796,'Metal.Zinc')


def _bay(f,u,h,tint):
    # 转角玻璃伸出砖墙，深灰百叶带落在同一竖轴。
    f.box(u,-.33,h/2,2.52,1.17,h,FRAME)
    f.box(u,-.35,(h+.51)/2,2.54,1.21,h-.79,tint)
    for k in (-1.22,-.42,.42,1.22):
        f.box(u+k,-.97,(h+.51)/2,.06,.06,h-.79,FRAME)
    for z in (.65,1.14,h-.14):
        f.box(u,-.38,z,2.61,1.28,.087,FRAME)
    for k in range(5):
        f.box(u,-.936,.08+k*.118,2.47,.084,.049,SLATE)


@lru_cache(None)
def _storey(pale, phase):
    b = Mesh()
    wall = LIGHT if pale else BRICK
    b.box(0,.53,STOREY/2,32.28,12.26,STOREY,wall)
    tints = ('Glass.Span','Glass.Window','Glass.Recess','Glass.Window','Glass.Span','Glass.Window')
    f = _Face(b,0,-6.94)
    for s in (-1,1):
        for u in (4.55,14.45):
            _bay(f,s*u,STOREY,('Glass.Sky','Glass.Window')[phase])
            f.box(s*u,.79,STOREY/2,2.52,1.12,STOREY,wall)
        f.box(s*16.065,.66,STOREY/2,.71,1.38,STOREY,wall)
    # 开放阳台后退 1.3 m，保留外侧砖框，窗门在栏杆后。
    for u,w in ((-9.5,7.38),(0,6.58),(9.5,7.38)):
        f.box(u,.61,.14,w,1.48,.28,wall)
        f.box(u,.62,STOREY-.061,w,1.47,.122,wall)
        for x in (u-w/2+.16,u,u+w/2-.16):
            f.box(x,.611,1.60,.32,1.46,2.67,wall)
        for s in (-1,1):
            x=u+s*(w/4-.08)
            f.box(x,1.265,1.53,2.14,.095,2.51,'Glass.Span')
            f.box(x,1.19,1.53,.063,.073,2.51,FRAME)
            f.box(x,.068,1.27,w/2-.48,.065,.072,FRAME)
            for k in range(-7,8):
                _sheet(f,x+k*(w/2-.48)/16,.066,.28,.032,.97,FRAME)
    # 北背面及山墙沿用原有阳台和楼梯排窗。
    f = _Face(b,0,6.94,NORTH)
    for i in range(5):
        u=(i-2)*7.10
        if i==2:
            _residential_windows(f,u,2.50,wall,'Glass.Window',True)
            f.box(0,-.063,STOREY/2,.199,.191,STOREY,LIGHT)
        else:
            _balcony(f,u,2.5,tints[(i+phase)%6])
        if i<4:
            _residential_windows(f,u+3.55,4.60,wall,tints[(5-i+phase)%6])
    for s in (-1,1):
        f.box(s*15.935,.15,STOREY/2,.97,.30,STOREY,wall)
        f.box(s*15.59,-.078,STOREY/2,.19,.183,STOREY,wall)
    for side in (-1,1):
        f = _Face(b,16.42*side,0,EAST*side)
        _residential_windows(f,-3.32*side,6.78,wall,tints[phase],True)
        for u in (1.30,5.23):
            _balcony(f,u*side,2.46,tints[(phase+side)%6])
        for u,w in ((3.265,1.47),(6.57,.22)):
            f.box(u*side,.152,STOREY/2,w,.304,STOREY,wall)
    return b.data('周转房 · '+('米白石层' if pale else '橙砖标准层')+str(phase))


@lru_cache(None)
def _house_cap():
    b = Mesh()
    _soffit(b,0,0,.39,34.76,16.52)
    hip(b,0,0,.39,34.76,16.52,1.08,inset=2.28,ribs=.234)
    for s in (-1,1):
        _soffit(b,s*11.94,-6.34,.76,5.27,4.44)
        hip(b,s*11.94,-6.34,.76,5.27,4.44,.94,inset=1.62,ribs=.234)
        _vent(b,9.26*s,1.85,1.74,.83)
    b.box(0,-.24,2.36,5.87,4.42,1.82,LIGHT)
    for s in (-1,1):
        for x in (-1.63,1.63):
            b.box(x,-.24+s*2.21,2.38,1.13,.087,.93,'Glass.Recess')
    _soffit(b,0,-.24,3.46,6.68,5.28)
    hip(b,0,-.24,3.46,6.68,5.28,.83,ribs=.214)
    return b.data('周转房 · 分段瓦檐与小机房')


def _housing_yard():
    b=Mesh()
    for x,y in ((-205,520),(-205,533)):
        b.box(x,y,1.65,5.4,3.6,3.3,'Tile.Ivory')
        nav.block('周转房车库风井',x,y,5.4,3.6,0,3.3)
        for a in (0,NORTH,EAST,WEST):
            w,d=(5.4,3.6) if a in (0,NORTH) else (3.6,5.4)
            f=_Face(b,x+sin(a)*d/2,y-cos(a)*d/2,a)
            for k in range(10):
                _sheet(f,0,-.005,k*.33,w,.012,'Ref.Grout')
                for j in range(1,int(w/.6)+1):
                    u=j*.6-w/2-k%2*.3
                    if u<w/2-.01:
                        _sheet(f,u,-.006,k*.33,.012,.33,'Ref.Grout')
    # D/075 风井以北、内路以西的儿童滑梯。
    x,y=-196,539
    b.box(x,y,1.32,3.94,1.42,.15,'Ref.Lime')
    for i,m in enumerate(('Metal.Blue','Gold.Star','Red.Silk')):
        u=x+1.36*(i-1)
        for s in (-1,1):
            for t in (-1,1):
                b.cyl(u+s*.55,y+t*.55,1.31,.054,2.62,'Ref.Exit',6)
        b.cyl(u,y,2.62,.98,.56,m,8,.09)
        for dx in (-.4,0,.4):
            b.beam((u+dx,y-.65,1.38),(u+dx,y-2.77,.24),
                   .78 if dx==0 else .07,.105 if dx==0 else .32,m)
    for j in range(6):
        b.box(x-3.12+j*.19,y,.12+j*.227,.24,.89,.15,SCARLET)
    nav.block('周转房儿童滑梯',x-.60,y-1.02,5.34,3.60,0,2.9)
    b.link('周转房 · 两座白瓷风井和彩色滑梯')


def _housing():
    group('20 周转房 · 两北一南三栋十六层')
    for idx,(pos,x,y) in enumerate(HOUSES):
        name = pos+'周转房'
        b = Mesh()
        _paving(b,name,x-19.35,y-12.46,x+19.35,y+12.46)
        _floor(b,name+'架空门厅',x-17.72,y-9.08,x+17.72,y+9.08)
        for s in (-1,1):
            # 双分户墙内侧形成 4.64 m 门厅，地面可由南向北穿楼。
            f = _Face(b,x+s*9.37,y)
            f.solid(name+'首层',0,0,14.10,13.88,F,HBASE,LIGHT)
            f.box(0,0,F+.255,14.19,13.966,.51,SLATE)
            f.box(0,0,3.59,14.244,13.952,.328,LIGHT)
            for k in (-1,1):
                p = _Face(b,x+s*9.37,y+6.94*k,NORTH if k==1 else 0)
                if k<0:
                    for u in (4.55,14.45):
                        _bay(p,s*(u-9.37),HBASE,'Glass.Window')
                        nav.block(name+'南飘窗',x+s*u,y-7.45,2.61,1.02,0,HBASE)
                for i in range(4):
                    if k<0 and i in (0,3): continue
                    u = (i-1.5)*3.35
                    p.box(u,-.086,1.994,2.379,.17,2.483,'Glass.Span' if i%2 else 'Glass.Window')
                    for dx in (-1.22,0,1.22):
                        p.box(u+dx,-.222,1.994,.096,.185,2.56,FRAME)
                    p.box(u,-.189,2.637,2.482,.105,.091,FRAME)
                    p.box(u,-.192,.714,2.586,.358,.137,'Stone.Pearl')
                nav.block(name+'窗台', *p.xy(0,-.18),12.636,.386,.565,3.281,p.a)
            p = _Face(b,x+s*16.42,y,EAST*s)
            for j in range(-2,3):
                p.box(j*2.57,-.077,2.004,1.34,.216,2.34,'Glass.Span')
                p.box(j*2.57,-.191,2.58,1.397,.119,.071,FRAME)
            nav.block(name+'侧窗', *p.xy(0,-.13),11.634,.26,.834,3.174,p.a)
            q = _Face(b,x+2.32*s,y,-EAST*s)
            for t in (-1,1):
                q.box(t*2.18,-.044,1.552,2.49,.12,2.784,'Red.Wine')
                for dx in (-.63,.63):
                    q.box(t*2.18+dx,-.135,1.919,1.086,.076,1.576,'Glass.Span')
                q.box(t*2.18,-.125,1.552,.032,.161,2.761,'Metal.Aluminium')
                q.box(t*2.18,-.086,3.17,.54,.126,.157,LAMP)
                nav.block(name+'门扇',*q.xy(t*2.18,-.104),2.49,.21,F,2.944,q.a)
        b.box(x,y,3.601,4.672,14.2,.358,WHITE)
        for i in range(-2,3):
            b.box(x,y+i*2.95,3.374,1.33,.196,.105,LAMP)
        for k in (-1,1):
            p = _Face(b,x,y+7.77*k,NORTH if k>0 else 0)
            for s in (-1,1):
                p.solid(name+'门柱',s*2.57,0,.651,.68,F,3.295,SLATE)
                p.box(s*2.57,-.35,1.885,.148,.042,2.414,LIGHT)
            p.box(0,.28,3.457,6.789,3.1,.393,LIGHT)
            p.box(0,.28,3.679,6.975,3.156,.163,SLATE)
            p.box(0,-1.176,3.246,5.892,.074,.058,LAMP)
            p.opening(name+('北口' if k>0 else '南口'),0,0,4.489,3.057)
        b.link(name+' · 石基与门厅')
        for i in range(1,16):
            place(_storey(i==1 or i>=14,(i+idx)%2),name+' · %02d层'%(i+1),x,y,HBASE+(i-1)*STOREY)
        place(_house_cap(),name+' · 四坡屋面及机房',x,y,HBASE+15*STOREY)
    _housing_yard()
    nav.teleport('教职工周转房',(-208,549,0),(-231,571,17))


# U02/A43 两条平行翼。西端窄窗角塔比四层主体多一层，南立面有两道红栅。
NBASE, NH = 4.06, 3.762


def _training_face(f,z,h,level,end=False):
    """D/003、027、062。南翼外墙，洞口后退至结构面，百叶嵌于大窗下。"""
    wall=(SLATE,'Wall.Honey','Wall.Honey',LIGHT)[level-1]
    trim=WHITE if level==4 else SLATE
    w=12 if end else 52
    slots=[]
    if end:
        if level>1: slots.append((.95,2.15))
        screens=(3.64,)
    else:
        slots=[(-25.38+i*1.143,.679) for i in range(6)]
        for x in (-15,-4.5,3.5,11.5,22):
            for s in (-1,1):
                slots.extend(((x+s*2.423,2.071),(x+s*.64,.69)))
        screens=(-9.75,16.75)
    # 一楼原有门洞保留，二层南面无出口。中庭和北翼背面不调。
    if level==1:
        slots=[(u,d) for u,d in slots if abs(u)-d/2>1.65]+[(0,3.30)]
    if level<=2:
        title='培训楼南翼'+('二层' if level==2 else '')+('东' if end else '南')
        if level==1:
            f.opening(title+'入口',0,0,3.18,2.88,z)
            f.box(0,-.106,z+(h+2.94)/2,3.3,.67,h-2.94,wall)
            f.box(0,-.15,z+2.92,3.30,.68,.08,FRAME)
            for s in (-1,1):
                f.box(s*1.62,-.15,z+1.44,.06,.68,2.88,FRAME)
                nav.block(title+'实墙',*f.xy(s*(w+3.3)/4,-.11),(w-3.3)/2,.70,z,z+h,f.a)
        else:
            nav.block(title+'实墙',*f.xy(0,-.11),w,.70,z,z+h,f.a)
    glazing=_Face(f.b,*f.xy(0,-.09),f.a)
    left=-w/2
    for u,d in sorted(slots)+[(w/2,0)]:
        a=u-d/2
        if a>left:
            f.box((a+left)/2,-.106,z+h/2,a-left,.67,h,wall)
        left=u+d/2
        if not d or (level==1 and u==0): continue
        big=d>2 and not end
        sill=.78 if big else .48
        if big:
            f.box(u,.116,z+sill/2,d,.22,sill,wall)
        else:
            f.box(u,-.106,z+sill/2,d,.67,sill,wall)
        f.box(u,-.106,z+h-.21,d,.67,.42,wall)
        _glazed(glazing,u,d,z+sill,z+h-.42,'Glass.Window' if big else 'Glass.Span',3 if big else 1)
        if big:
            f.box(u,-.15,z+sill,d,.77,.095,'Stone.Pearl')
            v=-.28 if level>1 else -.05
            f.box(u,v,z+.38,1.31,.09,.68,'Glass.Shade')
            for j in range(6):
                f.box(u,v-.062,z+.104+j*.106,1.32,.098,.047,trim)
            for s in (-1,1):
                f.box(u+s*.65,v-.03,z+.38,.049,.16,.68,trim)
    f.box(0,-.465,z+h-.045,w,.153,.09,'Stone.Pearl')
    for u in screens:
        f.box(u,-.456,z+h/2,2.06,.057,h,'Red.Wine')
        rise=NH if level>1 else NBASE-F
        for i in range(-4,5):
            f.box(u+i*.228,-.62,z+rise/2,.113,.34,rise,'Red.Grille')


@lru_cache(None)
def _north_level(top,south):
    b = Mesh()
    m = LIGHT if top else 'Wall.Honey'
    b.box(0,0,NH/2,51.43,11.44,NH,m)
    for a,side in ((0,-1),(NORTH,1)):
        f = _Face(b,0,6*side,a)
        if south and side==-1:
            _training_face(f,0,NH,4 if top else 3)
            continue
        f.box(0,.094,.367,52,.424,.734,m)
        f.box(0,.051,3.568,52,.502,.388,m)
        f.box(0,-.132,.182,52,.179,.086,WHITE if top else SAND)
        # 从端塔向东依次为楼梯排窗、五个大窗组、两道成束格栅。
        for j in range(6):
            u = (-25.38+j*1.143)*(-side)
            _glazed(f,u,.679,.734,3.374,'Glass.Recess',1)
            for sign in (-1,1):
                f.box(u+sign*.454,.102,2.054,.236,.441,2.64,m)
        for u in (-15,-4.5,3.5,11.5,22):
            u *= -side
            for s in (-1,1):
                f.box(u+s*3.726,.065,2.054,.548,.498,2.64,m)
                x = u+s*2.423
                _glazed(f,x,2.071,.734,3.374,'Glass.Span',2)
                f.box(x,-.19,1.539,2.1,.083,.067,FRAME)
                for j in range(1,10):
                    _sheet(f,x-1.06+j*.212,-.179,.76,.026,.77,FRAME)
                f.box(u+s*1.152,.04,2.054,.466,.494,2.64,m)
                _glazed(f,u+s*.604,.617,.734,3.374,'Glass.Window',1)
            f.box(u,.021,2.054,.615,.534,2.64,m)
            f.box(u,-.22,.727,7.658,.256,.109,WHITE if top else 'Wall.Honey')
        for u in (-9.75,16.75):
            u *= -side
            f.box(u,.033,2.055,2.5,.272,2.667,'Red.Wine')
            for i in range(-5,6):
                f.box(u+i*.204,-.278,NH/2,.103,.388,NH,'Red.Grille')
            f.box(u,-.218,.252,2.5,.33,.207,'Red.Rib')
    for side in (-1,1):
        f = _Face(b,26*side,0,side*EAST)
        if south and side==1:
            _training_face(f,0,NH,4 if top else 3,True)
            continue
        for i in range(4):
            u = (i-1.5)*3
            f.box(u,.095,.384,3,.401,.768,m)
            f.box(u,.095,3.548,3,.405,.428,m)
            for s in (-1,1):
                f.box(u+s*1.186,.121,2.05,.628,.36,2.566,m)
            _glazed(f,u,1.744,.768,3.334,'Glass.Window')
    return b.data('培训楼 · '+('浅米顶层' if top else '橘砖标准层'))


@lru_cache(None)
def _north_cap():
    b = Mesh()
    _soffit(b,0,0,.505,53.29,13.073)
    hip(b,0,0,.505,53.29,13.073,1.354,inset=4.85,ribs=.239)
    for s in (-1,1):
        b.box(0,s*6.126,-.039,51.9,.173,.094,LAMP)
        _vent(b,s*18.71,0,1.948,.847)
    return b.data('培训楼 · 长翼红瓦顶及白色屋脊平台')


@lru_cache(None)
def _north_tower():
    b = Mesh()
    h = NBASE+3*NH
    b.box(0,0,(h-F)/2+F,10.95,11.516,h-F,'Wall.Honey')
    b.box(0,0,2.093,11.01,11.584,3.866,SLATE)
    for x,y,a in ((0,-6.06,0), (0,6.06,NORTH), (-5.776,0,WEST)):
        f = _Face(b,x,y,a)
        w = 12.06 if x else 11.56
        for i in range(4):
            z = F if not i else NBASE+(i-1)*NH
            m = SLATE if i==0 else 'Wall.Honey'
            for j in range(2):
                u = (j-.5)*w/2
                f.box(u,.171,z+.286,w/2,.341,.572,m)
                f.box(u,.171,z+3.534,w/2,.341,.456,m)
                for s in (-1,1):
                    f.box(u+s*(w/2+3.246)/4,.163,z+1.939,(w/2-3.246)/2,.338,2.734,m)
                for k in (-1,0,1):
                    f.box(u+k*1.082,.164,z+1.939,.155,.388,2.734,LIGHT)
                    _glazed(f,u+(k+.5)*1.082,.927,z+.572,z+3.306,'Glass.Span',1)
                f.box(u-1.625,.167,z+1.939,1.095,.347,2.734,m)
        f.box(0,-.172,h-.447,w*.611,.57,.864,WHITE)
        f.box(0,-.219,h-.988,w*.648,.642,.219,SLATE)
    b.box(0,0,h+.28,11.7,12.22,.778,LIGHT)
    b.box(0,0,h+.682,12.03,12.564,.141,WHITE)
    # 五层通风角亭，柱间真正透空。
    for x in (-4.97,0,4.97):
        for y in (-5.32,0,5.32):
            if x or y:
                b.box(x,y,h+1.927,.717,.717,2.507,LIGHT)
                b.box(x,y,h+2.992,.995,.995,.412,SLATE)
                b.box(x,y,h+.941,.907,.907,.425,WHITE)
    b.box(0,0,h+3.221,11.82,12.065,.312,SLATE)
    _soffit(b,0,0,h+3.699,12.94,13.48)
    hip(b,0,0,h+3.699,12.94,13.48,1.02,inset=1.643,ribs=.22)
    b.box(0,0,h+4.75,9.813,10.392,.549,LIGHT)
    hip(b,0,0,h+5.128,10.585,11.132,1.627,ribs=.23)
    return b.data('培训楼 · 五层角塔与攒尖重檐')


def _court_gallery(b, title, y, side, well):
    """培训楼庭梯上口沿翼楼接入原跨院廊，两翼各一条。廊外侧有栏，转角留空。"""
    wall=y+side*6
    edge=well[3] if side>0 else well[1]
    start,end=well[2],-83.9325
    _slab(b,title+'二层接廊',(start,min(wall,edge),end,max(wall,edge)),(),NBASE-.316,NBASE,WHITE)
    mid=(start-83.49)/2
    span=-83.49-start
    b.box(mid,edge,NBASE+.127,span,.154,.254,SAND)
    b.box(mid,edge,NBASE+1.063,span,.105,.079,FRAME)
    for j in range(29):
        b.box(start+j*span/28,edge,NBASE+.624,.049,.049,.816,FRAME)
    nav.block(title+'接廊外栏',mid,edge,span,.154,NBASE,NBASE+1.103)
    nav.opening(title+'二层接跨院廊',(-83.49,wall+side*.67),(-83.49,wall+side*2.35),
                NBASE,NH-.316)
    # 两翼各有一片挑檐，贴墙梁与悬挑肋支承，东端接跨院廊顶板。
    b.box(-92.97,wall+1.37*side,7.552,18.11,2.96,.176,WHITE)
    b.box(-92.97,wall+2.832*side,7.561,18.11,.09,.241,'Metal.Aluminium')
    for i in range(7):
        x=-101.6+2.86*i
        b.box(x,wall+side*1.363,7.421,.112,2.723,.082,FRAME)
        if i%2:
            b.box(x,wall+side*1.39,7.339,.161,1.261,.08,LAMP)


@lru_cache(None)
def _seminar_set():
    b=Mesh()
    for u in (-.79,.79):
        b.box(u,0,.363,.054,.542,.726,FRAME)
        b.box(u,0,.062,.092,.643,.064,SLATE)
    b.box(0,0,.741,1.96,.593,.052,'Wood.Birch')
    b.box(0,.238,.525,1.84,.038,.365,BIRCH)
    for i in (-.48,.48):
        b.box(i,-.551,.448,.432,.436,.047,BIRCH)
        b.box(i,-.763,.71,.437,.054,.274,BIRCH)
        for q in (-1,1):
            b.box(i+.173*q,-.534,.22,.033,.043,.45,FRAME)
            b.box(i+.173*q,-.743,.33,.033,.042,.66,FRAME)
    return b.data('培训楼 · 双人研修席')


def _seminars(b,title,y):
    # 两列研修室之间留东西通廊；南北对门与东侧跨院廊各有独立门厅。
    for level,base,ceiling in ((1,F,3.744),(2,NBASE,7.644)):
        tag=title+str(level)+'层'
        lines={}
        for k,(x,w) in enumerate(((-126.5,11),(-115.5,11),(-97.5,9),(-88.5,9))):
            for side in (-1,1):
                room=tag+('北' if side>0 else '南')+str(k+1)+'培训教室'
                a=0 if side>0 else NORTH
                f=_Face(b,x,y+side*1.64,a)
                _gatewall(f,room,w,[0],ceiling,4.2,LIGHT,base,1.02)
                for edge in (-1,1):
                    if edge<0 and k in (1,3):
                        continue
                    f.solid(room+'隔墙',side*edge*w/2,2.13,.13,4.39,base,ceiling,LIGHT)
                f.solid(room+'讲板墙',0,4.1,4.87,.145,base,ceiling,WHITE)
                f.box(0,3.98,base+1.64,4.56,.112,1.48,FRAME)
                f.box(0,3.91,base+1.64,4.44,.04,1.37,'Board.Green')
                f.box(0,3.869,base+.974,4.49,.145,.04,STEEL)
                f.box(0,-.13,base+3.23,1.58,.12,.329,'Sign.Navy')
                lettering('培训教室',*f.xy(0,-.204),base+3.23,1.21,.207,.026,WHITE,angle=a)
                for u in (-2.38,2.38):
                    for v in (1.05,2.46):
                        place(_seminar_set(),room+'研修席',*f.xy(u,v),base,a)
                        nav.block(room+'研修席',*f.xy(u,v-.24),2,1.11,base,base+.88,a)
                    f.box(u,2.17,ceiling-.124,1.8,.21,.083,'Light.Room')
                lines[room+'入室']=[(x,y),f.xy(0,2.94)]
        for x in (-106,-81.84):
            b.box(x,y,ceiling-.119,2.14,.31,.127,'Light.Room')
        for x in range(-129,-85,6):
            b.box(x,y,ceiling-.108,1.22,.14,.074,'Light.Room')
        if level==1:
            nav.routes(lines)
        else:
            nav.upper_routes(lines,base)
        nav.teleport(tag+'门厅',(-106,y,base),(-123,y,base+1.6))


def _north():
    group('17 培训楼 · 双翼研修教室与五层角塔')
    b = Mesh()
    holes=(_stair(b,'培训楼南翼庭',-101.6,532.39,0,NBASE,26),
           _stair(b,'培训楼北翼庭',-101.6,546.61,0,NBASE,26))
    _paving(b,'培训楼',-150.6,517.13,-77.25,562.78,holes)
    _slab(b,'培训楼前后厅与通廊',(-144.52,518.27,-78.9,560.73),holes,.019,F)
    for (y,side),well in zip(((525,'南'),(554,'北')),holes):
        title = '培训楼'+side+'翼'
        court=1 if y==525 else -1
        _court_gallery(b,title,y,court,well)
        _slab(b,title+'二层教室与门厅',(-132,y-6,-80,y+6),(),3.744,NBASE)
        b.box(-106,y,7.733,52,12,.178,CEILING)
        for dy, a, mark in ((-6,0,'南'),(6,NORTH,'北')):
            f = _Face(b,-106,y+dy,a)
            if side=='南' and a==0:
                _training_face(f,F,3.744-F,1)
                _training_face(f,NBASE,7.644-NBASE,2)
            else:
                _gatewall(f,title+mark,52,[0],3.744,5.78,SLATE)
                doors=[24.16*f.c] if dy*court>0 else []
                _gatewall(f,title+'二层'+mark,52,doors,7.644,4.22,'Wall.Honey',NBASE,1.17)
                for x in (-9.75,16.75):
                    for i in range(-5,6):
                        f.box(f.c*x+i*.204,-.278,NBASE+1.794,.103,.388,3.588,'Red.Grille')
                    f.box(f.c*x,-.218,NBASE+.252,2.5,.33,.207,'Red.Rib')
                width=48.99 if doors else 52
                f.box(f.c*(width-52)/2,-.118,NBASE+.367,width,.197,.734,'Wall.Honey')
                f.box(0,-.103,NBASE+3.568,52,.288,.388,'Wall.Honey')
            f.box(0,-.117,3.866,52,.331,.295,SLATE)
            f.box(0,-.548,3.36,7.848,1.413,.126,'Metal.Zinc')
            f.box(0,-1.156,3.27,6.911,.101,.086,LAMP)
            if y==525 and a==0:
                f.box(0,-1.154,3.862,7.58,.245,.879,SLATE)
                f.sign('培训楼',0,3.842,4.614,.678,'Gold.Letters',-1.317)
        end=_Face(b,-80,y,EAST)
        if side=='南':
            _training_face(end,F,3.744-F,1,True)
            _training_face(end,NBASE,7.644-NBASE,2,True)
        else:
            _gatewall(end,title+'东',12,[0],3.744,4.51,SLATE)
            _gatewall(end,title+'二层东',12,[],7.644,3,'Wall.Honey',NBASE)
        # 角塔在翼楼西端，首层为封闭楼梯间。
        place(_north_tower(),title+'五层角塔',-137.78,y)
        nav.block(title+'角塔',-137.78,y,11.567,12.12,.037,18.614)
        for j in (1,2):
            place(_north_level(j==2,side=='南'),title+str(j+2)+'层',-106,y,NBASE+j*NH)
        place(_north_cap(),title+'红瓦屋面',-106,y,NBASE+3*NH)
        _seminars(b,title,y)
        dx=.41 if side=='南' else 0
        _Face(b,-79.84+dx,y,EAST).sign('培训楼',0,3.417,4.19,.446,'Gold.Letters',-.075)
        b.box(-79.872+dx,y,3.416,.158,5.01,.576,SLATE)
    # 东侧多层跨院廊下净空 3.58 m，中央两排对齐的柱间可穿行。
    for x, mark in ((-83.49,'西'),(-80.18,'东')):
        f = _Face(b,x,539.5,EAST)
        for j in range(4):
            f.solid('培训楼连廊柱',(j-1.5)*5.4,0,.522,.522,F,15.32,'Wall.Honey')
            if j<3:
                f.opening('培训楼连廊'+mark+str(j+1),(j-1)*5.4,0,4.878,3.58)
        for i in range(3):
            z = NBASE+i*NH
            span=12.02 if not i and mark=='西' else 17
            f.box(0,0,z+.374,span,.256,.748,LIGHT if i==2 else SAND)
            f.box(0,0,z+1.063,span,.107,.079,FRAME)
            n=round(span/.54)
            for j in range(n):
                f.box((j+.5-n/2)*span/n,0,z+.881,.05,.05,.332,FRAME)
            if not i:
                nav.block('培训楼二层跨院廊'+mark+'栏',x,539.5,.256,span,z,z+1.103)
    _slab(b,'培训楼二层跨院廊',(-83.9325,531,-79.7475,548),(),NBASE-.316,NBASE,WHITE)
    for i in (1,2,3):
        z = NBASE+i*NH
        b.box(-81.84,539.5,z-.158,4.185,17,.316,WHITE)
    for x in (-94.18,-117.82):
        _bed(b,'培训楼',x,539.5,6.59,4.346,1 if x<-100 else 2)
    b.link('培训楼 · 双翼与东侧多层连廊')
    nav.teleport('培训楼',(-106,505.9,0),(-106,519,4.18))


def _annex_ramp(f,name,length,width):
    # 局部 +Y 上坡，顶面与导航共用四角，护栏沿坡而行。
    p=rect(0,length/2,width,length)
    top=[pt(f.xy(u,v),APRON+(F-APRON)*v/length) for u,v in p]
    f.b.loft([pt(f.xy(u,v),.017) for u,v in p],top,'Stone.Granite')
    nav.surface(name,'ramp',[top])
    for s in (-1,1):
        u=s*(width/2-.04)
        a,c=f.xy(u),f.xy(u,length)
        nav.barrier(name+'扶手',[a,c],.035,APRON,F+.89)
        for t in (0,.5,1):
            f.b.cyl(*f.xy(u,length*t),APRON+(F-APRON)*t+.44,.027,.88,STEEL,8)
        for z in (.31,.59,.88):
            f.b.tube(pt(a,APRON+z),pt(c,F+z),.026,STEEL,8)


def _annex_header(f,w,z,h):
    f.box(0,0,z,w,1.65,h,'Tile.Ivory')
    for i in range(1,8):
        _sheet(f,0,-.828,z+h*(i/8-.5),w,.012,'Stone.Pearl')
    f.sign('北苑食堂',z=z,width=w*.45,h=h*.77,v=-.87)


def _annex_east(b):
    # D/007–009。贴原后厨实墙分段砌筑，南三窗、落水管、北五窗。
    f=_Face(b,-161.355,527.4,EAST)
    for z,hi,lo,head,windows in (
            (F,U,.53,3.57,[(-4.58,1.32),(-.84,1.54),(1.16,1.32),(3.51,1.32),(6.54,1.32)]),
            (U,8.73,5.35,8.14,[(i*1.89-6.96+(.62 if i>=3 else 0),.79) for i in range(8)])):
        left=-8.54
        for u,w in windows+[(8.54,0)]:
            a=u-w/2
            f.box((a+left)/2,.145,(z+hi)/2,a-left,.29,hi-z,'Wall.Honey')
            left=u+w/2
            if not w: continue
            if z==F and u==-.84:
                f.box(u,.145,(hi+2.52)/2,w,.29,hi-2.52,'Wall.Honey')
                for s in (-1,1):
                    f.box(u+s*.388,.084,1.34,.76,.092,2.36,'Stone.Basalt')
                    f.box(u+s*.084,.017,1.31,.033,.068,.31,STEEL)
            else:
                f.box(u,.145,(z+lo)/2,w,.29,lo-z,'Wall.Honey')
                f.box(u,.145,(head+hi)/2,w,.29,hi-head,'Wall.Honey')
                _glazed(f,u,w,lo,head,'Glass.Study',1 if z==U else 2)
                _sheet(f,u,.156,lo+.32*(head-lo),w,.054,FRAME)
    nav.block('北苑东外墙及闭合铁门',-161.50,527.4,.29,17.08,F,8.73)
    for u in (-8.45,8.45):
        f.box(u,.368,4.445,.18,.157,8.57,'Wall.Honey')
    b.cyl(-161.29,525.46,4.42,.061,8.55,'Metal.White',8)
    _annex_header(_Face(b,-160.54,528.13,EAST),7.34,3.92,.73)
    _floor(b,'北苑东门平台',-160.87,525.34,-159.26,527.78)
    _annex_ramp(_Face(b,-160.065,530.38,NORTH),'北苑东坡道',2.6,1.61)


def _staff_annex():
    """西梯南起，南北门轴线 X=-170.79，后厨东侧另设外墙。"""
    group('17 北苑食堂 · 西梯与双层方厅')
    b=Mesh()
    # 原低翼南北廊柱轴和屋面投影不变，门楣前挑至南廊边。
    holes=(_stair(b,'北苑西',-176.19,521.44,EAST),)
    _paving(b,'北苑',-181,515.18,-160.34,538.79,holes)
    _slab(b,'北苑首层大厅',(-180.72,517.8,-160.87,537),holes,.019,F)
    _slab(b,'北苑二层大厅',(-179.79,518.86,-161.79,535.94),holes,4.25,U)
    front=_Face(b,-170.79,518.86)
    for u in (-8.73,-2.39,3,8.73):
        front.solid('北苑门廊砖柱',u,0,.48,.55,F,4.25,BRICK)
        front.box(u,0,.288,.526,.586,.256,SLATE)
    _annex_header(_Face(b,-170.79,518.08),18,4.68,.95)
    _annex_ramp(_Face(b,-170.79,515.36),'北苑南坡道',2.44,2.98)
    _annex_east(b)
    # D/006 南面白色竖栅后为三组窗，东端留实墙。
    front.solid('北苑南二层窗墙',0,.32,18,.24,U,8.73,'Wall.Honey')
    for x in (-6.36,-1.46,3.44):
        front.box(x,.177,6.63,3.46,.061,2.16,'Glass.Study')
        for k in range(-2,3):
            front.box(x+k*.84,.126,6.63,.046,.054,2.16,FRAME)
    for i in range(43):
        front.box(-8.86+i*.36,0,6.94,.101,.27,3.58,'Metal.White')
    _screen(_Face(b,-179.79,527.4,WEST),'北苑西楼梯',13.4,2)
    _gatewall(_Face(b,-176.24,520.47),'北苑南梯厅',7.1,[.05],half=2.94)
    _gatewall(_Face(b,-167.24,520.47),'北苑南',10.9,[-3.55])
    _gatewall(_Face(b,-170.79,535.94,NORTH),'北苑北',18,[0])
    _gatewall(_Face(b,-179.79,528.205,WEST),'北苑西',15.47,[])
    # 北、西外沿原由玻璃封闭。低栏接白栅和后厨，南立面沿用通高格栅。
    nav.block('北苑南二层竖栅',-172.09,518.86,15.23,.27,U,8.73)
    for x,y,a,w in ((-170.79,535.94,NORTH,18),(-179.79,519.78,WEST,1.84),
                    (-179.79,535.02,WEST,1.84)):
        f=_Face(b,x,y,a)
        f.solid('北苑二层外栏',0,0,w,.16,U,U+.18,SLATE)
        f.box(0,0,U+1.15,w,.09,.07,STEEL)
        n=round(w/.12)
        for i in range(n):
            f.box((i+.5)*w/n-w/2,0,U+.6475,.035,.045,.935,FRAME)
        nav.barrier('北苑二层栏杆',[f.xy(-w/2),f.xy(w/2)],.08,U,U+1.185)
    b.box(-170.79,527.4,8.81,18.26,17.44,.16,CEILING)
    _soffit(b,-170.79,527.4,8.958,19.721,18.083)
    hip(b,-170.79,527.4,8.958,19.721,18.083,1.061,inset=3.11,ribs=.297)
    b.box(-165.28,523.3,10.72,4.69,4.29,1.888,SAND)
    hip(b,-165.28,523.3,11.74,5.79,5.33,.778,ribs=.239)
    _dining_floors(b,'北苑',U,4.25,(-166.06,520.47,535.94,WEST,-161.79,2),
        (-172.92,520.61,-166.07,535.8),(-172.28,), (525.44,529.52),
        (-169.14,),(523.57,527.57,531.57),
        [(x,y) for x in (-171.09,-167.81) for y in (522.33,526.42,530.47,534.53)],
        upper_rows=(
            ((-176.19,),(520.15,)),
            ((-169.14,),(523.57,),EAST),
            ((-169.62,),(526.95,530.04,534.54)),
            ((-173.42,),(534.54,)),
        ))
    _dining(b,'北苑',(-176.19,),(534.42,),4.25,lamps=[(-176.19,533.91)])
    _dining(b,'北苑二层',(),(),8.73,lamps=[(-176.19,533.91)],base=U)
    b.link('北苑 · 双层餐厅与白栅宽梯')
    nav.teleport('北苑食堂',(-170.79,512,0),(-170.79,517.142,4.644))


@lru_cache(None)
def hall_glass():
    """门廊和餐厅共用透明围护；报告厅先构建，重复调用不创建同名材质。"""
    glass = material('Glass.Hall','7898a6',.164,.18,0,('ffe0b0',.008))
    nt = glass.node_tree
    sh = nt.nodes['Principled BSDF']
    sh.inputs['Alpha'].default_value = .18
    glass.surface_render_method = 'BLENDED'
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.target = 'CYCLES'
    out.location = (645,-391)
    clear = nt.nodes.new('ShaderNodeBsdfTransparent')
    clear.location = (4,-605)
    clear.inputs[0].default_value = (.968,.985,.997,1)
    shader = nt.nodes.new('ShaderNodeMixShader')
    shader.inputs[0].default_value = .46
    shader.location = (305,-388)
    nt.links.new(sh.outputs[0],shader.inputs[1])
    nt.links.new(clear.outputs[0],shader.inputs[2])
    nt.links.new(shader.outputs[0],out.inputs[0])
    return glass


@lru_cache(None)
def hall_lighting():
    hall_glass()
    tube = material('Light.Hall','f8fcff',.46,.04,0,('fff9e9',.93))
    nt = tube.node_tree
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.target = 'CYCLES'
    out.location = (645,-391)
    shader = nt.nodes.new('ShaderNodeEmission')
    shader.inputs[0].default_value = (.962,.974,1.,1)
    shader.inputs[1].default_value = 51.
    shader.location = (305,-388)
    nt.links.new(shader.outputs[0],out.inputs[0])


def build():
    hall_lighting()
    for spec in ((BRICK,'bd8465',.73,0,54), (SCARLET,'c21929',.43,.19),
                 ('Ref.Tread','c8c8c4',.51,.015,78),
                 (MAROON,'88344b',.52,.27), (BIRCH,'e8d29b',.278,.016),
                 ('Ref.Grout','9b9e9a',.70),
                 ('Ref.Header','9acd97',.482), ('Ref.Lime','59a340',.528), ('Ref.Poster','80bfd6',.518),
                 (CEILING,'f3f1eb',.64,0,44), ('Ref.Exit','269368',.39,.18)):
        material(*spec)
    _south()
    _east()
    _north()
    _housing()
    _staff_annex()
    _upstairs()


def _upstairs():
    for name,x,y,target in (('东苑',78.5,259.4,271.65),('南苑',174.28,80.3,199),('北苑',-170.79,521.02,-166.06)):
        if name=='东苑':
            nav.teleport(name+'就餐大厅',(x,y,F),(x,target,F+1.80))
            nav.teleport(name+'二层就餐厅',(x,y,U),(x,target,U+1.80))
        elif name=='南苑':
            nav.teleport(name+'就餐大厅',(x,y,F),(182.27,52.5,1.96))
            nav.teleport(name+'二层就餐厅',(x,y,U),(182.27,52.5,U+1.8))
        else:
            nav.teleport(name+'就餐大厅',(x,y,F),(target,y,1.94))
            nav.teleport(name+'二层就餐厅',(x,y,U),(target,y,U+1.796))
    nav.teleport('东苑西门露台',(62.1,249,U),(62.1,238,5.43))
    nav.teleport('东苑二层西门',(67,294,U),(60.2,294,6.19))
    nav.teleport('南苑西梯',(167.71,73.96,F),(167.71,62,4.44))
    nav.teleport('北苑二层梯厅',(-176.19,534.24,U),(-166,533,U+1.6))
    nav.upper_routes({
        '东苑二层横穿至堂口': [(96.91,269.78),(66.26,269.78)],
        '东苑二层纵穿': [(78.5,239.61),(78.5,269.8)],
        '东苑二层西门至堂口': [(67,294),(62.1,294),(62.1,268.98),(78.5,268.98),(78.5,269.8)],
        '东苑二层两梯间外廊': [(94.38,268.98),(78.5,268.98),(78.5,246),(62.1,246),(62.1,233)],
        '东苑二层西门经露台绕南梯下楼': [(67,294),(62.1,294),(62.1,233),(79.6,233)],
        '南苑二层横穿至堂口': [(167.71, 80.3), (197.18, 80.3), (197.18, 54.35)],
        '南苑二层纵穿': [(182.27, 107.59), (182.27, 54.35)],
        '南苑二层西南门沿堂口至东门': [(167.71, 56.45), (197.18, 56.45), (197.18, 105.5), (205.28, 105.5)],
        '南苑二层西北门至堂口': [(167.71, 101.85), (182.27, 101.85), (182.27, 54.35)],
        '南苑二层两梯间外廊': [(167.71,56.45),(182.27,56.45),(182.27,101.85),(199.5,101.85),(199.5,107.59)],
        '南苑二层堂口全线': [(167.26,54.35),(203.28,54.35)],
        '南苑二层东廊进玻璃门到洗手台': [(205.32,80.3),(202.27,80.3),(202.27,63.45)],
        '南苑二层洗手后到南排档口': [(202.27,63.45),(202.27,54.35),(184.27,54.35)],
        '北苑二层大厅至堂口': [(-170.79,521.02),(-167.12,521.02),(-167.12,534.24)],
        '东苑二层东廊穿餐区至堂口': [(94.38,268.98),(78.5,268.98),(78.5,259.4),(78.5,269.8)],
        '南苑二层西廊穿餐区至堂口': [(165.14, 104.45), (165.14, 80.3), (182.27, 80.3), (182.27, 54.35)],
        '北苑二层梯厅穿餐区至堂口': [(-176.19,534.24),(-176.19,532.8),(-167.32,532.8),(-167.32,521.21)],
        '北苑二层南廊至堂口': [(-173.64,520.15),(-170.79,520.15),(-170.79,521.02),(-167.12,521.02)],
        '北苑二层取餐窗前': [(-167.32,521.21),(-167.32,535.17)],
    },U)
    nav.upper_routes({
        '培训楼二层跨院双翼': [(-129,525),(-81.84,525),(-81.84,554),(-129,554)],
        '培训楼二层两梯间通廊': [(-90.24,532.39),(-81.84,532.39),(-81.84,546.61),(-90.24,546.61)],
    },NBASE)


# 线路从邻接道路/空地入组团。坐标为八道底图米，六道由统一复核端换算。
ROUTES = {
    '南苑纵穿餐厅': [(182.27, 142.5), (182.27, 54.35)],
    '南苑横穿餐厅': [(144, 80.3), (197.18, 80.3), (197.18, 101.85), (204.8, 101.85), (204.8, 105.5), (217, 105.5)],
    '南苑东门至餐厅': [(217, 105.5), (204.8, 105.5), (204.8, 101.85), (182.27, 101.85), (182.27, 80.3)],
    '南苑西门至堂口': [(149.128, 80.3), (182.27, 80.3), (182.27, 54.35)],
    '南苑堂口全线': [(167.26, 54.35), (203.28, 54.35)],
    '南苑西侧斜穿': [(144,73.61),(157.8,79.36),(160.11,80.3),(162.33,79.97),(168.1,80.3)],
    '南苑西南门到堂口': [(144, 56.45), (183.88, 56.45), (183.88, 54.35)],
    '南苑西北门到堂口': [(144, 101.85), (197.18, 101.85), (197.18, 54.35)],
    '南苑东侧玻璃门到洗手台': [(209,80.3),(197.18,80.3),(197.18,63.45)],
    '南苑东廊沿门进洗手区': [(204.48,105.5),(204.48,80.30),(197.18,80.30),(197.18,63.45)],
    '南苑一楼洗手后到南排档口': [(197.18,63.45),(197.18,54.35),(184.27,54.35)],
    '南苑南墙外绕东南角进餐厅': [(178.75,34.81),(178.75,45.26),(209.33,45.26),(209.33,56.45),(183.9,56.45)],
    '南苑南廊': [(145,45.26),(199.3,45.26),(211,45.25)],
    '东苑正门穿厅': [(113,285),(102,285),(102,246),(78.5,246),(78.5,269.04),(63.62,269.04),(63.62,268.38),(60.5,268.38),(44.8,268)],
    '东苑西门接东路': [(44.8,294),(60.5,294),(60.5,268.38),(63.62,268.38),(63.62,269.04),(78.5,269.04)],
    '东苑南北廊': [(78.5,224.87),(78.5,269.8)],
    '东苑西侧通道至后厅': [(63.62,269.04),(63.62,294),(83.5,294)],
    '东苑沿街南铺': [(105,288.425),(93.56,288.425)],
    '东苑沿街北铺': [(104,296.14),(93.56,296.14)],
    '东苑横街到侧门': [(122,246),(78.5,246)],
    '东苑白栅梯': [(116,253),(94.38,253),(94.38,268.98)],
    '东苑正门至堂口': [(113,285),(102,285),(102,246),(78.5,246),(78.5,269.8)],
    '东苑侧门至堂口': [(122,246),(78.5,246),(78.5,269.8)],
    '东苑堂口全线': [(66.4,269.8),(96.94,269.8)],
    '培训楼双翼': [(-106,505.9),(-106,562.63)],
    '培训楼穿廊': [(-149,536.08),(-89,536.08),(-86.7,539.5),(-69,539.5)],
    '培训楼南翼东口': [(-66,525),(-129,525)],
    '培训楼北翼东口': [(-73,554),(-129,554)],
    '北苑南北门贯通': [(-170.79,503.3),(-170.79,540.6)],
    '北苑正门至堂口': [(-170.79,512),(-170.79,521.02),(-167.12,521.02)],
    '北苑取餐窗前': [(-167.32,521.21),(-167.32,535.17)],
    '周转房南北贯通': [(-232,502),(-232,549),(-233,553),(-233,583)],
    '周转房内路到东北楼': [(-187,502),(-188,549),(-181,553),(-181,585)],
    '东苑东梯经二层东廊入厅': [(116,253),(94.38,253),(94.38,268.98),(78.5,268.98),(78.5,259.4)],
    '东苑南梯经二层南廊入厅': [(79.6,233),(62.1,233),(62.1,246),(78.5,246),(78.5,269.8)],
    '南苑西梯经二层西廊入厅': [(155,75.15),(167.71,75.15),(167.71,56.45),(197.18,56.45),(197.18,80.3)],
    '南苑北梯经二层北廊入厅': [(182.27,121),(182.27,107.59),(199.5,107.59),(199.5,105.5),(197.18,105.5),(197.18,80.3)],
    '北苑西梯经二层大厅入厅': [(-176.19,512),(-176.19,532.8),(-167.12,532.8)],
    '培训楼南翼庭梯经二层连廊入厅': [(-106,536.08),(-106,532.39),(-81.84,532.39),(-81.84,525),(-126.74,525)],
    '培训楼北翼庭梯经二层连廊入厅': [(-106,542.91),(-106,546.61),(-81.84,546.61),(-81.84,554),(-126.74,554)],
}


VIEWS = {
    '东苑白栅': ((124.93,253.37,3.3),(97.41,269.44,5.955),21.94),
    '东苑正门': ((121,281,3.25),(98,281,4.8),19.5),
    '南苑门廊': ((139.61,90.12,4.57),(165.1,80.11,6.19),18.91),
    '南苑屋面': ((126.72,13.5,58.85),(184,72.8,3.2),36.5),
    '南苑西北双梯': ((131.1,137.4,19.4),(184.3,83.1,5.78),27.34),
    '南苑二层称重台': ((184.43, 54.41, 6.08), (184.17, 52.35, 5.92), 21.31),
    '东苑洁净餐具': ((88.92,246.78,1.76),(90.19,249.9,1.12),20.8),
    '食堂双院': ((331.,246.,216.),(128,173,3.1),27.5),
    '白柱餐厅': ((85.93,285.06,1.72),(66.47,282.07,1.987),23.13),
    '木栅取餐区': ((71.37,278.59,1.77),(66.35,276.68,1.986),21.3),
    '食堂就餐厅': ((89.33,285,1.72),(66.35,284.65,1.97),24.8),
    '东苑4366纵深': ((78.5,246.41,1.703),(78.5,271.65,1.929),24.46),
    '东苑玻璃堂口': ((78.5,265.09,1.78),(81.47,271.65,1.96),18.78),
    '南苑4366纵深': ((182.26, 80.26, 1.77), (183.4, 52.5, 1.97), 25.1),
    '南苑玻璃堂口': ((184.27, 57.45, 1.706), (183.95, 52.5, 2.037), 19.22),
    '培训楼与北苑': ((-148,459,36),(-129,533,8.5),30),
    '北苑与周转房': ((-97,393,24.2),(-158,543,24),26.6),
    '培训楼角塔': ((-120,476,5.7),(-114.5,525,9.57),22.1),
    '周转房三栋': ((-117,437,24.7),(-211,550,25.1),32.1),
    '北苑餐厅': ((-173.41,533.97,1.72),(-166.06,530.62,1.95),20.8),
    '北苑二层餐厅': ((-176.24,534.11,6.2),(-166.06,528.81,6.63),21.4),
    '北苑玻璃堂口': ((-170.81,521,1.72),(-166.06,522.66,1.98),19.6),
    '北苑西梯上看': ((-176.19,519.71,1.72),(-176.19,528,4.11),19.32),
    '东苑东梯上看': ((94.38,253.8,1.72),(94.38,263.5,4.31),20.8),
    '东苑东梯下看': ((94.38,269,6.2),(94.38,261,3.17),19.1),
    '东苑东栅透梯': ((110.52,266.87,2.25),(94.38,262.56,3.628),20.76),
    '东苑南梯上看': ((80.1,233,1.72),(64.7,233,4.12),19.9),
    '东苑南梯下看': ((62.1,233,6.2),(75,233,2.1),19.5),
    '东苑南栅透梯': ((82.15,220.9,2.61),(66.52,230.1,3.72),21.34),
    '东苑西露台转南梯': ((60.7,238.5,6.28),(65.5,232.55,5.08),17.4),
    '东苑二层梯顶大厅': ((94.38,268.91,6.2),(78.5,264.25,6.49),21.2),
    '南苑西梯上看': ((168.35,72.36,1.72),(167.54,64.21,4.48),21.6),
    '南苑西梯下看': ((167.71,57.94,6.2),(167.71,66.13,3.37),18.1),
    '南苑西栅透梯': ((147.63,62.37,2.98),(167.71,66.59,3.93),21.76),
    '南苑北梯上看': ((183.46,107.59,1.72),(192.11,107.59,4.41),19.2),
    '南苑北梯下看': ((198.8,107.59,6.2),(190.2,107.59,3.19),18.1),
    '南苑北栅透梯': ((198.72,127.56,2.98),(192.35,107.59,3.92),22.3),
    '培训楼南翼庭梯上看': ((-103.75,532.39,1.786),(-94.2,532.39,3.67),18.53),
    '培训楼北翼庭梯下看': ((-90.06,546.61,5.649),(-97.31,546.61,2.95),18.11),
    '培训楼庭梯与跨院廊': ((-108.64,537.43,3.13),(-89.8,537.9,4.17),18.8),
    '培训楼二层跨院廊': ((-81.86,532.68,5.642),(-81.86,547.84,5.77),19.3),
    '东苑二层餐厅': ((78.5,262.8,6.187),(75.86,271.65,6.434),21.43),
    '南苑二层餐厅': ((182.29, 80.3, 6.221), (184.1, 52.5, 6.432), 23.94),
}
