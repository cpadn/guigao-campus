"""汇德楼。U01/U18/A19/B8。前廊、内退墙、侧塔和裙房使用不同进深。"""
from functools import lru_cache
from math import pi,cos,sin,dist,atan2
from kit import Mesh,group,place,pt,rect,ring,mix,lettering,material
from details import pane,recess,layered_cap,hip,lamp
from plan import STAIRS,lengths
from foliage import bush,tree,topiary
import navdata as nav

LANDING=4.08
PODIUM=14.16
FLOOR=3.74
BELT=PODIUM+8*FLOOR
LOBBY=167.9
COLS=tuple((i-2.5)*5.04 for i in range(6))
# B/#168–175：坡道接下平台，厅前另起一跑。级高、进深按原廊净深估配。
INNER_Y=163.32
INNER_N=11
INNER_RUN=.30
INNER_TOP=INNER_Y+INNER_N*INNER_RUN
HALL=LANDING+INNER_N*.15
POLISHED='Stone.HuidePolished'
GAP=3.16

# 西端翼首层。门向西，营业厅占原六开间的中四跨。位置按原柱网配准，进深及柜距估算。
SHOP_W,SHOP_E=-55.08,-41.88
SHOP_S,SHOP_N=167.13,185.13
SHOP_F,SHOP_TOP=.09,3.81
DOOR_Y,DOOR_HALF,SHUTTER=173.89,1.80,2.61
STORE_LIGHTS=tuple((x,y,3.22) for y in (168.15,170.71,173.89,176.93,179.11,181.53,184.)
                   for x in (-53.66,-50.22,-46.96,-43.55))
SHOP_VIEWS={
    '小卖部西立面':((-63.87,172.76,1.64),(-55.4,174.,2.12),21),
    '小卖部进门':((-55.67,173.89,1.64),(-48.12,173.89,1.36),17.6),
    '小卖部红蓝篮筐':((-48.2,170.66,1.48),(-45.4,172.22,.96),20.5),
    '小卖部饮料冰柜':((-45.25,175.28,1.56),(-46.94,177.97,1.17),19.5),
    '小卖部收银台':((-50.63,174.62,1.48),(-54.13,173.99,1.29),20.8),
}

@lru_cache(None)
def curtain(width,cols,h,mode):
    """层间深色背板、明框横梃、部分开启扇及不同蓝度的分片玻璃。"""
    b=Mesh()
    pitch=width/cols
    b.box(0,.13,h/2,width,.17,h,'Glass.Span')
    for j in range(cols):
        x=-width/2+pitch*(j+.5)
        tint=['Glass.Curtain','Glass.Curtain','Glass.Sky','Glass.Curtain','Glass.Window'][(j*3+mode)%5]
        if mode==3:tint='Glass.Recess' if j%5==2 else 'Glass.Window'
        b.box(x,.023,h*.377,pitch-.031,.052,h*.732,tint)
        b.box(x,.026,h*.829,pitch-.039,.049,h*.176,'Glass.Curtain' if mode!=3 else 'Glass.Recess')
        b.box(x,.011,h*.955,pitch-.032,.057,h*.085,'Glass.Span')
        if (j+mode*3)%8==3:
            b.box(x,-.034,h*.513,pitch-.15,.06,h*.384,'Glass.Recess')
            b.beam((x-pitch*.41,-.111,h*.676),(x+pitch*.41,-.111,h*.676),.145,.066,'Metal.Zinc')
    for i in range(cols+1):
        x=-width/2+i*pitch
        b.box(x,-.054,h*.5,.071,.162,h,'Metal.Frame')
        b.box(x,-.139,h*.5,.036,.034,h,'Metal.Teal')
    for t in (0,.299,.724,.907):
        b.box(0,-.042,t*h+.036,width,.133,.08 if t in (0,.907) else .057,'Metal.Frame')
    return b.data('幕墙 · %d扇·层间暗梁 %d'%(cols,mode))

@lru_cache(None)
def office_row():
    """三开间窗墙单元。窗洞在窗间墙和过梁之间留空，窗下有外机格栅。"""
    b=Mesh()
    pitch=4.1; w=pitch*3; h=FLOOR
    b.box(0,.325,.596,w,.65,1.192,'Wall.Sand')
    b.box(0,.325,h-.334,w,.65,.668,'Wall.Sand')
    b.box(0,.257,.148,w,.63,.146,'Wall.Honey')
    for j in range(4):
        b.box((j-1.5)*pitch,.327,h/2,.555,.67,h,'Wall.Honey')
    for j in (-1,0,1):
        x=j*pitch
        recess(b,x,.074,1.19,3.274,1.90,3,'Glass.Window' if j else 'Glass.Recess','Wall.Sand',.456,.686)
        b.box(x,-.034,.993,2.19,.308,.74,'Wall.Reveal')
        b.box(x,-.207,.97,2.01,.135,.661,'Stone.Basalt')
        for i in range(5):
            b.box(x,-.305,.697+i*.132,2.067,.137,.045,'Wall.Honey')
        for side in (-1,1):
            b.box(x+side*.957,-.314,.974,.081,.131,.71,'Wall.Honey')
    return b.data('汇德 · 三开间窗墙带百叶')

@lru_cache(None)
def north_bay(end):
    """6277 背立面。内凹近一米的竖窗与小外机，顶两层通高窗另建。"""
    b=Mesh()
    w=4.41 if end else 4.35
    b.box(0,.827,.418,w,.389,.836,'Wall.Sand')
    b.box(0,.827,FLOOR-.352,w,.389,.704,'Wall.Sand')
    if end:
        for x in (-.935,.935):
            recess(b,x,.296,.83,1.347,2.18,2,'Glass.Window','Wall.Sand',.459,.623)
        for x in (-1.924,0,1.924):
            b.box(x,.648,FLOOR*.5,.56,.904,FLOOR,'Wall.Sand')
    else:
        recess(b,.203,.15,.86,1.986,2.165,2,'Glass.Recess','Wall.Reveal',.74,.673)
        for x,width in [(-1.571,1.214),(1.732,.898)]:
            b.box(x,.628,FLOOR*.5,width,.91,FLOOR,'Wall.Reveal')
        b.box(0,.441,.141,w,.962,.255,'Wall.Sand')
        b.box(.04,.392,.289,w,.956,.054,'Stone.Pearl')
        b.box(-1.362,.015,.683,.858,.579,.635,'HVAC.White')
        b.tube((-1.364,-.275,.68),(-1.364,-.291,.68),.239,'HVAC.Fan',18)
        for i in range(6):
            b.box(-1.364,-.299,.485+.078*i,.446,.027,.021,'HVAC.White')
        for i in range(7):
            b.cyl(-.658+i*.263,.311,.632,.017,.649,'Metal.Frame',6)
        b.box(.131,.314,.971,1.77,.054,.045,'Metal.Frame')
    return b.data('汇德 · 北面侧双窗' if end else '汇德 · 北面深槽与空调格')

def north_face(b):
    for i in range(8):
        z=PODIUM+i*FLOOR
        for j in range(6):
            place(north_bay(False),'北立面凹窗 %02dF'%(i+4),(j-2.5)*4.35,187.664,z,pi)
        for s in (-1,1):
            for j in range(2):
                place(north_bay(True),'北立面边窗 %02dF'%(i+4),s*(15.256+j*4.41),187.495,z,pi)
            b.box(s*17.47,187.426,z+.434,8.8,.747,.874,'Wall.Sand')
            b.box(s*17.47,187.426,z+3.365,8.8,.747,.754,'Wall.Sand')
    for j in range(7):
        x=(j-3)*4.35
        b.box(x,187.653,(PODIUM+BELT)/2,.638,1.741,BELT-PODIUM,'Wall.Sand')
        b.box(x,188.532,(PODIUM+BELT)/2,.525,.068,BELT-PODIUM,'Wall.Honey')
    for s in (-1,1):
        for i in range(8):
            h=PODIUM+i*FLOOR+1.304
            b.box(s*23.237,186.121,h,.935,.624,.678,'HVAC.White')
            b.tube((s*23.237,186.446,h),(s*23.237,186.479,h),.234,'HVAC.Fan',14)
    b.box(0,187.87,BELT-.157,26.791,1.491,.547,'Wall.Sand')
    b.box(0,187.93,BELT+.14,27.172,1.552,.079,'Tile.Red')

@lru_cache(None)
def wing_row():
    b=Mesh()
    w=10.25; h=FLOOR
    ww=1.049
    b.box(0,.323,.234,w,.652,.468,'Wall.Honey')
    b.box(0,.323,h-.169,w,.652,.338,'Wall.Honey')
    for j,(a,c) in enumerate([(-w/2,-2.715),(-1.58,-.58),(.58,1.58),(2.715,w/2)]):
        b.box((a+c)/2,.324,.468+(h-.806)/2,c-a,.648,h-.806,'Wall.Honey')
    for j in range(-1,2):
        recess(b,j*2.145,0,.48,ww,2.924,1,'Glass.Sky' if j<1 else 'Glass.Window','Wall.Honey',.29,.6)
    for j in range(1,22):
        for s in (-1,1):
            b.box(s*3.9225,-.005,j*h/22,2.39,.012,.012,'Wall.Seam')
    return b.data('塔翼 · 三列内凹窄窗')

@lru_cache(None)
def wing_north(top):
    """B/#147、193、203，C/#030。北翼两列方窗，顶层换浅色带。"""
    b=Mesh()
    m='Wall.Ivory' if top else 'Wall.Honey'
    w=10.25
    size=2.24
    sill=(FLOOR-size)/2
    for z in (sill/2,FLOOR-sill/2):
        b.box(0,.322,z,w,.644,sill,m)
    for a,c in ((-w/2,-2.86),(-.62,.62),(2.86,w/2)):
        b.box((a+c)/2,.322,FLOOR/2,c-a,.644,size,m)
    for x in (-1.74,1.74):
        recess(b,x,0,sill,size,size,2,'Glass.Sky',m,.244,.38)
    if top:
        b.box(0,-.042,.053,w,.104,.106,'Stone.Pearl')
        b.box(0,-.062,FLOOR-.111,w,.154,.222,'Wall.Ivory')
    return b.data('汇德 · 北翼双列方窗'+('浅灰冠带' if top else ''))

