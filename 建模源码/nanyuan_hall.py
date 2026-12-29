"""南苑两层餐厅。南侧墙 Y=47.60，取餐线 Y=52.50，窗口外法向 +Y。
一层东侧玻璃墙 Y=68.80..111.20，沿西侧轴线镜像。全长 63.60 的北 2/3。
"""
from math import pi, sin, cos
from functools import lru_cache
from kit import Mesh, material, lettering, place, rect
import navdata as nav
from refectory import (_Face, _gatewall, WEST, EAST, NORTH, F, U, STEEL, FRAME,
                       CEILING, LIGHT, WHITE, SLATE, GLASS, LAMP)
from nanyuan import WALL, TRIM

SOUTH, COUNTER, SPLIT, END = 47.6,52.50,68.80,111.2
WEST_X, EAST_X=171.10,199.50
RETURN=59.18
STANDS=(166.45,204.15)
assert abs((END-SPLIT)*3-2*(END-SOUTH))<1e-6
assert abs((WEST_X+EAST_X)/2-185.30)<1e-6
SERVING=(COUNTER,*STANDS,NORTH,SOUTH,5)
AQUA='Ref.SeaGlass'
JADE='Ref.BasinTile'
PORCELAIN='Ref.Glaze'
ENAMEL='Ref.Enamel'
SILVER='Ref.Chrome'

def _finish():
    for spec in ((AQUA,'156765',.26,.13),(JADE,'7eb9ae',.3,.09),(PORCELAIN,'ecefe8',.19,.04),
                 (ENAMEL,'fbfaf0',.283,.045),(SILVER,'d1d8dc',.182,.88)):
        material(*spec)
    glaze=material('Glass.Nanyuan','526771',.15,.19)
    glaze.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=.39
    glaze.surface_render_method='BLENDED'

def _southern_wall():
    # 跨两层的连续围护，台基、层间带、压顶封住楼板边。背墙没有开口。
    b=Mesh()
    f=_Face(b,185.3,SOUTH)
    f.solid('南苑南侧全高封闭实墙',0,0,43.22,.462,F,9.76,WALL)
    for z,depth,h,m in ((.426,.535,.532,SLATE),(.726,.571,.068,TRIM),
                        (4.248,.552,.096,TRIM),(4.464,.526,.337,WALL),
                        (4.659,.569,.059,TRIM),(9.559,.565,.266,LIGHT)):
        f.box(0,0,z,43.31,depth,h,m)
    for j in range(8):
        u=(j-3.5)*42.4/7
        f.box(u,-.275,5.135,.654,.194,8.866,WALL)
        f.box(u,-.295,.43,.733,.241,.537,SLATE)
        f.box(u,-.277,4.448,.707,.221,.391,TRIM)
        f.box(u,-.293,9.457,.716,.236,.133,LIGHT)
    for u in (-20.55,-8.26,8.26,20.55):
        for z in (1.12,3.74,5.59,8.76):
            f.box(u,-.315,z,.149,.212,.058,STEEL)
        b.cyl(*f.xy(u,-.41),5.11,.075,9.079,'Metal.White',12)
        b.cyl(*f.xy(u,-.41),.464,.098,.785,SLATE,12)
    # 短边封到取餐线，两端肩墙与备餐区、东西门厅衔接。
    for i,(x,sign) in enumerate(((164.1,-1),(206.5,1))):
        a=WEST if i==0 else EAST
        end=_Face(b,x,50.29,a)
        if i:  # 西侧改由 V19 窗墙围护
            end.solid('南苑后厨侧墙',0,0,5.38,.81,F,9.735,WALL)
        end.box(0,-.425,.424,5.39,.061,.53,SLATE)
        end.box(0,-.422,4.443,5.39,.072,.376,TRIM)
        end.box(0,-.425,9.523,5.39,.071,.178,LIGHT)
        s=STANDS[i]
        f.solid('南苑后厨封闭肩墙',(x+s)/2-185.3,4.817,abs(x-s)+.102,.348,F,9.55,WALL)
        for z in (F,U):
            f.box((x+s)/2-185.3,5.002,z+.248,abs(x-s),.064,.496,SLATE)
    for z in (F,U):
        f.box(0,.252,z+2.04,42.11,.05,4.08,CEILING)
        f.box(0,.281,z+.885,42.11,.043,.081,JADE)
    b.link('南苑 · 南侧通高封墙与后厨转角')

