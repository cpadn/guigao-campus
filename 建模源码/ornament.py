"""U03 端墙铭牌、U07 檐下及勒脚上洗灯、U18 汇德楼对街地库。"""
from functools import lru_cache
from math import sin,cos,pi
from kit import Mesh,group,place,lettering,pt,rect,mix
from plan import GARAGE
import navdata as nav

def circle_xz(b,x,y,z,r,line,mat,n=36,start=0,end=2*pi):
    for i in range(n):
        def point(j,d):
            t=start+(end-start)*j/n
            return x+cos(t)*d,y,z+sin(t)*d
        b.patch([point(i,r),point(i+1,r),point(i+1,r-line),point(i,r-line)],mat)

@lru_cache(None)
def seal():
    # 只复原原片可辨的圆章和三叠云纹，内芯用书页与火炬概括。
    b=Mesh()
    for r,m in [(.428,'Gold.Bronze'),(.373,'Gold.Letters'),(.285,'Gold.Letters')]:
        for j in range(40):
            a=j*pi/20; t=(j+1)*pi/20
            b.tube((r*cos(a),0,r*sin(a)),(r*cos(t),0,r*sin(t)),.023 if r>.4 else .017,m,5)
    for j in range(24):
        t=j*pi/12
        b.box(.33*cos(t),-.008,.33*sin(t),.019,.037,.019,'Gold.Letters')
    for s in (-1,1):
        for z in (-.12,-.082):
            b.beam((0,-.021,z),(s*.183,-.021,z+.069),.045,.024,'Gold.Letters')
        b.tube((.02*s,-.02,-.063),(.046*s,-.02,.107),.025,'Gold.Letters',6,.013)
    b.prism([(-.04,-.04),(.04,-.04),(.04,0),(-.04,0)],.082,.182,'Gold.Letters')
    for i in range(3):
        x,z=.236+i*.232,-.75+.105*i
        seq=[(-.729,-.027,z)] if i==0 else [(x-.31,-.027,z)]
        seq.extend([(x-.027,-.027,z),(x+.11,-.027,z+.007),(x+.178,-.027,z+.046),
                    (x+.154,-.027,z+.078),(x+.061,-.027,z+.087)])
        for p,q in zip(seq,seq[1:]):b.tube(p,q,.022,'Gold.Letters',5)
    return b.data('院徽 · 双环书页与三重祥云')

def plaque(text,x,y,top,angle=0,size=.94,dz=1.43,emblem=True):
    """angle=0 朝南，传入最上字的中心点。"""
    for i,char in enumerate(text):
        lettering(char,x,y,top-i*dz,size,size*1.034,.129,'Gold.Letters',angle=angle)
    if emblem:
        place(seal(),'圆章祥云 · '+text,x,y,top-len(text)*dz+.059,angle,(size,)*3)


@lru_cache(None)
def number_ring():
    b=Mesh()
    gold='Gold.Letters'
    for i in range(40):
        a=i*pi/20
        b.tube((.441*cos(a),0,.441*sin(a)),(.441*cos(a+pi/20),0,.441*sin(a+pi/20)),.026,gold,6)
    for i in range(3):
        x,z=.21+.226*i,-.91+.108*i
        line=[(-.82 if not i else x-.315,0,z),(x,0,z),(x+.125,0,z+.006),
              (x+.18,0,z+.045),(x+.155,0,z+.095),(x+.065,0,z+.095)]
        for p,q in zip(line,line[1:]):b.tube(p,q,.024,gold,6)
    return b.data('教学 · 金环与三叠云纹')

def school_name(label,j,x,y,z,a=0,size=.97,dz=1.64):
    plaque(label,x,y,z,a,size,dz,False)
    level=z-3*dz+.11*size
    place(number_ring(),label+' · 圈号祥云'+str(j+1),x,y,level,a,(size,)*3)
    lettering(str(j+1),x,y,level,.32*size,.52*size,.088*size,font='simkai.ttf',angle=a)