def tower_cap():
    b=Mesh()
    w=10.34; d=20.8
    b.box(0,0,1.051,w,d,2.102,'Wall.Ivory')
    b.box(0,0,.166,w+.174,d+.164,.192,'Wall.Light')
    for side in (-1,1):
        b.box(0,side*(d*.5+.088),.047,w*.622,.244,1.952,'Wall.Light')
        b.box(0,side*(d*.5+.213),.044,w*.57,.063,1.602,'Wall.Ivory')
        b.box(0,side*(d*.5+.245),.968,w*.635,.205,.146,'Stone.Pearl')
    layered_cap(b,0,0,2.019,w,d,.372)
    for side in (-1,1):
        for sy in (-1,1):
            b.box(side*4.373,sy*9.47,3.266,.773,1.103,1.11,'Wall.Ivory')
            b.box(side*4.373,sy*9.47,3.721,.994,1.32,.183,'Wall.Light')
        b.box(side*4.372,0,3.214,.724,.825,1.048,'Wall.Light')
        b.box(side*4.536,0,3.676,.442,19.64,.245,'Wall.Ivory')
    b.box(0,0,3.84,w+.625,d+.451,.272,'Wall.Light')
    layered_cap(b,0,0,3.918,w,d,.903)
    # 压顶以内是浅灰平屋面，前视上沿仅有一线赤陶压条。
    b.box(0,0,4.68,w+.533,d+.56,.133,'Tile.Red')
    b.box(0,0,4.751,w+.134,d+.187,.052,'Stone.Pearl')
    return b.data('双翼塔冠 · 虚层叠檐')

def highrise():
    group('05 汇德楼 · 四至十三层与双翼')
    b=Mesh()
    # 三层裙房之上八层标准层，再加通高蓝玻璃的两层冠部。
    b.box(0,177.3,(BELT+PODIUM)/2,43.76,17.59,BELT-PODIUM,'Wall.Reveal')
    b.box(0,177.32,(BELT+PODIUM)/2,18.81,18.63,BELT-PODIUM,'Glass.Span')
    cap=tower_cap()
    for side in (-1,1):
        x=side*27.20
        b.box(x,175.32,(BELT+PODIUM)/2,10.21,19.52,BELT-PODIUM,'Wall.Honey')
        b.box(side*21.91,175.6,(BELT+PODIUM)/2,.617,20.01,BELT-PODIUM,'Wall.Sand')
        for floor in range(8):
            z=PODIUM+FLOOR*floor
            place(wing_row(),'双翼三列窗 %02dF'%(floor+4),x,164.92,z)
            place(wing_north(floor==7),'双翼背窗 %02dF'%(floor+4),x,185.73,z,pi)
            place(office_row(),'标准层窗墙 %02dF'%(floor+4),side*15.59,167.902,z)
            for y in [166.10,175.31,184.55]:
                place(curtain(1.425,2,FLOOR,3),'翼塔侧窗',side*32.418,y,z,side*pi/2)
        # 窗带两侧是竖向槽口，收口条突出墙面。
        for y in [165.29,166.91,174.49,176.12,183.74,185.36]:
            b.box(side*32.374,y,(PODIUM+BELT)*.5,.185,.168,BELT-PODIUM,'Wall.Light')
        for y in (170.712,179.94):
            b.box(side*32.367,y,(PODIUM+BELT)*.5,.174,7.39,BELT-PODIUM,'Wall.Honey')
        place(cap,'汇德楼 · 双翼叠檐',x,175.32,BELT)
        for u in range(4):
            b.box(side*(9.44+u*4.10),167.79,(PODIUM+BELT)*.5,.562,.515,BELT-PODIUM,'Wall.Sand')
    for floor in range(8):
        z=PODIUM+FLOOR*floor
        place(curtain(18.34,14,FLOOR,floor%3),'主楼蓝幕墙 %02dF'%(4+floor),0,167.351,z)
    north_face(b)
    for y in [166.93]:
        for side in (-1,1):
            b.box(side*5.35,y,(PODIUM+BELT)*.5,.851,.922,BELT-PODIUM,'Wall.Light')
            b.box(side*5.35,y-.437 if y<180 else y+.437,(PODIUM+BELT)*.5,.59,.136,BELT-PODIUM,'Wall.Ivory')
    b.box(0,177.22,BELT+.35,44.53,20.14,.784,'Wall.Sand')
    b.box(0,177.22,BELT+.75,45.6,20.97,.258,'Tile.Grey')
    b.box(0,177.22,BELT+.973,45.19,20.2,.201,'Wall.Light')
    top=BELT+7.34
    b.box(0,177.3,BELT+4.04,43.48,17.78,6.341,'Glass.Recess')
    for z,idx in [(BELT+1.0,12),(BELT+4.17,13)]:
        for sy in (-1,1):
            place(curtain(35.64,26,3.17,idx%3),'通高冠部 %02dF'%idx,0,177.3+9.24*sy,z,pi if sy==1 else 0)
            for side in (-1,1):
                X=side*19.968
                b.box(X,177.31+sy*9.054,z+.471,4.26,.96,.958,'Wall.Sand')
                b.box(X,177.31+sy*9.054,z+3.002,4.26,.96,.339,'Wall.Honey')
                for u in [-1.86,1.86]:b.box(X+u,177.31+sy*9.054,z+1.81,.531,.96,2.059,'Wall.Honey')
                place(curtain(3.32,3,1.902,1),'冠部侧窗',X,177.31+sy*9.099,z+.946,pi if sy==1 else 0)
                place(curtain(8.71,7,3.17,1),'冠部端窗',side*21.965,177.31+sy*4.385,z,side*pi/2)
    for sy in (-1,1):
        for x in [-17.83,-14.37,-5.35,5.35,14.37,17.83]:
            w=.59 if abs(x)>16 else .85
            b.box(x,177.31+sy*9.66,BELT+4.08,w,.861,6.75,'Wall.Ivory')
            b.box(x,177.31+sy*9.66,top-.20,w+.25,1.16,.393,'Wall.Light')
    layered_cap(b,0,177.26,top,44.69,20.76,1.52)
    hip(b,0,177.26,top+.789,47.97,23.88,1.539,4.97,ribs=.298)
    for x in [-13.98,13.98]:
        b.box(x,177.5,top+2.467,4.85,6.35,.295,'Stone.Granite')
        for j in [-1,1]:
            b.box(x,177.48+j*1.33,top+3.004,3.49,1.99,.823,'Wall.Ivory')
            for t in [-1,1]:
                b.cyl(x+t*.768,177.48+j*1.33,top+3.44,.674,.07,'Metal.Frame',18)
                for k in range(3,7):
                    b.cyl(x+t*.768,177.48+j*1.33,top+3.458,k*.101,.03,'Metal.Zinc' if k%2 else 'Stone.Basalt',18)
    b.link('汇德楼 · 13层主体及屋面')

@lru_cache(None)
def skirt_front(narrow_side):
    """裙房端翼阔窗和四列竖窗，暖色墙垛比窗面前出 0.33 m。"""
    b=Mesh()
    w=18.8
    for i,(z,h) in enumerate([(0,4.08),(4.08,5.0),(9.08,4.83)]):
        m='Wall.Light' if i==0 else 'Wall.Honey'
        b.box(0,.276,z+.52,w,.56,1.04,m)
        b.box(0,.276,z+h-.401,w,.56,.802,m)
        wh=h-1.842
        if i==0:
            for j in range(4):
                x=(j-1.5)*4.467
                recess(b,x,0,z+1.047,3.59,wh,4,'Glass.Recess',m,.29)
            for j in range(5):
                x=(j-2)*4.467
                b.box(x,.259,z+1.04+wh/2,.784,.56,wh,m)
        else:
            # 左右翼以中轴镜像分配明暗开间。
            for j in range(4):
                x=narrow_side*(1.26+j*2.019)
                recess(b,x,.012,z+1.042,1.21,wh,1,'Glass.Window',m,.33)
            for j in range(5):
                x=narrow_side*(.248+j*2.019)
                b.box(x,.266,z+1.04+wh/2,.794,.56,wh,m)
            recess(b,-4.432*narrow_side,0,z+1.04,7.818,wh,8,'Glass.Window',m,.34,.585)
            b.box(-4.426*narrow_side,.063,z+.822,7.94,.264,.478,'Stone.Slate')
        for side in (-1,1):
            b.box(side*8.875,.25,z+h/2,1.059,.57,h,m)
        b.box(0,-.037,z+h-.111,w+.122,.186,.122,'Wall.Light' if not i else 'Wall.Sand')
    return b.data('裙房南北窗组 '+str(narrow_side))

def _shop_front(b):
    """立面坐标 u 向南、v 向东。门柱与卷帘导槽均在净宽以外。"""
    u=176.13-DOOR_Y
    b.box(0,.25,3.555,29.46,.54,1.05,'Wall.Light')
    left=-14.73
    for j in range(6):
        c=(j-2.5)*4.477 if j!=3 else u
        r=1.725 if j!=3 else DOOR_HALF
        b.box((c-r+left)/2,.25,1.515,c-r-left,.54,3.03,'Wall.Light')
        left=c+r
        if j==3:continue
        b.box(c,.25,.54,r*2,.54,1.08,'Wall.Light')
        glazed=0<j<5
        recess(b,c,.02,1.08,2*r,1.95,4,'Glass.Hall' if glazed else 'Glass.Window','Wall.Light',.299)
        if glazed:
            # 32 s 门旁黑框窗与细格防护栏。内返到瓷砖墙面。
            for sign in (-1,1):
                b.box(c+sign*(r-.024),.445,2.055,.048,.15,1.95,'Metal.Frame')
            for z in (1.105,3.005):
                b.box(c,.445,z,2*r,.15,.05,'Metal.Frame')
            for k in range(-7,8):
                if k%4:b.box(c+k*.212,.157,2.055,.014,.022,1.95,'Metal.Iron')
            b.box(c,.15,2.444,2*r,.024,.026,'Metal.Iron')
    b.box((left+14.73)/2,.25,1.515,14.73-left,.54,3.03,'Wall.Light')
    # 33.8 s 白色卷帘升至门头，保留露出的帘片、下封条和室内卷轴罩。
    for side in (-1,1):
        b.box(u+side*(DOOR_HALF+.05),.145,1.553,.10,.148,2.926,'Metal.Zinc')
        b.box(u+side*(DOOR_HALF+.038),.059,1.553,.063,.026,2.926,'Metal.Aluminium')
        b.box(u+side*(DOOR_HALF+.013),.36,1.543,.026,.314,2.91,'Metal.White')
    b.box(u,.19,(3.04+SHUTTER)/2,3.64,.079,3.04-SHUTTER,'Metal.Aluminium')
    for j in range(7):
        b.box(u,.19,SHUTTER+.057+j*.057,3.616,.102,.05,'Metal.White')
    b.box(u,.19,SHUTTER+.017,3.62,.117,.034,'Metal.Frame')
    b.box(u,.66,3.128,3.93,.369,.403,'Metal.White')
    b.box(u,.834,2.946,3.92,.057,.053,'Metal.Zinc')