def _glazed_row(b,x,y0,y1,a,name,openings,base,half=1.65):
    y=(y0+y1)/2
    sign=1 if a==EAST else -1
    _gatewall(_Face(b,x,y,a),name,y1-y0,[(q-y)*sign for q in openings],
              ceiling=base+4.09,trim=FRAME,base=base,half=half)

def _atrium():
    # 由门洞中心而不是贴图表示实际双扇滑门。东西向用同样的标高和分格。
    b=Mesh()
    for x,a,side in ((WEST_X,WEST,'西'),(EAST_X,EAST,'东')):
        _glazed_row(b,x,SPLIT,94.,a,'南苑'+side,(80.30,),F)
        _glazed_row(b,x,94.,104.18,a,'南苑'+side+'北',(101.85,),F)
    _glazed_row(b,EAST_X,104.18,END,EAST,'南苑东廊北端',(107.59,),F,1.392)
    _glazed_row(b,WEST_X,RETURN,SPLIT,WEST,'南苑西梯里侧',(),F)
    # 北面原主入口与北阶旁通道，封边止于东侧玻璃墙。
    _gatewall(_Face(b,183.4,104.18,NORTH),'南苑北',24.6,[1.13],half=3.12)
    _gatewall(_Face(b,197.6,104.18,NORTH),'南苑北侧通廊',3.8,[-.17],half=1.08,trim=FRAME)
    for x,x2,a,side in ((STANDS[0],WEST_X,WEST,'西'),(STANDS[1],EAST_X,EAST,'东')):
        _glazed_row(b,x,COUNTER,RETURN,a,'南苑'+side+'南',(56.45,),F,1.53)
        _gatewall(_Face(b,(x+x2)/2,RETURN,NORTH),'南苑'+side+'南折返',abs(x-x2),[],trim=FRAME)
    # 二层东廊可从两端和中部门进入，其余三面沿用原有开放式餐厅。
    _glazed_row(b,STANDS[1],COUNTER,RETURN,EAST,'南苑二层东南',(56.45,),U,1.53)
    _glazed_row(b,STANDS[1],SPLIT,100.6,EAST,'南苑二层东',(80.3,),U,1.91)
    _glazed_row(b,STANDS[1],100.6,108.2,EAST,'南苑二层东北',(105.5,),U)
    b.mat={('Glass.Nanyuan' if m==GLASS else m):i for m,i in b.mat.items()}
    b.link('南苑 · 东西对称门厅与东廊玻璃推拉门')

@lru_cache(None)
def _wash_bank():
    """四位连体水槽。局部 +Y 向东靠墙，-Y 朝向餐厅，前壁和内腔分开建模。"""
    b=Mesh()
    w=3.98
    b.box(0,-.25,.147,w-.235,.385,.294,SLATE)
    b.box(0,-.348,.433,w-.10,.614,.473,PORCELAIN)
    for j in range(4):
        u=(j-1.5)*w/4
        b.box(u,-.669,.432,w/4-.046,.033,.431,ENAMEL)
        b.box(u,-.697,.566,.196,.033,.016,STEEL)
        for z in (.268,.304,.341):
            b.box(u,-.688,z,.287,.015,.011,'Metal.Zinc')
    # 有内斜壁、压边、落水口的连续水槽，留空开口。
    cy=-.442
    def ring(dx,dy,z):
        a=w/2-dx
        return [(x,cy+y,z) for x,y in ((-a+.055,-dy),(a-.055,-dy),(a,-dy+.055),(a,dy-.055),
                                       (a-.055,dy),(-a+.055,dy),(-a,dy-.055),(-a,-dy+.055))]
    outside=ring(.0,.371,.881)
    lip=ring(.081,.286,.881)
    start=ring(.115,.254,.853)
    low=ring(.155,.205,.674)
    b.loft(ring(.034,.312,.634),outside,PORCELAIN,False)
    b.loft(outside,lip,ENAMEL,False)
    b.loft(lip,start,STEEL,False)
    b.loft(start,low,PORCELAIN,False)
    b.patch(low,ENAMEL)
    b.box(0,-.788,.788,w-.067,.042,.052,AQUA)
    b.box(0,-.083,.973,w,.155,.229,PORCELAIN)
    b.box(0,-.138,1.102,w,.095,.04,JADE)
    for j in range(4):
        u=(j-1.5)*.96
        b.cyl(u,-.443,.68,.065,.011,STEEL,20)
        b.cyl(u,-.443,.689,.049,.008,SLATE,20)
        for k in range(6):
            t=k*pi/3
            b.cyl(u+.032*cos(t),-.443+.032*sin(t),.695,.007,.008,FRAME,6)
        # 弧形出水管和可辨识的开关、起泡器。
        b.cyl(u,-.104,1.111,.063,.062,STEEL,14)
        b.cyl(u,-.104,1.204,.038,.182,SILVER,14)
        b.cyl(u,-.104,1.284,.055,.056,STEEL,16)
        b.box(u+.064,-.113,1.312,.202,.057,.022,SILVER)
        b.cyl(u+.118,-.113,1.327,.016,.009,AQUA,12)
        path=[(u,-.115,1.238),(u,-.272,1.238)]
        path+=[(u,-.272-.121*sin(k*pi/12),1.117+.121*cos(k*pi/12)) for k in range(1,7)]
        for a,c in zip(path,path[1:]):b.tube(a,c,.022,SILVER,12)
        b.cyl(u,-.393,1.102,.034,.061,STEEL,16)
        b.cyl(u,-.393,1.071,.022,.014,SLATE,12)
    for u in (-.962,.962):
        b.box(u,-.062,1.461,.167,.148,.246,ENAMEL)
        b.box(u,-.143,1.46,.052,.019,.141,JADE)
        b.box(u,-.076,1.33,.167,.156,.053,AQUA)
        b.cyl(u,-.126,1.289,.017,.042,STEEL,10)
    return b.data('南苑 · 四位连槽洗手台与弯管龙头')