def vertical(text,x,y,top,a,size,pitch,mat='Gold.Letters'):
    for i,char in enumerate(text):
        if char!=' ':
            lettering(char,x,y,top-i*pitch,size,size,.034,mat,font='simkai.ttf',angle=a)

def court_inscriptions(label,u,v,s,stone):
    # 局部横轴从门外看向右。M1-F01 及精选19。
    a=-s*pi/2
    title,left,right=(('立德正己','德润其身   恒心向远 ','立身以正 松柏风骨不可夺')
        if label=='立德楼' else ('勤学修德','德滋心田 笃志潜修终成器','立学书斋 精进求是贵有恒'))
    b=Mesh()
    def panel(x,y,z,w,h):
        b.box(x,y,z,w,.096,h,'Red.Wine')
        for t in (-1,1):
            b.box(x+t*(w/2-.049),y-.053,z,.012,.01,h-.096,'Gold.Bronze')
            b.box(x,y-.053,z+t*(h/2-.049),w-.096,.01,.012,'Gold.Bronze')
            for k in (-1,1):
                circle_xz(b,x+t*(w/2-.082),y-.062,z+k*(h/2-.082),.041,.011,'Gold.Letters',12)
    panel(0,-3.29,4.364,2.27,.791)
    lettering(title,u-s*3.357,v,4.364,1.793,.472,.044,angle=a)
    for t,line in ((-1,left),(1,right)):
        panel(t*3.419,-3.249,2.257,.739,3.42)
        vertical(line,u-s*3.318,v-s*t*3.419,3.604,a,.213,.243)
    if stone:
        # 弧顶浅色景石，校友落款只保留照片可读的主刻。
        x=-5.68
        p=[(x-.781,-4.16,.029),(x+.774,-4.16,.029),(x+.693,-4.16,.84),
           (x+.54,-4.16,1.205),(x+.254,-4.16,1.397),(x-.074,-4.16,1.456),
           (x-.405,-4.16,1.29),(x-.624,-4.16,.937)]
        b.loft([(r,-3.636,h) for r,_,h in p],p,'Stone.Marble')
        lettering('弦歌永续',u-s*4.175,v-s*x,.863,1.18,.294,.032,'Red.Ceremony',angle=a)
        nav.block(label+'校友石',u-s*3.9,v-s*x, .54,1.56,0,1.46)
    b.link(label+' · 门匾与楹联',u,v,0,a)

def wash(b,x,y,z,a=0):
    b.box(x,y,z,.453,.181,.095,'Metal.Black',a)
    b.box(x,y,z+.059,.361,.126,.033,'Light.Wash',a)
    for side in (-1,1):
        b.box(x+side*.189*cos(a),y+side*.189*sin(a),z-.057,.044,.162,.083,'Metal.Frame',a)

def gate_lights():
    from gate import INNER_X,OUTER_X
    b=Mesh()
    for sx in (-1,1):
        for px,w,d,base in [(INNER_X,9.48,10.1,4.58),(OUTER_X,7.58,8.25,4.02)]:
            for a in (0,pi/2,pi,3*pi/2):
                depth=(d if a in (0,pi) else w)*.5+.421
                for off in (-.327*w,0,.327*w):
                    x=px*sx+off*cos(a)+depth*sin(a)
                    y=off*sin(a)-depth*cos(a)
                    wash(b,x,y,base+.066,a)
    b.link('四塔 · 台口洗墙灯具')