@lru_cache(None)
def skirt_side(sign,shop=False):
    b=Mesh()
    for i,(z,h) in enumerate([(0,4.08),(4.08,5.0),(9.08,4.83)]):
        if shop and i==0:
            _shop_front(b)
            continue
        m='Wall.Light' if not i else 'Wall.Honey'
        b.box(0,.25,z+.54,29.46,.53,1.08,m)
        b.box(0,.25,z+h-.528,29.46,.53,1.056,m)
        wh=h-2.13
        for col in (-1,1):
            b.box(col*14.163,.28,z+h*.5,1.121,.623,h,m)
        # U18 可见南段水平条窗，北段竖向高窗。
        if i==0:
            for j in range(6):
                x=(j-2.5)*4.477
                recess(b,x,.02,z+1.08,3.45,wh,4,'Glass.Window',m,.299)
                if j!=5:b.box(x+2.239,.24,z+1.08+wh*.5,1.003,.586,wh,m)
        else:
            b.box(-sign*7.17,.25,z+1.57,13.46,.549,1.012,m)
            recess(b,-sign*7.17,0,z+2.069,9.45,wh-1.,7,'Glass.Window',m,.205)
            for x in (-13.08,-1.374):
                b.box(sign*x,.221,z+h*.5,2.371,.574,h,m)
            for j in range(6):
                x=.978+j*2.22
                recess(b,sign*x,.011,z+1.071,1.247,wh,1,'Glass.Window',m,.299,.63)
                b.box(sign*(x+1.12),.25,z+1.079+wh*.5,.944,.532,wh,m)
            b.box(sign*.097,.221,z+h*.5,.59,.58,h,m)
    return b.data('小卖部 · 西窗与卷帘' if shop else '裙房端墙 · 条窗与高窗 '+str(sign))

def _west_layer(b,w,d,lo,hi,m):
    # 同时切开裙房结构体、板岩基座和花岗岩勒脚。首层以外沿用原端翼剖面。
    west,east=-46.2-w/2,-46.2+w/2
    def strip(x0,x1,y0,y1):
        b.box((x0+x1)/2,(y0+y1)/2,(lo+hi)/2,x1-x0,y1-y0,hi-lo,m)
    strip(west,east,176.13-d/2,SHOP_S)
    strip(west,east,SHOP_N,176.13+d/2)
    strip(SHOP_E,east,SHOP_S,SHOP_N)
    if west<SHOP_W:
        strip(west,SHOP_W,SHOP_S,DOOR_Y-DOOR_HALF)
        strip(west,SHOP_W,DOOR_Y+DOOR_HALF,SHOP_N)

@lru_cache(None)
def fluted(height,r):
    """B/#158、165、175、189。柱身截面逐槽内凹，窄平棱隔开，圆线脚收头。"""
    b=Mesh()
    section=[]
    for i in range(28):
        for t,depth in ((-.42,0),(-.32,.032),(-.18,.051),(0,.058),(.18,.051),(.32,.032),(.42,0)):
            a=(i+t)*2*pi/28
            section.append((r*(1-depth)*cos(a),r*(1-depth)*sin(a)))
    # 两端埋入圆脚和柱头，避免给凹多边形加大面积三角扇。
    b.loft([pt(p,.044) for p in section],[pt(p,height-.43) for p in section],'Wall.Light',False)
    b.cyl(0,0,.026,r*1.025,.052,'Stone.Marble',56)
    for lo,hi,a,c in ((.44,.365,1.02,1.08),(.365,.303,1.12,1.12),
                      (.303,.23,1.08,1.17),(.23,.157,1.23,1.23),
                      (.157,.082,1.18,1.31),(.082,0,1.34,1.34)):
        b.cyl(0,0,height-(lo+hi)/2,r*a,lo-hi,'Wall.Ivory',56,r*c)
    return b.data('汇德 · 凹槽圆柱 %.2f'%height)

def podium():
    group('04 汇德楼 · 三层裙房和外廊')
    b=Mesh()
    for side in (-1,1):
        x=side*46.20
        if side<0:
            _west_layer(b,17.649,28.49,-.005,SHOP_TOP,'Wall.Sand')
            b.box(x,176.13,(13.905+SHOP_TOP)/2,17.649,28.49,13.905-SHOP_TOP,'Wall.Sand')
        else:b.box(x,176.13,6.95,17.649,28.49,13.91,'Wall.Sand')
        # 四面窗套和墙角完整收口
        place(skirt_front(side),'南向宽窗',x,161.41,0)
        place(skirt_front(-side),'北向宽窗',x,190.85,0,pi)
        place(skirt_side(side,side<0),'外端翼高窗',side*55.6,176.13,0,side*pi/2)
        place(skirt_side(-side),'内端翼高窗',side*36.8,176.13,0,-side*pi/2)
        for sx in (-1,1):
            for sy in (-1,1):
                b.box(x+sx*9.295,176.13+sy*14.58,6.974,.294,.36,13.95,'Wall.Light')
                b.cyl(x+sx*9.061,176.13+sy*14.793,6.99,.063,13.85,'Wall.Light',8)
        for z,a,h,m in [(.22,.3,.44,'Stone.Slate'),(.532,.46,.18,'Stone.Granite'),(4.099,.14,.142,'Wall.Light'),
                        (13.86,.18,.264,'Wall.Sand')]:
            if side<0 and z<1:_west_layer(b,18.8+a,29.46+a,z-h/2,z+h/2,m)
            else:b.box(x,176.13,z,18.8+a,29.46+a,h,m)
        layered_cap(b,x,176.13,13.88,18.98,29.632,.913)
        hip(b,x,176.13,14.638,20.917,31.524,1.202,3.109,ribs=.261)
        # U18 端翼底层遮阳雨篷，斜撑与檐口。
        for j in range(3):
            yy=DOOR_Y+(j-2)*4.477 if side<0 else 166.94+j*4.47
            x0=side*55.628
            x1=side*56.59
            b.patch([(x0,yy-1.86,3.459),(x1,yy-1.86,3.05),(x1,yy+1.86,3.05),(x0,yy+1.86,3.459)],'Red.Grille')
            b.box(x1,yy,2.963,.045,3.725,.179,'Red.Rib')
            for k in (-1.77,0,1.77):
                b.beam((x0,yy+k,3.428),(x1,yy+k,3.03),.037,.044,'Metal.Frame')
                b.tube((x0,yy+k,2.704),(x1-.168*side,yy+k,3.081),.021,'Metal.Iron',6)
                if side<0:
                    for zz in (2.704,3.428):b.box(-55.615,yy+k,zz,.066,.087,.124,'Metal.Frame')
        if side<0:
            # 图 06、10：三跨雨篷下连续的暗红折边，金属压缝与明装落水管。
            b.box(-56.613,DOOR_Y-4.477,2.974,.045,12.695,.195,'Red.Rib')
            for yy in (DOOR_Y-6.7155,DOOR_Y-2.2385):
                b.patch([(-55.628,yy-.38,3.459),(-56.59,yy-.38,3.05),
                         (-56.59,yy+.38,3.05),(-55.628,yy+.38,3.459)],'Red.Grille')
            for k in range(27):
                yy=DOOR_Y+1.838-k*.486
                b.beam((-55.634,yy,3.466),(-56.594,yy,3.057),.017,.018,'Red.Rib')
            for yy in (DOOR_Y+1.766,DOOR_Y-10.713):
                b.tube((-56.58,yy,2.918),(-55.87,yy,2.73),.048,'Metal.Zinc',10)
                b.tube((-55.87,yy,2.73),(-55.87,yy,.108),.048,'Metal.Zinc',10)
                nav.disk('西翼雨篷落水管',-55.87,yy,.05,0,2.74)
        # 天沟、内置浅色设备坪和可见女儿墙压顶
        for sy in (-1,1):
            b.box(x,176.13+sy*12.417,16.018,14.57,.183,.386,'Wall.Light')
            b.box(x,176.13+sy*12.417,16.23,14.68,.253,.085,'Stone.Granite')
            b.box(x+sy*7.13,176.13,16.018,.181,24.684,.386,'Wall.Light')
            b.box(x+sy*7.13,176.13,16.23,.256,24.706,.085,'Stone.Granite')
        for j in range(4):
            y=179.98+1.589*j
            b.box(x+3.41*side,y,16.35,3.01,1.2,.821,'Stone.Pearl')
            for k in range(7):
                b.box(x+side*4.921,y,16.084+k*.086,.046,1.121,.033,'Stone.Slate')
            for k in (-1,1):
                b.cyl(x+3.41*side+k*.698,y,16.775,.478,.053,'Metal.Frame',14)
                b.cyl(x+3.41*side+k*.698,y,16.819,.283,.036,'Metal.Zinc',14)
        nav.block('汇德楼裙房侧翼',x,176.13,18.94,29.56,SHOP_TOP if side<0 else -.3,16.28)
    # 退后的裙房主墙。底层门廊由前到后可走至内厅，不能横穿封闭翼。
    b.box(0,178.42,2.039,73.96,21.26,4.078,'Wall.Light')
    b.box(0,178.42,.283,74.36,21.86,.566,'Stone.Slate')
    b.box(0,178.42,.581,74.61,22.02,.114,'Stone.Pearl')
    b.box(0,181.1,9.02,73.96,15.93,9.928,'Wall.Honey')
    for side in (-1,1):
        b.box(side*20.19,170.93,9.12,33.92,5.12,10.09,'Wall.Sand')
        nav.block('汇德楼主墙',side*20.014,178.26,33.707,21.81,-1,53.95)
        for j in range(5):
            x=side*(15.791+4.52*j)
            recess(b,x,167.297,.968,3.64,2.326,3,'Glass.Recess','Wall.Light')
            recess(b,x,167.834,4.97,3.677,3.051,3,'Glass.Window','Wall.Honey',.38,.677)
            for k in (-1,1):
                recess(b,x+k*1.052,167.855,10.14,1.23,2.85,1,'Glass.Window','Wall.Honey',.369,.658)
            for z in (4.08,9.139):
                b.box(x,167.832,z+.213,4.602,1.067,.572,'Wall.Honey')
        # 长檐下开敞外廊和层间栏板
        for z,h,m in [(3.852,.39,'Wall.Light'),(4.064,.109,'Stone.Pearl'),(8.87,.423,'Wall.Sand'),
                      (9.157,.145,'Wall.Honey'),(13.68,.47,'Wall.Honey')]:
            b.box(side*25.04,165.984,z,23.79,5.252,h,m)
        for j in range(7):
            x=side*(13.824+j*3.724)
            b.box(x,165.984,6.519,.438,3.819,5.245,'Wall.Honey')
            b.box(x,165.984,11.381,.45,3.819,4.681,'Wall.Honey')
        for j in range(3):
            x=side*(19.41+7.448*j)
            place(fluted(9.54,.4165),'裙房外廊凹槽圆柱',x,163.82,4.1)
            nav.disk('裙房外廊柱',x,163.82,.427,4.1,13.64)
        for z in (4.211,5.032):
            b.box(side*24.79,163.209,z,23.135,.074,.067,'Metal.Frame')
        for j in range(98):
            b.box(side*(13.352+.234*j),163.21,4.619,.021,.032,.82,'Metal.Frame')
        b.box(side*25.092,165.372,2.039,23.43,3.884,4.08,'Wall.Light')
        for j in range(5):
            x=side*(15.937+4.5*j)
            pane(b,x,163.39,.92,3.37,2.122,4,'Glass.Recess')
        b.box(side*25.12,163.43,.29,23.67,.464,.58,'Stone.Slate')
        nav.block('外廊底层',side*25.12,165.826,23.67,5.005,-.4,4.15)
    for j in range(16):
        for k,(z,h) in enumerate([(.947,2.326),(4.995,3.028),(10.109,2.776)]):
            x=(j-7.5)*4.534
            place(back_window(h),'裙房背窗',x,189.51,z,pi)
    for z,h,w,m in [(4.025,.27,74.62,'Wall.Light'),(9.06,.36,74.22,'Wall.Sand'),(13.83,.315,74.57,'Wall.Light')]:
        b.box(0,189.207,z,w,1.027,h,m)
    b.box(0,176.299,13.852,74.6,25.938,.497,'Wall.Light')
    # 沿外廊的低矮赤陶坡面，中央塔身从中穿出
    for sy,y in ((-1,164.145),(1,188.847)):
        b.box(0,y,14.052,75.092,4.693,.264,'Tile.Grey')
        hip(b,0,y,14.232,75.133,4.823,.697,2.071,ribs=.297)
    b.link('裙房 · 双侧外廊女儿墙')
    nav.block('汇德楼内厅北墙',0,181.067,6.46,16.001,-.5,53.2)