def _washroom(x,z,label):
    b=Mesh()
    cy=(RETURN+SPLIT)/2
    width=SPLIT-RETURN
    f=_Face(b,x,cy,WEST)
    f.solid(label+'东侧洗手墙',0,0,width,.294,z,z+4.09,WALL)
    f.box(0,-.16,z+1.47,width-.015,.041,2.94,CEILING)
    # 低位釉面砖分缝和上部导向牌。
    for j in range(20):
        f.box((j-9.5)*width/20,-.187,z+1.103,.012,.013,2.20,'Ref.Grout')
    for j in range(1,9):
        f.box(0,-.189,z+j*.272,width,.016,.009,'Ref.Grout')
    for zh,h,m in ((1.183,.071,JADE),(1.245,.021,AQUA),(2.178,.10,JADE),(2.272,.041,AQUA)):
        f.box(0,-.205,z+zh,width,.037,h,m)
    f.box(0,-.22,z+2.636,3.05,.099,.563,AQUA)
    f.box(0,-.23,z+3.011,3.28,.299,.093,STEEL)
    f.box(0,-.313,z+2.958,3.063,.111,.023,LAMP)
    lettering('洗手台',*f.xy(0,-.301),z+2.64,1.62,.346,.038,WHITE,font='simhei.ttf',spacing=1.62,angle=WEST)
    for side in (-1,1):
        u=side*2.107
        xx,yy=f.xy(u,-.215)
        place(_wash_bank(),label+'四位洗手槽',xx,yy,z,WEST)
        nav.block(label+'洗手台',*f.xy(u,-.615),3.98,.85,z,z+1.37,WEST)
        f.box(u,-1.182,z+.005,3.81,.139,.01,'Metal.Zinc')
        for i in range(61):
            f.box(u+(i-30)*.061,-1.182,z+.012,.019,.103,.006,SLATE)
    b.link(label+' · 东侧洗手墙与线性地漏')
    nav.info.setdefault('washStations',[]).append(dict(name=label+'东侧洗手台',taps=8,
             position=nav.xyz((x-1.85,cy,z)),floor=nav.metric(z),
             troughs=[nav.xyz((*f.xy(u,-.657),z+.881)) for u in (-2.107,2.107)]))

def build():
    _finish()
    _southern_wall()
    _atrium()
    for x,z,label in ((EAST_X,F,'南苑一楼'),(STANDS[1],U,'南苑二楼')):
        _washroom(x,z,label)
        nav.teleport(label+'南侧打饭档口',(184.27,56.315,z),(184.27,COUNTER,z+1.883))
        nav.teleport(label+'东侧洗手台',(x-3.28,63.29,z),(x,64.01,z+1.343))
    nav.teleport('南苑一楼东侧玻璃门',(205.25,80.3,F),(199.5,80.3,2.008))
    nav.teleport('南苑南墙外',(186.38,39.44,.0),(185.3,47.6,4.2))

