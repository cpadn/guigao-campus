"""U15 弧形砖路与高校展板。沿东苑食堂东南角道路布置，精确桩位为图像推定。"""
from math import pi,cos,sin,atan2,dist
from random import Random
from functools import lru_cache
from kit import Mesh,pt,group,material,lettering,place,mix
from plan import offset,arc,lengths
from lakeside import red_walk
from details import lamp
from foliage import tree,flowering_spray
import navdata as nav

ROSE='Exhibit.Rose'
GOLD='Exhibit.Ochre'
WHITE='Exhibit.Print'
WALK=[(99.56,229.136),(107.66,229.245),(114.80,230.544),
      (117.60,233.82),(117.686,238.66),(116.39,244.78)]
VIEWS={
    '高校展板':((121.69,243.81,1.733),(114.86,239.01,2.254),22.2),
    '高校展板南望':((121.039,242.995,1.671),(116.618,236.174,1.892),24.45),
    '弧形红砖路':((115.37,226.144,1.7),(109.43,232.542,2.41),21.7),
}

@lru_cache(None)
def frame():
    b=Mesh()
    def strip(x,z,u,t,d=.043,thick=.042,y=0):
        a=atan2(t-z,u-x)
        dx=-sin(a)*d/2;dz=cos(a)*d/2
        def seg(s):
            return [(x-dx,s,z-dz),(x+dx,s,z+dz),(u+dx,s,t+dz),(u-dx,s,t-dz)]
        b.loft(seg(y-thick/2),seg(y+thick/2),ROSE)
    # 上沿左低右高，S 形翻起。斜格条在弧段裁切，两端搭焊在边框内。
    def top(x):return 2.295+.174*(1+sin(x*pi/.934))
    for x in (-.472,.472):
        b.box(x,0,(top(x)-.114)*.5,.057,.077,top(x)+.114,ROSE)
        b.box(x,0,.018,.142,.128,.041,'Gold.Bronze')
        for y in (-.043,.043):b.cyl(x,y,.042,.011,.017,'Metal.Iron',6)
    for j in range(20):
        p=-.478+j*.0478;q=p+.0478
        strip(p,top(p),q,top(q),.055,.077)
    for z in (.08,.54,2.084):
        b.box(0,.001,z,.96,.058,.043,ROSE)
    for cap in (False,True):
        for side in (-1,1):
            for i in range(-5,6):
                start=2.081 if cap else .08
                u=i*.238+.019
                lo=max(0,-.468-u if side==1 else u-.468)
                hi=min(.46 if not cap else .59,.468-u if side==1 else u+.468)
                if cap and hi>lo:
                    # 直线与波浪顶的交点，避免焊条悬空。
                    left=lo;right=hi
                    for _ in range(10):
                        t=(left+right)/2
                        if start+t>top(u+side*t):right=t
                        else:left=t
                    hi=left
                if hi>lo+.018:strip(u+lo*side,start+lo,u+hi*side,start+hi,.037,.037,y=.005*side)
    b.box(-.238,-.045,1.314,.238,.061,1.534,GOLD)
    b.box(.462,-.058,1.315,1.149,.116,1.634,ROSE)
    b.box(.462,-.121,1.315,1.06,.012,1.54,WHITE)
    b.box(.465,.007,1.304,.132,.043,1.55,ROSE)
    for x in (-.073,1.001):
        for z in (.525,2.105):b.tube((x,-.116,z),(x,-.126,z),.007,'Metal.Zinc',6)
    return b.data('高校展板 · 玫红镂空弧顶框')

@lru_cache(None)
def poster(theme):
    b=Mesh()
    rng=Random(110+theme)
    ink=('Exhibit.Jade','Exhibit.Blue','Exhibit.Russet')[theme]
    def patch(x0,z0,x1,z1,m,depth=0):
        y=-.1285-.001*depth
        b.patch([(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1)],m)
    def dot(x,z,r,mat,d=2):
        b.patch([(x+r*cos(i*pi/9),-.1285-.001*d,z+r*sin(i*pi/9)) for i in range(18)],mat)
    def skyline(x,z,w,h):
        patch(x,z,x+w,z+h,'Exhibit.Sky',1)
        for j in range(7):
            l=x+j*w/7
            top=z+h*rng.uniform(.46,.84)
            patch(l,z,l+w*.136,top,'Stone.Pearl' if j%2 else 'Wall.Ivory',2)
            for k in range(4):
                a=z+(top-z)*(.14+.203*k)
                patch(l+.014*w,a,l+w*.124,a+h*.056,'Glass.Span',3)
        for j in range(24):
            dot(x+(.056+j*.0387)*w,z+.177*h,rng.uniform(.075,.163)*h,rng.choice(('Leaf.Forest','Leaf.Olive','Leaf.Moss')),4)
        patch(x,z,x+w,z+h*.124,ink,5)
    # 印刷面采用独立色块层，不臆造招生数据、联系方式和二维码。
    if theme==0:
        skyline(-.063,1.78,1.055,.296)
        patch(-.063,1.691,.992,1.78,ink)
        patch(-.063,.548,.257,1.70,ink)
        skyline(-.034,.808,.253,.142)
        skyline(.303,1.364,.625,.148)
    else:
        patch(.417,1.633,.993,2.081,ink)
        skyline(-.063,1.634,.478,.447)
        skyline(-.024,.726,.362,.199)
        dot(.676,1.954,.085,WHITE)
        dot(.676,1.954,.068,ink,3)
        patch(.447,1.801,.94,1.814,WHITE,2)
    for x,z,w,rows,clr in [(.294,1.583,.636,4,ink),(.294,1.299,.609,9,'Sign.Navy'),
                         (.294,.949,.347,6,'Stone.Slate'),(-.024,1.462,.253,15,WHITE if theme==0 else ink)]:
        patch(x,z+.037,x+w*.669,z+.052,clr,3)
        for k in range(rows):
            v=z-.031*k
            patch(x,v,x+w*rng.uniform(.69,1),v+.006,clr,3)
    for i in range(2):
        xx=.757+i*.134
        dot(xx,.875,.061,ink)
        dot(xx,.875,.043,WHITE,3)
        dot(xx,.875,.027,ink,4)
    patch(-.063,.548,.992,.672,ink,1)
    for j in range(3):patch(.224,.573+.024*j,.854-.059*j,.58+.024*j,WHITE,3)
    return b.data('高校展板 · 栏目与校景 '+str(theme))