def garage():
    x1,x2,y1,y2=GARAGE
    y=(y1+y2)*.5
    half=(y2-y1)*.5
    # 车道低点后留六米暗廊。低端只到车库卷帘门，不虚构地下停车平面。
    b=Mesh()
    line=[(x1,0.),(x1+2,-.066),(x1+5,-.348),(x2-10,-3.529),(x2-7,-3.765),(x2,-3.765)]
    faces=[]
    for i,((x,z),(u,h)) in enumerate(zip(line,line[1:])):
        face=[(x,y1,z),(u,y1,h),(u,y2,h),(x,y2,z)]
        b.patch(face,'Asphalt.Dark' if i==4 else 'Stone.Slate')
        faces.append(face)
        for side in (-1,1):
            v=y+(half-.56)*side
            b.beam((x,v,z+.006),(u,v,h+.006),.094,.01,'Paving.Edge')
            wall=y+side*(half-.12)
            b.loft([(x,wall-.174,z-.14),(u,wall-.174,h-.14),(u,wall+.174,h-.14),(x,wall+.174,z-.14)],
                   [pt(p,.672) for p in rect((x+u)*.5,wall,u-x,.348)],'Stone.Slate')
        if i in (0,4):continue
        n=round((u-x)/.357)
        for j in range(n):
            t=(j+.37)/n
            for s in (-1,1):
                b.beam((x+(u-x)*t,y,z+(h-z)*t+.008),
                       (x+(u-x)*t+.117,y+(half-.636)*s,z+(h-z)*t-.001),.041,.021,'Stone.Granite')
    for side in (-1,1):
        wall=y+side*(half-.12)
        b.box((x1+x2)*.5,wall,.701,x2-x1,.411,.067,'Stone.Slate')
        b.box((x1+x2)*.5,wall,.744,x2-x1,.422,.029,'Stone.Granite')
        for j in range(32):
            x=x1+.14+(x2-x1-.28)*j/31
            b.box(x,wall,.936,.042,.052,.383,'Metal.Black')
            b.box(x,wall,.79,.094,.099,.088,'Metal.Iron')
        b.tube((x1,wall,1.128),(x2,wall,1.128),.035,'Metal.Black',8)
        nav.block('下沉车道石护墙与黑栏杆',(x1+x2)/2,wall,x2-x1,.411,-4,1.165)
        for x in (-76,-66,-58):
            v=wall-side*.19
            b.box(x,v,-.591,1.379,.031,.363,'Metal.Black')
            for j in range(4):
                for s in (-1,1):
                    b.beam((x+j*.295-.549,v-side*.031,-.591),(x+j*.295-.394,v-side*.031,-.591+s*.132),.013,.066,'Paving.Edge')
    b.box(x2-3.18,y,.326,6.36,2*half+.003,.653,'Stone.Basalt')
    b.box(x2-6.395,y,.23,.115,2*half+.085,.287,'Stone.Granite')
    b.box(x2-.1,y,-1.624,.20,2*half-.379,4.589,'Metal.Iron')
    for j in range(28):
        b.box(x2-.227,y,-3.71+j*.123,.106,2*half-.731,.096,'Metal.Frame')
    for j in (-1,1):
        b.box(x2-4.99,y+j*1.297,-.054,1.979,.171,.083,'Light.Hall')
    for j in range(37): b.box(x1+.926,y+(j-18)*.117,-.021,.221,.034,.018,'Metal.Iron')
    b.link('下沉车道 · 压槽路面与挡土墙')
    nav.block('地库卷帘门',x2-.159,y,.326,2*half,-4,1)
    nav.surface('汇德楼西前下沉车道','garage',faces)
    nav.block('地库顶板侧缘',x2-3.184,y,6.365,2*half+.007,-.001,.653)
    nav.opening('地库坡口',(x1,y1+.31),(x1,y2-.31),0,3.73)
    nav.teleport('汇德楼西望台',(-91.29,130.62,.013),(0,166,18))
    # 从横街左转入坡。坡口北缘留在校内行车道净宽以外。
    turn=[(-103.2,132.22),(-98.64,126.504),(-93.46,y1),(x1,y1),(x1,y2),(-89.35,132.22)]
    b=Mesh()
    b.prism(turn,-.152,.013,'Asphalt')
    for p,q in zip(turn,turn[1:4]):b.beam(pt(p,.018),pt(q,.018),.127,.018,'Paving.Edge')
    b.link('地库 · 喇叭形进坡口')
    nav.deck('地库进坡口','paving',turn,.013)
    nav.routes({'下沉坡道至卷帘门':[(-101.46,138.28),(-98.7,132.648),(-95.42,129.32),(x1-3,y),(x2-.93,y)]})

def build():
    group('11 石刻 · 地库与南门灯具')
    gate_lights()
    garage()