@lru_cache(None)
def back_window(h):
    b=Mesh()
    recess(b,0,0,0,3.37,h,4,'Glass.Window','Wall.Light' if h<2.4 else 'Wall.Honey',.289)
    return b.data('裙房 · 背窗')

def portico():
    group('06 汇德楼 · 双排圆柱门廊')
    b=Mesh()
    for x in COLS:
        place(fluted(6.521,.532),'主门廊凹槽圆柱',x,159.81,LANDING)
        nav.disk('门廊柱础',x,159.81,.546,LANDING,10.601)
        place(fluted(10.601-HALL,.532),'上平台凹槽圆柱',x,167.26,HALL)
        nav.disk('门厅壁柱',x,167.26,.546,HALL,10.601)
    for j in range(5):
        nav.opening('汇德楼柱间 '+str(j+1),(COLS[j]+.546,159.81),(COLS[j+1]-.546,159.81),LANDING,6.442)
    for z,w,d,h,m in [(10.707,27.536,10.745,.295,'Wall.Light'),(10.981,27.853,10.891,.252,'Stone.Basalt'),
                      (11.371,27.73,10.756,.539,'Stone.Slate'),(11.715,27.892,10.89,.147,'Tile.Grey')]:
        b.box(0,163.874,z,w,d,h,m)
    for x in (-10.08,-5.04,0,5.04,10.08):
        b.cyl(x,162.82,10.549,.211,.041,'Light.Cornice',14)
    for side in (-1,1):
        # 入口及内厅随上平台抬高，门扇仍贴墙，原净高、平面和北墙不动。
        for x in (5.648,10.657):
            recess(b,x*side,167.817,HALL+.031,4.2,4.18,4,'Glass.Recess','Stone.Pearl',.228,.728)
        b.box(side*GAP,169.265,HALL+2.083,.138,2.671,4.159,'Glass.Window')
        b.box(side*GAP,169.315,HALL+.125,.157,2.734,.125,'Metal.Frame')
        b.box(side*GAP,169.315,HALL+4.079,.157,2.734,.116,'Metal.Frame')
        b.box(side*GAP,170.636,HALL+2.11,.167,.101,4.267,'Metal.Frame')
        b.box(side*3.025,170.32,HALL+1.371,.071,.104,1.449,'Gold.Letters')
    head=HALL+4.136
    b.box(0,168.101,(10.63+head)/2,6.487,.218,10.63-head,'Glass.Recess')
    for j in range(-3,4):b.box(1.018*j,167.946,(10.63+head)/2,.071,.122,10.63-head,'Metal.Frame')
    b.box(0,(LOBBY+173.414)/2,(HALL+LANDING)/2,6.446,173.414-LOBBY,HALL-LANDING,POLISHED)
    b.box(0,172.99,HALL+2.78,6.21,.158,5.68,'Stone.Slate')
    b.box(0,172.873,HALL+2.347,4.271,.09,1.845,'Stone.Marble')
    lettering('汇德楼',0,172.768,HALL+2.4,2.91,.929,.061,'Gold.Bronze')
    nav.opening('汇德楼门厅',(-3.013,LOBBY),(3.013,LOBBY),HALL,4.017)
    nav.deck('内厅','landing',rect(0,(LOBBY+173.1385)/2,6.26,173.1385-LOBBY),HALL)
    # 门廊二层观景排窗及两侧窗
    b.box(0,164.278,13.841,26.593,9.966,4.097,'Wall.Honey')
    for j in range(10):
        x=(j-4.5)*2.304
        recess(b,x,158.732,11.89,1.581,2.931,1,'Glass.Sky' if j%4 else 'Glass.Curtain','Wall.Honey',.257,.633)
    for j in range(11):
        b.box((j-5)*2.304,159.082,13.29,.651,.695,3.096,'Wall.Honey')
    for side in (-1,1):
        b.box(side*12.593,159.109,13.759,1.925,.771,4.02,'Wall.Honey')
        for j in range(3):
            place(side_door_window(),'廊顶侧窗',side*13.572,160.858+j*2.394,11.915,side*pi*.5)
    b.box(0,159.118,15.461,27.145,.901,1.319,'Wall.Honey')
    for j in range(6):
        b.box(0,158.65,14.999+j*.159,26.962,.049,.019,'Wall.Seam')
    layered_cap(b,0,163.779,15.951,27.19,10.057,.702)
    hip(b,0,163.77,16.745,28.794,11.59,2.55,4.166,mat='Tile.Red',ribs=.188)
    for x in (-4.95,0,4.95):
        for u in [-.47,.47]:
            b.beam((x+u,158.51,17.064),(x+u,159.236,19.142),.057,.079,'Gold.Bronze')
            b.beam((x+u,159.136,18.867),(x+u,161.15,18.64),.051,.064,'Metal.Frame')
    b.link('汇德楼 · 门厅、上层观景窗和前檐')
    # 下缘贴近檐瓦，字顶向后微倾。居中对准六柱门廊的中跨。
    label=lettering('汇德楼',0,158.736,18.328,12.21,2.133,.197,'Gold.Letters',spacing=2.42)
    label.rotation_euler.x=-.336

@lru_cache(None)
def side_door_window():
    b=Mesh()
    recess(b,0,0,0,1.338,2.778,1,'Glass.Window','Wall.Honey',.175)
    return b.data('廊顶侧窗')