def build():
    group('20 文苑 · 沿街展板及曲径')
    for m,c,r in [('Rose','be425c',.47),('Ochre','b78c4b',.53),('Jade','135645',.69),
                  ('Print','f7f6f1',.62),('Blue','38579a',.61),('Russet','8c3441',.63),('Sky','96b8c7',.52)]:
        material('Exhibit.'+m,c,r)
    red_walk('高校介绍弧形砖路',arc(WALK,.804),1.978,.033,11)
    path=arc(WALK,.63)
    along=lengths(path)
    inset=offset(path,1.68)
    def spot(t):
        i=next(i for i in range(1,len(path)) if along[i]>=t)
        p,q=inset[i-1],inset[i]
        a=atan2(q[1]-p[1],q[0]-p[0])
        return (*mix(p,q,(t-along[i-1])/(along[i]-along[i-1])),a)
    # 正面两校在 U15 可读，远处三块背向镜头，只还原框架和版式。
    for j,t in enumerate((3.45,8.762,14.384,20.02,25.943)):
        x,y,a=spot(t)
        a+=.282 if j<3 else .511
        place(frame(),'高校介绍展板',x,y,0,a)
        place(poster((4-j)%3),'版面分栏',x,y,0,a)
        def point(u,v):return x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a)
        name={4:'北京理工大学',3:'北京师范大学'}.get(j)
        if name:
            for k,ch in enumerate(name):
                lettering(ch,*point(-.24,-.084),1.853-.188*k,.111,.119,.012,'Metal.White','simhei.ttf',angle=a)
        else:
            for k in range(6):
                b=Mesh()
                b.box(-.238,-.083,1.85-.188*k,.116,.011,.014,WHITE)
                b.box(-.238,-.083,1.819-.188*k,.081,.011,.011,WHITE)
                b.link('远端展板 · 栏线',x,y,0,a)
        nav.block('高校展板 '+str(j+1),*point(.28,-.052),1.551,.196,-.12,2.694,a)
    x,y,a=spot(23.53)
    lamp(x,y,0,a+.326,.786)
    for j,(x,y) in enumerate(((102.5,234.76),(106.83,233.51),(109.55,238.26),
                               (104.19,240.6),(111.73,242.8),(106.44,248.87))):
        tree(x,y,.001,.957+.11*cos(j),j,False)
    for j,(x,y) in enumerate(((110.12,234.37),(113.43,237.16),(103.35,236.78),(113.,241.63))):
        place(flowering_spray(),'文苑 · 落花小木',x,y,.01,j*.92,(.934,.858,1.371))
    p=arc(arc(WALK,.804),2.49)
    nav.routes({'东苑文化长廊沿弯道':p})
    nav.teleport('高校介绍廊',(*p[-2],.033),(113.68,238.65,1.625))


    # B218–221 延续同式波浪顶，东苑北门前留通道，不补推测校名。
    bend=arc([(103.1,301.5),(100.4,309.2),(95.2,317.3),(88.7,322.7),(84.7,324.9)],1.05)
    row=offset(bend,1.46)
    red_walk('东苑北弯展板廊',bend,1.94,.035)
    for j,i in enumerate(range(2,len(row)-1,5)):
        p,q=row[i:i+2]
        a=atan2(q[1]-p[1],q[0]-p[0])
        place(frame(),'北弯玫红展板',*p,0,a)
        place(poster(j%3),'北弯版面分栏',*p,0,a)
        nav.block('东苑北弯展板',p[0]+.28*cos(a),p[1]+.28*sin(a),1.56,.26,-.12,2.7,a)
    nav.routes({'东苑北弯展板廊':bend})