def stairs():
    b=Mesh()
    run=.348
    rise=LANDING/24
    base=STAIRS
    faces=[]
    lines=[[],[]]
    for j in range(25):
        landing=j==12
        k=j if j<=12 else j-1
        h=rise*(k if landing else k+1)
        w=32.82-9.92*min(k/11,1) if k<12 else (22.90 if landing else 18.891)
        d=1.043 if landing else run
        m='Stone.Pearl' if not landing else 'Stone.Granite'
        poly=rect(0,base+d/2,w,d)
        b.prism(poly,.0,h,m)
        faces.append([pt(p,h) for p in poly])
        b.box(0,base+.045,h-.015,w+.027,.088,.033,'Stone.Marble')
        for i in range(-int(w/2.552),int(w/2.552)+1):
            x=1.261*i
            # 立缝压条全厚留在踢面以内，避免上一级的顶边悬到下一级。
            b.box(x,base+.0009,h-.086,.009,.0015,.165,'Stone.Granite')
            b.box(x,base+d/2,h+.002,.009,d-.009,.004,'Stone.Granite')
        for i,side in enumerate((-1,1)):
            lines[i].append((side*(w/2-.28),base+.069,h))
        base+=d
    nav.surface('汇德楼 · 廿四级大台阶','stairs',faces)
    for i,side in enumerate((-1,1)):
        line=lines[i]
        for seq in (line[0:13],line[13:]):
            for j,(p,q) in enumerate(zip(seq,seq[1:])):
                b.beam(pt(p,p[2]-.158),pt(q,q[2]-.158),.43,.55,'Stone.Slate')
                b.beam(pt(p,p[2]+.13),pt(q,q[2]+.13),.46,.067,'Stone.Pearl')
        for j in (0,12,13,24):
            x,y,z=line[j]
            b.box(x,y,z*.5+.23,.516,.483,z+.46,'Stone.Slate')
            b.box(x,y,z+.462,.557,.548,.052,'Stone.Pearl')
        # B/#162、184：室外仅留石梯帮及转角压顶。
        x=side*10.631
        b.box(x,STAIRS+4.746,1.328,2.388,1.237,2.656,'Stone.Slate')
        b.box(x,STAIRS+4.746,2.69,2.489,1.301,.078,'Stone.Pearl')
        nav.barrier('大台阶石护墙',[p[:2] for p in line],.218,-.2,5.1)
        # 临空边不能从地面横穿到高台。
        nav.barrier('门廊前缘',[(side*9.31,base),(side*13.462,base),(side*13.462,159.88)],.116,-.1,4.94)
        nav.barrier('门廊侧缘',[(side*13.462,163.28),(side*13.462,LOBBY)],.134,-.1,HALL+1.)
        b.box(side*11.424,base+.109,LANDING+.207,4.07,.218,.414,'Stone.Slate')
        b.box(side*11.424,base+.109,LANDING+.446,4.082,.249,.064,'Stone.Pearl')
    # 入口平台前自人行道至第一踏面用整石收边，不留草缝。
    apron=[(-16.626,147.112),(16.626,147.513),(16.626,STAIRS),(-16.626,STAIRS)]
    curb=Mesh()
    curb.prism(apron,-.124,.026,'Stone.Granite')
    for j in range(26):
        p=mix(apron[0],apron[1],(j+.5)/26)
        curb.box(p[0],(p[1]+STAIRS)/2,.030,1.259,STAIRS-p[1]-.033,.008,'Stone.Pearl')
    curb.link('大台阶前铺石')
    nav.deck('大台阶前铺石','landing',apron,.034)
    # B/#168、170、175。坡顶横向通道完整保留，第二跑从坡口北缘以后起步。
    face=rect(0,(base+INNER_Y)/2,26.924,INNER_Y-base)
    b.prism(face,-.186,LANDING-.052,'Stone.Slate')
    b.prism(face,LANDING-.052,LANDING,POLISHED)
    nav.deck('门廊平台','landing',face,LANDING)
    for i in range(-14,15):
        b.flat(rect(i*.9,(base+INNER_Y)/2,.006,INNER_Y-base),LANDING+.002,'Paving.Joint')
    for i in range(1,6):
        b.flat(rect(0,base+i*(INNER_Y-base)/6,26.924,.006),LANDING+.001,'Paving.Joint')
    faces=[]
    b.box(0,(INNER_Y+LOBBY)/2,(LANDING-.186)/2,26.924,LOBBY-INNER_Y,LANDING+.186,'Stone.Slate')
    for j in range(INNER_N):
        y=INNER_Y+j*INNER_RUN
        top=LANDING+(j+1)*(HALL-LANDING)/INNER_N
        tread=rect(0,y+INNER_RUN/2,26.924,INNER_RUN)
        b.prism(tread,LANDING,top,POLISHED)
        b.box(0,y-.008,top-.017,26.924,.016,.034,POLISHED)
        faces.append([pt(p,top) for p in tread])
    nav.surface('汇德楼门廊内石阶','stairs',faces)
    upper=rect(0,(INNER_TOP+LOBBY)/2,26.924,LOBBY-INNER_TOP)
    b.prism(upper,LANDING,HALL,POLISHED)
    nav.deck('汇德楼门厅上平台','landing',upper,HALL)
    for side in (-1,1):
        # 两侧抵退入的窗下墙，中间只接内厅，不叠铺行走面。
        b.box(side*(13.462+GAP)/2,(LOBBY+168.37)/2,(LANDING+HALL)/2,
              13.462-GAP,168.37-LOBBY,HALL-LANDING,POLISHED)
    # B/#170：仅内阶两端有银色侧栏，避开弧坡廊口。
    for side in (-1,1):
        x=side*13.36
        for j in range(INNER_N+1):
            y=INNER_Y+j*INNER_RUN
            z=LANDING+(HALL-LANDING)*j/INNER_N
            b.cyl(x,y,z+.465,.024,.95,'Steel.Brushed',10)
        b.tube((x,INNER_Y,LANDING+.93),(x,INNER_TOP,HALL+.93),.04,'Steel.Brushed',12)
        b.tube((x,INNER_TOP,HALL+.93),(x,LOBBY,HALL+.93),.04,'Steel.Brushed',12)
        b.cyl(x,LOBBY,HALL+.465,.024,.95,'Steel.Brushed',10)
    b.link('汇德楼 · 廿四级外阶、抛光门廊与十一内阶')
    nav.routes({'汇德楼大台阶经门廊内阶入厅':[(0,147.65),(0,161.58),(0,170.81)]})
    nav.teleport('汇德楼前',(-6.9,142.83,0),(0,166.6,12.374))
    nav.teleport('汇德楼门廊',(0,161.58,LANDING),(0,111,3.377))

def ramp(sign):
    # V01_f02 与 5f750b74：从横街向北起坡，到门廊侧口水平切入。
    # 左右各一段椭圆四分弧，曲率始终同号。横断面按解析法线偏置。
    n=64
    rx,ry=30.038,11.62
    line=[]
    edges=[[],[]]
    for j in range(n+1):
        t=.5*pi*j/n
        x,y=sign*(13.462+rx*cos(t)),149.96+ry*sin(t)
        line.append((x,y))
        dx,dy=-sign*rx*sin(t),ry*cos(t)
        k=1.7/(dx*dx+dy*dy)**.5
        edges[0].append((x-k*dy,y+k*dx))
        edges[1].append((x+k*dy,y-k*dx))
    b=Mesh()
    d=lengths(line)
    L,e=d[-1],2.35
    def level(t):
        u=t*t/(2*e) if t<e else L-e-(L-t)**2/(2*e) if t>L-e else t-e/2
        return .018+(LANDING-.018)*u/(L-e)
    z=[level(t) for t in d]
    faces=[]
    title='汇德楼'+('西坡道' if sign<0 else '东坡道')
    course=0
    for i in range(1,len(line)):
        quad=[pt(edges[0][i-1],z[i-1]),pt(edges[1][i-1],z[i-1]),
              pt(edges[1][i],z[i]),pt(edges[0][i],z[i])]
        faces.append(quad)
        b.loft([pt(p,p[2]-.377) for p in quad],quad,'Stone.Slate',False)
        # B/#164–167：原三角面作灰缝底，按弧长细分横排，错半砖并裁掉两侧余料。
        b.patch(quad[:3],'Paving.Joint')
        b.patch([quad[0],quad[2],quad[3]],'Paving.Joint')
        b.patch([pt(p,p[2]-.377) for p in quad[::-1]],'Stone.Basalt')
        rows=max(1,round((d[i]-d[i-1])/.30))
        for j in range(rows):
            alpha,beta=(j+.014)/rows,(j+.986)/rows
            p,q=mix(quad[0],quad[3],alpha),mix(quad[1],quad[2],alpha)
            u,v=mix(quad[0],quad[3],beta),mix(quad[1],quad[2],beta)
            for k in range(6+course%2):
                left=(k-.5*(course%2))/6
                lo,hi=max(0,left)+.0013,min(1,left+1/6)-.0013
                tile=[mix(p,q,lo),mix(p,q,hi),mix(u,v,hi),mix(u,v,lo)]
                b.patch([pt(t,t[2]+.004) for t in tile],'Stone.HuideGrip')
            course+=1
        if i%8==0 and i<n and z[i]>.51:
            x,y=line[i]
            a=atan2(y-line[i-1][1],x-line[i-1][0])
            b.box(x,y,(z[i]-.274)/2,.424,2.517,z[i]-.274,'Stone.Slate',a)
        for edge in edges:
            p=pt(edge[i-1],z[i-1]);q=pt(edge[i],z[i])
            b.beam(pt(p,p[2]-.039),pt(q,q[2]-.039),.163,.617,'Stone.Slate')
            b.beam(pt(p,p[2]+.284),pt(q,q[2]+.284),.199,.057,'Stone.Pearl')
            for k in (.431,1.105):
                b.tube(pt(p,p[2]+k),pt(q,q[2]+k),.039 if k>1 else .022,'Steel.Brushed',10)
            count=max(1,round(dist(p,q)/.209))
            for j in range(count):
                v=mix(p,q,j/count)
                b.box(v[0],v[1],v[2]+.687,.049 if not j else .02,.051 if not j else .022,.867,'Steel.Brushed')
    for edge in edges:
        x,y=edge[-1]
        b.cyl(x,y,LANDING+.687,.029,.867,'Steel.Brushed',10)
    for edge in edges:nav.barrier(title+'护栏',edge,.107,-.51,LANDING+1.16)
    foot=rect(sign*43.5,148.105,3.61,3.71)
    b.prism(foot,-.064,z[0],'Stone.Granite')
    nav.deck(title+'接街石','landing',foot,z[0])
    nav.opening(title+'下口',edges[0][0],edges[1][0],z[0],8.2)
    nav.opening(title+'廊口',edges[0][-1],edges[1][-1],LANDING,6.38)
    nav.surface(title,'ramp',faces)
    nav.info.setdefault('ramps',[]).append(dict(name=title,width=nav.metric(3.40),length=nav.metric(d[-1]),
                                rise=nav.metric(LANDING-z[0]),centerline=nav.path3([pt(p,h) for p,h in zip(line,z)])))
    b.link(title+' · 弧形架空板及双面护墙')
    nav.teleport(title+'入口',(*line[0],z[0]),(*line[21],2.75))
    lead=(sign*43.5,140.6)
    route=[lead,*line,(0,161.58),(0,170.81)]
    nav.routes({title+'横街上行入厅':route,
                title+'内侧通行':[mix(p,q,.34) for p,q in zip(line,edges[0 if sign>0 else 1])],
                title+'外侧通行':[mix(p,q,.34) for p,q in zip(line,edges[1 if sign>0 else 0])]})
    nav.upper_routes({title+'内厅下行至横街':route[::-1]},HALL)

def forecourt():
    b=Mesh()
    for side in (-1,1):
        # 斜收的双弧花池，临街一侧铺条石，球树沿坡道内缘递进。
        back=[];front=[]
        for j in range(33):
            t=.245+1.16*j/32
            back.append((side*(13.462+26.56*cos(t)),149.96+8.85*sin(t)))
            front.append((side*(13.462+26.56*cos(t)),149.96+2.61*sin(t)))
        bed=front+back[::-1]
        b.prism(bed,-.056,.183,'Grass.Shade')
        nav.poly('汇德楼弧形花池',bed,-.06,.724)
        for p,q in zip(bed,[*bed[1:],bed[0]]):
            b.beam(pt(p,.113),pt(q,.113),.158,.244,'Stone.Pearl')
        for j,p in enumerate(front):
            if j<5 and j%2:continue
            place(bush('Leaf.Moss'),'弧形绿篱',p[0],p[1]+.61,.16,j*.78,(.91,1.01,.813))
        for j,t in enumerate((.57,.927,1.241)):
            x,y=side*(13.462+26.56*cos(t)),149.96+5.92*sin(t)
            k=(.918,1.017,1.079)[j]
            place(topiary(j%2),'弧内桂树',x,y,.183,side*.51*j,(k,k,k))
            nav.disk('弧内桂树',x,y,.215,.16,3.59)
            for i in range(5):
                place(bush('Leaf.Olive'),'树下地被',x+.84*cos(1.257*i),y+.84*sin(1.257*i),.172,i,(.95,.95,.69))
        for x,y,r in [(21.08,154.38,.66),(31.31,153.77,.87),(32.48,153.69,.48)]:
            b.ball(side*x,y,.21,r,'Stone.Silt',9,5,(1.13,.81,.96))
        # 旗台两侧的花树方池
        b.box(side*25.8,126.412,.133,5.788,5.98,.264,'Stone.Pearl')
        b.box(side*25.8,126.412,.284,5.502,5.725,.092,'Grass.Lawn')
        tree(side*25.8,126.412,.295,1.107,4+side,False)
        for i in range(4):
            place(bush('Leaf.Olive',True),'方池花簇',side*25.8+2.07*cos(i*pi/2),126.412+2.07*sin(i*pi/2),.282,i)
        # 端翼前的低绿篱，和坡道口错开。
        for j in range(13):
            x=side*(39.83+.99*j)
            place(bush('Leaf.Olive'),'裙房南侧绿篱',x,160.365,.015,.97*j,(1.21,.96,.982))
        tree(side*54.673,160.66,.003,.96,2+side,False)
        # 两组低位分叉灯给弧坡入口和楼梯翼墙补光，避开中跨和路缘。
        for x in (18.54,39.04):
            lamp(side*x,149.89,0,side*.19,.794)
        # 入口两侧绿篱外的校园公示牌，金属框、两格斜顶与照明。
        for i in (-1,1):
            x=side*30.82+i*1.32
            b.cyl(x,149.83,1.085,.062,2.17,'Metal.Iron',8)
            b.cyl(x,149.83,.071,.123,.143,'Metal.Frame',8)
        b.box(side*30.82,149.837,1.208,2.633,.132,1.361,'Metal.Iron')
        b.box(side*30.82,149.752,1.817,2.411,.061,.061,'Gold.Bronze')
        for i in (-1,1):
            x=side*30.82+i*.639
            b.box(x,149.763,1.157,1.186,.064,1.054,'Stone.Marble')
            b.box(x,149.725,1.55,1.142,.023,.197,'Red.Grille')
            for k in range(9):
                b.box(x,149.726,.785+.072*k,.979,.023,.019,'Stone.Granite')
        hip(b,side*30.82,149.806,2.074,3.204,.877,.257,ribs=.151)
        nav.block('公示牌',side*30.82,149.83,2.87,.208,-.16,2.21)
        nav.block('花池',side*25.8,126.412,5.788,5.98,0,.356)
    # 保留 U18 四株桂花。篱带内收至步道边，卷帘前留通往西路的硬地。
    for i,y in enumerate((164.58,169.56,178.68,184.50)):
        x=-58.11
        b.box(x,y,.037,1.38,3.57,.13,'Stone.Pearl')
        b.box(x,y,.093,1.24,3.42,.06,'Grass.Shade')
        tree(x+.161*cos(i),y,.11,1.04-.07*sin(i),i+5,False)
        for j in (-1,0,1):
            place(bush('Leaf.Olive'),'西翼绿篱',x,y+1.086*j,.112,1.47*j,(.94,.94,.87))
        nav.block('汇德楼西翼绿篱',x,y,1.38,3.57,-.03,.732)
    b.link('汇德楼 · 台阶侧花池')

def _shop_room():
    b=Mesh()
    def block(label,x0,x1,y0,y1,low=-.3,high=SHOP_TOP):
        nav.block(label,(x0+x1)/2,(y0+y1)/2,x1-x0,y1-y0,low,high)
    block('汇德楼西翼南端',-55.83,-36.57,161.17,SHOP_S)
    block('汇德楼西翼北端',-55.83,-36.57,SHOP_N,191.09)
    block('汇德楼西翼内墙',SHOP_E,-36.57,SHOP_S,SHOP_N)
    a,c=DOOR_Y-DOOR_HALF,DOOR_Y+DOOR_HALF
    for south,north in ((SHOP_S,a),(c,SHOP_N)):
        block('小卖部窗间墙',-55.83,SHOP_W,south,north)
    block('小卖部卷帘下沿',-55.48,-55.35,a,c,SHUTTER)
    nav.opening('汇德楼西侧小卖部入口',(-55.41,c),(-55.41,a),SHOP_F,SHUTTER-SHOP_F)
    room=rect((SHOP_W+SHOP_E)/2,176.13,SHOP_E-SHOP_W,SHOP_N-SHOP_S)
    title='汇德楼西侧小卖部'
    nav.info['zones'].append(dict(name=title,title=title,polygon=nav.path2(room)))
    # 接西路红色步道、磨边过门石和室内亮面方砖。地坪结构面在砖面下 4 mm。
    for name,x0,x1,d,h,m in [('西路接铺',-58.99,-55.83,5.44,.036,'Stone.Pearl'),
                             ('过门石',-55.83,SHOP_W,c-a,SHOP_F,'Stone.Granite')]:
        p=rect((x0+x1)/2,DOOR_Y,x1-x0,d)
        b.prism(p,-.03,h,m)
        nav.deck('小卖部'+name,'paving',p,h)
    for i in range(1,5):
        b.flat(rect(-58.99+i*.632,DOOR_Y,.008,5.44),.037,'Paving.Joint')
    for i in range(-3,4):
        b.flat(rect(-57.41,DOOR_Y+i*.68,3.16,.009),.0375,'Paving.Joint')
    for x in (-55.78,-55.73,-55.68,-55.15):
        b.flat(rect(x,DOOR_Y,.018,c-a),SHOP_F+.001,'Metal.Zinc')
    b.prism(room,-.014,SHOP_F-.004,'Paving.Joint')
    nav.deck(title+'地砖','landing',room,SHOP_F)
    for i in range(22):
        for j in range(30):
            b.flat(rect(SHOP_W+.30+.60*i,SHOP_S+.30+.60*j,.596,.596),SHOP_F,'Store.Tile')

    # 铺贴侧墙与背墙，窗墙按洞口裁切，避免瓷片封住透光面。
    def tiles(p,q,start,end):
        n=max(1,round(dist(p,q)/.6))
        rows=max(1,round((end-start)/.3))
        dx,dy=(q[0]-p[0])/n,(q[1]-p[1])/n
        for j in range(rows):
            lo=start+(end-start)*j/rows+.002
            hi=start+(end-start)*(j+1)/rows-.002
            for i in range(n):
                r=(p[0]+dx*(i+.004),p[1]+dy*(i+.004))
                s=(r[0]+dx*.992,r[1]+dy*.992)
                b.patch([pt(r,lo),pt(s,lo),pt(s,hi),pt(r,hi)],'Store.Tile')
    for p,q in zip(room,room[1:]):
        x,y=mix(p,q,.5)
        theta=atan2(q[1]-p[1],q[0]-p[0])
        b.box(x,y,1.95,dist(p,q),.018,3.72,'Stone.Pearl',theta)
        b.box(x,y,SHOP_F+.078,dist(p,q),.042,.156,'Stone.Charcoal',theta)
        shift=(-.013*sin(theta),.013*cos(theta))
        tiles((p[0]+shift[0],p[1]+shift[1]),(q[0]+shift[0],q[1]+shift[1]),SHOP_F+.156,SHOP_TOP)
    x=SHOP_W+.009
    tiles((x,SHOP_N),(x,SHOP_S),3.03,SHOP_TOP)
    for lo,hi in ((SHOP_S,a),(c,SHOP_N)):
        tiles((x,hi),(x,lo),SHOP_F+.156,1.08)
        b.box(x,(lo+hi)/2,SHOP_F+.078,.034,hi-lo,.156,'Stone.Charcoal')
    prev=SHOP_S
    for mid,r in [(169.4145,1.725),(DOOR_Y,DOOR_HALF),(178.3685,1.725),(182.8455,1.725)]:
        tiles((x,mid-r),(x,prev),1.08,3.03)
        prev=mid+r
    tiles((x,SHOP_N),(x,prev),1.08,3.03)
    for x,y in ((-49.92,170.71),(-45.4,173.91)):
        b.box(x,y,1.95,.56,.56,3.72,'Stone.Pearl')
        b.box(x,y,SHOP_F+.078,.604,.604,.156,'Stone.Charcoal')
        strip=rect(x,y,.568,.568)
        for p,q in zip(strip,strip[1:]+strip[:1]):tiles(p,q,SHOP_F+.156,SHOP_TOP)
        nav.block('小卖部瓷砖方柱',x,y,.604,.604,SHOP_F,SHOP_TOP)
    b.link('小卖部 · 接铺、过门石及浅白瓷砖')

def _shop_ceiling():
    # 29.8 s 可辨白梁、明装管线、方形风口及悬吊灯带。
    b=Mesh()
    b.box(-48.48,176.13,SHOP_TOP-.023,13.20,18,.046,'HVAC.White')
    for x in (-49.92,-45.4):
        b.box(x,176.13,SHOP_TOP-.14,.46,18,.28,'HVAC.White')
    for y in (170.71,173.91,179.11,182.16):
        b.box(-48.48,y,3.695,13.2,.373,.23,'HVAC.White')
    for i,y in enumerate((169.56,172.15,175.34,178.12,180.21,183.14)):
        m='Metal.Iron' if i==2 else 'Door.Vermilion'
        b.tube((SHOP_W,y,3.446),(SHOP_E,y,3.446),.034,m,8)
        for x in (-53.13,-49.21,-44.37):
            b.cyl(x,y,3.643,.009,.334,'Metal.Zinc',6)
            b.tube((x-.026,y,3.446),(x+.026,y,3.446),.041,'Metal.Frame',8)
            if i!=2:
                b.cyl(x,y,3.38,.016,.112,'Metal.Zinc',6)
                b.cyl(x,y,3.319,.037,.009,'Metal.Aluminium',8)
    for y in (168.52,177.34,181.31):
        for x in (-51.83,-45.99):
            b.box(x,y,3.725,.912,.91,.165,'HVAC.White')
            b.box(x,y,3.622,.68,.68,.061,'HVAC.Fan')
            for i in range(9):b.box(x,y+.07*(i-4),3.574,.665,.05,.04,'Metal.White')
    b.link('小卖部 · 白梁、红管和回风口')
    # 29.8–30 s 白墙上有深色壁扇，安装高度和间距由画面估计。
    f=Mesh()
    f.box(-.037,0,-.18,.067,.126,.264,'HVAC.Fan')
    f.tube((-.044,0,-.248),(-.235,0,0),.033,'Metal.Frame',8)
    f.tube((-.13,0,0),(-.33,0,0),.087,'Metal.Iron',12)
    for j in range(3):
        a=j*2*pi/3
        blade=[(-.277,r*cos(a+t),r*sin(a+t)) for r,t in
               ((.047,0),(.215,.14),(.23,.632),(.196,1.01),(.095,.89))]
        f.loft(blade,[(x+.014,y,z) for x,y,z in blade],'HVAC.Fan')
    for j in range(24):
        a=j*pi/12
        edge=(-.277,.258*cos(a),.258*sin(a))
        f.tube((-.343,.065*cos(a),.065*sin(a)),edge,.004,'Metal.Iron',5)
        f.tube(edge,(-.277,.258*cos(a+pi/12),.258*sin(a+pi/12)),.009,'Metal.Iron',5)
    f.tube((-.357,0,0),(-.317,0,0),.072,'Metal.Frame',12)
    fan=f.data('小卖部 · 壁扇与网罩')
    for y in (171.64,176.36):place(fan,'小卖部壁扇',SHOP_E,y,2.594)
    f=Mesh()
    for k in (-.51,.51):
        f.cyl(k,0,.318,.007,.544,'Metal.Zinc',6)
        f.box(k,0,.063,.039,.176,.043,'Metal.Zinc')
    f.box(0,0,.041,1.284,.17,.051,'Metal.White')
    f.box(0,0,0,1.235,.131,.034,'Light.Hall')
    data=f.data('小卖部 · 悬吊条灯')
    for x,y,z in STORE_LIGHTS:place(data,'小卖部条灯',x,y,z)
    nav.info['storeLights']=nav.path3(STORE_LIGHTS)

_RED,_BLUE,_GRAPHITE='Store.Red','Store.Blue','Store.Graphite'
_PACK=(_RED,'Store.Amber','Lotus.Green','Gold.Star',_BLUE,'Lotus.Rose','Red.Wine','Leaf.Spring')
_LEVELS=(.157,.53,.903,1.276,1.649)

def _packet(b,x,y,z,i,h=.184,w=.124):
    """热封袋的收边、中腰、折角和色带。包装不附臆测文字。"""
    def row(dz,width,depth,dy=0):
        return [pt(p,z+dz*h) for p in rect(x,y+dy,width*w,depth)]
    base=row(0,.89,.041)
    waist=row(.55,1.,.084)
    top=row(.938,.929,.018,.028)
    m=_PACK[i%len(_PACK)]
    b.loft(base,waist,m,False)
    b.loft(waist,top,m,False)
    b.box(x,y+.028,z+.97*h,w*.94,.018,.06*h,'Metal.White' if i%3 else m)
    b.patch([(x-.33*w,y-.036,z+h*.33),(x+.39*w,y-.036,z+h*.33),
             (x+.285*w,y-.044,z+h*.55),(x-.36*w,y-.044,z+h*.55)],
             'Lotus.Pearl' if i%3 else 'Gold.Star')

def _basket(b,x,y,z,m,i):
    """26 s 红篮的上沿外翻，筐身向下收分，长边及端头均能透见商品。"""
    base=rect(x,y,.394,.274)
    cap=rect(x,y,.44,.324)
    b.box(x,y,z+.008,.405,.284,.016,m)
    def at(k,r,t):
        start=mix(base[k],cap[k],t)
        end=mix(base[(k+1)%4],cap[(k+1)%4],t)
        return pt(mix(start,end,r),z+.012+t*.184)
    for k in range(4):
        n=15 if k%2==0 else 11
        b.beam(at(k,0,1),at(k,1,1),.023,.025,m)
        for j in range(n):
            u,v=j/n,(j+.368)/n
            h=.73 if k%2 and .33<u<.65 else 1.
            b.patch([at(k,u,0),at(k,v,0),at(k,v,h),at(k,u,h)],m)
        for t in (0.,.22,.46,.70):
            b.patch([at(k,0,t),at(k,1,t),at(k,1,t+.066),at(k,0,t+.066)],m)
        b.beam(at(k,.97,.5),at(k,1,.5),.019,.186,m)
    for j in range(3):
        for k in range(1+(i+j)%2):
            _packet(b,x+(j-1)*.126,y-.072+k*.118,z+.016,i+j+k,.174+.036*((i+j*3+k)%3),.117)

@lru_cache(None)
def _rack(white):
    # 两组背靠背的可调层板共用背板。层板前缘嵌银边、黄白价签和楔形托架。
    b=Mesh()
    m='Metal.White' if white else _GRAPHITE
    b.box(0,0,.065,3.77,.843,.13,m)
    for i in range(5):
        x=.946*(i-2)
        b.box(x,0,.867,.051,.109,1.694,m)
        if i!=4:b.box(x+.473,0,.895,.936,.064,1.56,m)
    for j,z in enumerate(_LEVELS):
        depth=.45-.012*j
        b.box(0,0,z-.017,3.84,depth*2,.034,m)
        for s in (-1,1):
            b.box(0,s*(depth+.005),z-.006,3.84,.01,.051,'Metal.Zinc' if not white else 'Metal.Aluminium')
            for i in range(8):
                if (i+j)%4==3:continue
                b.box(-1.68+.48*i,s*(depth+.011),z-.005,.117,.003,.04,
                      'Gold.Star' if (i+j)%3 else 'Metal.White')
            if not j:continue
            for x in (-1.89,-.946,0,.946,1.89):
                p=[(x-.012,.042*s,z-.148),(x-.012,(depth-.036)*s,z-.034),(x-.012,.042*s,z-.034)]
                if s<0:p.reverse()
                b.loft(p,[(u+.024,v,t) for u,v,t in p],m)
    return b.data('小卖部 · '+('浅色' if white else '炭灰')+'双面插接货架')

@lru_cache(None)
def _stock(kind):
    b=Mesh()
    for j,z in enumerate(_LEVELS):
        y=-.244+.009*j
        if kind=='篮筐' and j<4:
            for k in range(8):
                _basket(b,(k-3.5)*.48,y,z,_BLUE if k>=5 else _RED,j*5+k)
        elif kind=='散装' and not j:
            for k in range(7):
                x=(k-3)*.536
                b.box(x,y,z+.11,.419,.30,.22,'HVAC.White')
                b.box(x,y,z+.22,.441,.32,.018,'Metal.Aluminium')
                b.box(x,y-.16,z+.18,.158,.026,.03,_BLUE)
        elif kind=='杯面' and j<4:
            for k in range(22):
                x=(k-10.5)*.17
                if k>10 and j in (1,2):
                    if k%2:_packet(b,x,y,z,k,.084,.155)
                    continue
                col=_PACK[(j+k//4)%6]
                for layer in range(1+int(k<9 and (k+j)%4!=0)):
                    base=z+.141*layer
                    b.cyl(x,y,base+.066,.058,.132,'Metal.White',9,.076)
                    b.cyl(x,y,base+.072,.063,.085,col,9,.075)
                    b.cyl(x,y,base+.136,.079,.01,_RED if k%3 else col,9)
        elif kind=='盒装' and j<4:
            for k in range(24):
                if k in (5,14) and j%2:continue
                x=(k-11.5)*.158
                h=.18+.032*((k//5+j)%4)
                b.box(x,y,z+h/2,.151,.238,h,_PACK[(k//5+2*j)%8])
                b.box(x,y-.121,z+h*.667,.128,.006,.061,'Lotus.Pearl')
                b.box(x,y-.121,z+h*.202,.102,.006,.015,'Gold.Star')
        else:
            for k in range(23):
                if j==4 and (k//4)%2:continue
                i=(k//4+j*3+len(kind))%8
                x=(k-11)*.164
                _packet(b,x,y-.046,z,i,.158+.019*(k%4),.151)
                if j!=4 and k%3:_packet(b,x+.021,y+.064,z,i+1,.249,.136)
    return b.data('小卖部 · '+kind+'陈列')

def _shop_shelves():
    # 19–20、24–28、31–33 s。朝出口看左侧杯面、右侧冷柜，南北两片货架设横过道。
    racks=[(-50.8,169.13,'散装','盒装'),(-45.76,169.13,'盒装','散装'),
           (-50.8,172.29,'篮筐','杯面'),(-45.76,172.29,'篮筐','盒装'),
           (-50.8,177.61,'散装','篮筐'),(-50.8,180.19,'篮筐','散装'),
           (-50.8,182.83,'盒装','杯面'),(-45.76,182.83,'盒装','散装'),
           (-44.18,178.84,'杯面','盒装')]
    for i,(x,y,front,back) in enumerate(racks):
        theta=pi/2 if i==8 else 0.
        place(_rack(i in (6,7)),'小卖部双面架',x,y,SHOP_F,theta)
        place(_stock(front),front+'内列',x,y,SHOP_F,theta)
        place(_stock(back),back+'外列',x,y,SHOP_F,theta+pi)
        nav.block('小卖部双面货架 '+str(i+1),x,y,3.84,.926,SHOP_F,SHOP_F+1.91,theta)

@lru_cache(None)
def _cooler(case):
    """柜门朝局部 -Y。红白压边、双扇透明门、外拉手、上灯箱和下部散热栅。"""
    b=Mesh()
    b.box(0,0,.148,1.26,.791,.238,case)
    b.box(0,0,2.031,1.26,.8,.207,case)
    b.box(0,.365,1.094,1.21,.07,1.68,'Metal.Aluminium')
    b.box(0,-.407,2.03,1.166,.021,.138,'Metal.White')
    b.box(0,-.417,2.027,1.142,.009,.108,case)
    for s in (-1,1):
        for t in (-1,1):b.cyl(s*.546,t*.327,.029,.048,.058,'Metal.Black',8)
        b.box(s*.599,0,1.096,.062,.802,1.678,case)
        b.box(s*.579,-.401,1.096,.04,.035,1.692,'Metal.White')
        x=s*.293
        b.box(x,-.373,1.093,.54,.013,1.598,'Glass.Hall')
        for sign in (-1,1):
            b.box(x+sign*.269,-.392,1.096,.036,.059,1.66,case)
            b.box(x,-.392,1.096+sign*.797,.55,.061,.047,'Metal.Aluminium')
            b.box(s*.063,-.435,1.072+sign*.274,.025,.089,.026,'Metal.Zinc')
        b.box(s*.063,-.473,1.072,.035,.041,.62,'Metal.White')
        b.box(s*.39,-.402,.139,.33,.021,.152,_GRAPHITE)
        for i in range(6):
            b.box(s*.39,-.416,.081+.024*i,.323,.012,.009,case)
    b.box(0,-.401,.148,.202,.024,.093,'Metal.Black')
    b.box(.027,-.418,.15,.072,.015,.035,'Lotus.Green')
    return b.data('小卖部 · 冷柜框 '+case)

@lru_cache(None)
def _drinks(cartons):
    # 37.8 s 靠前的盒装饮品、细白层网、红白边签和后排瓶装饮料。
    b=Mesh()
    for j in range(5):
        z=.285+.322*j
        for k in range(26):
            b.box((k-12.5)*.043,0,z-.008,.008,.64,.016,'Metal.White')
        for y in (-.306,0,.306):b.box(0,y,z-.019,1.128,.029,.025,'Metal.White')
        b.box(0,-.33,z-.005,1.13,.024,.043,'Red.Rib')
        for side in (-1,1):b.box(side*.318,-.344,z-.005,.127,.006,.035,'Gold.Star')
        for k in range(10):
            if j==4 and k in (2,3,5,6):continue
            x=(k-4.5)*.109
            y=-.241+.062*((k//3+j)%3)
            if cartons and j>0:
                for row in range(1+int(k%4<2)):
                    v=y+.146*row
                    b.box(x,v,z+.103,.091,.108,.206,'Metal.White')
                    b.box(x,v-.055,z+.146,.092,.008,.104,_RED if j!=1 else 'Lotus.Green')
                    b.box(x,v-.055,z+.039,.079,.009,.027,'Stone.Pearl')
                    b.cyl(x,v-.021,z+.214,.024,.016,'HVAC.White',8)
            else:
                color=(_BLUE,'Lotus.Green','Store.Amber',_RED,'Gold.Star')[((k//5)+j)%5]
                liquid='Wood.Shadow' if j==2 else color
                b.cyl(x,y,z+.10,.045,.195,liquid,8)
                b.cyl(x,y,z+.111,.046,.086,'Metal.White' if j%2 else color,8)
                b.cyl(x,y,z+.212,.045,.030,liquid,8,.022)
                b.cyl(x,y,z+.24,.022,.026,color,8)
    return b.data('小卖部 · 冰柜'+('盒饮层网' if cartons else '瓶饮层网'))

def _shop_cold():
    # 面向出口时冰柜在右手，绿、蓝侧板转红白门柜，另一端有黄色框柜。
    mint='Store.Mint'
    units=[(-51.78+i*1.28,175.73,0,m) for i,m in enumerate((mint,_BLUE,_RED,_BLUE))]
    units.extend((-46.9,175.97+i*1.28,pi/2,m) for i,m in enumerate((_RED,'Store.Amber',_RED,_BLUE)))
    units.extend((-42.32,169.31+i*1.28,-pi/2,m) for i,m in enumerate((_RED,'Store.Amber')))
    for i,(x,y,a,m) in enumerate(units):
        place(_cooler(m),'小卖部双门冷柜',x,y,SHOP_F,a)
        place(_drinks(i in (2,4,6)),'小卖部冷藏饮品',x,y,SHOP_F,a)
        # 计入把手最外缘，背板在 +.401，门把手在 -.4935。
        nav.block('小卖部饮料冰柜 '+str(i+1),x+.047*sin(a),y-.047*cos(a),1.26,.898,SHOP_F,SHOP_F+2.135,a)
    b=Mesh()
    for i,(x,m) in enumerate(((-47.16,mint),(-46.64,_GRAPHITE))):
        b.box(x,180.75,SHOP_F+.122,.393,.387,.243,'HVAC.White' if i==0 else _GRAPHITE)
        for k in range(8+i*3):
            z=SHOP_F+.233+k*.043
            for s in (-1,1):
                b.box(x,180.75+s*.197,z,.439,.045,.041,m)
                b.box(x+s*.198,180.75,z,.043,.35,.041,m)
        nav.block('小卖部叠放手篮',x,180.75,.44,.44,SHOP_F,z+.021)
    b.link('小卖部 · 柜端叠放手篮')

def _checkout():
    """33.8 s 两张木色台分列卷帘内，两台之间保留双向通道。"""
    b=Mesh()
    for side in (-1,1):
        for s in (-1,1):
            b.box(side*.605,s*.279,.411,.085,.086,.822,'Wood.Rose')
        b.box(side*.61,0,.467,.059,.542,.667,'Wood.Cedar')
        b.box(side*.294,-.293,.462,.529,.054,.617,'Wood.Rail')
        b.box(side*.294,-.316,.462,.475,.023,.556,'Wood.Cedar')
        b.box(side*.294,.266,.679,.535,.071,.194,'Wood.Cedar')
        b.box(side*.294,.315,.668,.159,.036,.032,'Metal.Iron')
    b.box(0,-.276,.452,1.185,.066,.729,'Wood.Rose')
    b.box(0,0,.815,1.322,.684,.072,'Wood.Rail')
    b.box(0,0,.872,1.33,.692,.042,'Wood.Shadow')
    # 顾客屏、背屏支架、收银键盘、扫码器和找零盘。
    b.box(.15,.016,.918,.367,.278,.051,'Metal.Black')
    b.cyl(.15,.049,1.072,.043,.274,'Metal.Frame',10)
    start=len(b.v)
    b.box(.15,.033,1.282,.594,.069,.374,'Metal.Black')
    b.box(.15,.072,1.294,.544,.012,.301,'Sign.Navy')
    b.box(.15,-.016,1.307,.452,.039,.277,'Metal.Frame')
    b.box(.15,-.04,1.306,.416,.012,.245,'Metal.Black')
    for side in (-1,1):
        b.box(.15+side*.249,-.056,1.307,.028,.097,.298,'Metal.Frame')
    b.box(.15,-.054,1.451,.507,.106,.013,'Metal.Frame')
    b.v[start:]=[(x,y*cos(.158)+(z-1.28)*sin(.158),1.28+(z-1.28)*cos(.158)-y*sin(.158))
                 for x,y,z in b.v[start:]]
    b.box(.15,.238,.917,.385,.133,.043,'Metal.Frame')
    for i in range(11):
        for j in range(3):b.box(-.014+i*.033,.195+.038*j,.943,.028,.031,.011,'Metal.Zinc')
    b.box(-.363,-.11,.927,.256,.204,.066,'Metal.Black')
    b.box(-.363,-.049,1.025,.19,.079,.136,'Metal.Frame')
    b.box(-.363,-.095,1.034,.162,.018,.098,'Metal.Black')
    b.box(-.363,-.106,1.034,.113,.008,.008,_RED)
    b.box(.531,-.092,.907,.172,.26,.029,'Metal.Zinc')
    b.box(.531,-.092,.92,.136,.234,.016,_GRAPHITE)
    b.box(-.425,.164,.972,.212,.218,.158,_GRAPHITE)
    b.box(-.425,.164,1.05,.186,.033,.013,'Metal.Black')
    b.tube((-.496,.184,1.076),(-.354,.184,1.076),.046,'Metal.White',10)
    b.patch([(-.491,.148,1.056),(-.359,.148,1.056),(-.359,.112,1.145),(-.491,.112,1.145)],'Lotus.Pearl')
    data=b.data('小卖部 · 木收银台与双屏终端')
    for side in (-1,1):
        x,y=-53.865,DOOR_Y+side*1.46
        place(data,'小卖部收银台',x,y,SHOP_F,pi/2)
        nav.block('小卖部收银台',x,y,.692,1.33,SHOP_F,SHOP_F+1.469)

def _shop_walk():
    road=(-63.8-(DOOR_Y-139)*.005,DOOR_Y)
    door=(-55.41,DOOR_Y)
    entry=(-53.14,DOOR_Y)
    till=(-53.14,172.43)
    north=(-53.14,175.35)
    nav.routes({
        '小卖部西路进店经红蓝筐至收银台':[
            road,(-59.66,DOOR_Y),door,entry,(-48.28,DOOR_Y),(-48.28,170.71),(-45.76,170.71),
            (-43.30,170.71),(-43.30,173.18),(-46.14,173.18),(-46.62,DOOR_Y),entry,till],
        '小卖部南区绕柱与货架横道':[
            entry,(-53.14,168.03),(-43.30,168.03),(-43.30,170.71),(-48.95,170.71),
            (-49.2,170.005),(-50.72,170.005),(-51.06,170.71),(-53.14,170.71),
            (-51.06,170.71),(-50.72,171.42),(-49.2,171.42),(-48.28,170.71),(-48.28,168.03)],
        '小卖部冷柜转角和北区外圈':[
            north,entry,(-46.14,DOOR_Y),(-46.14,174.73),(-45.57,174.73),(-45.57,181.65),
            (-42.92,181.65),(-42.92,184.18),(-53.14,184.18),north],
        '小卖部北侧三列货架':[
            north,(-53.14,176.64),(-48.07,176.64),(-48.07,178.90),(-53.14,178.90),
            (-53.14,181.65),(-48.07,181.65),(-48.07,184.18),(-53.14,184.18),(-53.14,178.90)],
        '小卖部东侧冰柜和纵向货架':[
            (-48.07,178.9),(-48.07,181.65),(-45.57,181.65),(-45.57,174.73),
            (-42.92,174.73),(-42.92,181.65),(-48.07,181.65)],
        '小卖部两座收银台内侧回西路':[
            north,(-53.14,176.64),(-54.65,176.64),(-54.65,DOOR_Y),entry,(-53.14,171.25),
            (-54.65,171.25),(-54.65,DOOR_Y),door,road],
        '小卖部沿街步道至入口':[(-59.72,164.42),(-59.72,DOOR_Y),door,entry],
    })
    nav.teleport('汇德楼西侧小卖部',(-59.72,DOOR_Y,.004),(-53.23,DOOR_Y,1.56))
    for key in ('小卖部红蓝篮筐','小卖部饮料冰柜','小卖部收银台'):
        eye,look,_=SHOP_VIEWS[key]
        nav.teleport(key,pt(eye,SHOP_F),look)

def build():
    from refectory import hall_lighting
    hall_lighting()
    material(POLISHED,'555a60',.205,.045,48)
    material('Stone.HuideGrip','bab6ac',.83,.012,64)
    material('Store.Tile','eeeae4',.236,.023)
    material(_RED,'d52d2d',.286)
    material(_BLUE,'2946b0',.281)
    material(_GRAPHITE,'373a42',.445,.32)
    material('Store.Amber','ec9c26',.338,.042)
    material('Store.Mint','2d937e',.287,.071)
    podium()
    highrise()
    portico()
    stairs()
    ramp(-1)
    ramp(1)
    forecourt()
    group('04 汇德楼 · 西翼首层小卖部')
    _shop_room()
    _shop_ceiling()
    _shop_shelves()
    _shop_cold()
    _checkout()
    _shop_walk()
    nav.info['huide']={'floors':13,'podium':3,'office':8,'crown':2,
        'columns':[nav.xyz((x,159.81,LANDING)) for x in COLS],
        'firstRiser':nav.xyz((0,STAIRS,0)),'landingHeight':nav.metric(LANDING)}
