"""IMG_6277/6981。临水廊架和西岸挑台，按实际伸出轮廓与低滩衔接。"""
from math import pi,sin,cos,atan2,dist
from kit import Mesh,pt,group,mix
from plan import (ARC_EDGE,ARC_BACK,ARC_A,ARC_R,ARC_DECK,ARC_Z,ARCADE,WEST,WEST_A,WEST_R,
                  WEST_EDGE,WEST_BACK,WEST_DECK,WEST_Z,SHORE,WATER,BANK,offset,polar,half_deck)
from details import panels
from foliage import tree
import navdata as nav

EAST,EAST_R,EAST_A,EAST_EDGE=half_deck(SHORE[105],SHORE[108],24)

def east():
    # B274、276、278。台背与东岸红砖道相接，拆除入口处旧直栏。
    back=offset(SHORE,-.79,True)[105:109]
    z=BANK+.083
    paving('二桥南弧形亲水台',EAST,EAST_R,EAST_A,EAST_EDGE,EAST_EDGE+back,z)
    arc=[polar(EAST,EAST_R-1.04,EAST_A+pi*i/20) for i in range(21)]
    path=offset(SHORE,-2.08,True)
    nav.routes({'东岸步道绕二桥南亲水台':[path[104],path[105],*arc[::-1],path[108]]})
    nav.teleport('二桥南亲水台',(*arc[12],z),(14,366,1.1))

def paving(name,center,rad,angle,edge,deck,z):
    b=Mesh()
    b.prism(deck,WATER-.13,z,'Lake.Paver')
    # 三角扇逐块与实体同高。陆侧口沿坡顶边线收口。
    faces=[[pt(p,z) for p in (center,a,c)] for a,c in zip(deck,deck[1:]+deck[:1])]
    nav.surface(name,'landing',faces)
    n=len(edge)-1
    for j in range(1,round(rad/.577)+1):
        r=min(rad-.13,.577*j)
        band=[pt(polar(center,r,angle+pi*i/n),z+.003) for i in range(n+1)]
        for p,q in zip(band,band[1:]):b.beam(p,q,.015,.005,'Paving.RedGap')
    for i,q in enumerate(edge):
        p=polar(center,.775 if i%2==0 else .494*rad,angle+pi*i/n)
        b.beam(pt(p,z+.004),pt(q,z+.004),.014,.005,'Paving.Joint')
    # 陆侧砖缝与弧铺共用放射分段，打断大块均质面。
    a,c=edge[-1],edge[0]
    back=deck[len(edge):]
    for j in range(1,21):
        k=j/21
        for i in range(len(back)-1):
            L=mix(mix(a,c,i/(len(back)-1)),back[i],k)
            R=mix(mix(a,c,(i+1)/(len(back)-1)),back[i+1],k)
            b.beam(pt(L,z+.003),pt(R,z+.003),.012,.004,'Paving.RedGap')
    for i in range(len(back)-1):
        for j in range(5):
            P=mix(a,c,(i+j/5)/(len(back)-1))
            Q=mix(back[i],back[i+1],j/5)
            b.beam(pt(P,z+.004),pt(Q,z+.004),.011,.004,'Paving.Joint')
    b.cyl(*center,z+.006,.78,.012,'Stone.Pearl',48)
    for p,q in zip(edge,edge[1:]):
        b.beam(pt(p,z-.041),pt(q,z-.041),.27,.137,'Stone.Marble')
        b.beam(pt(p,WATER+.237),pt(q,WATER+.237),.156,.661,'Stone.Pearl')
        if z>0:
            b.beam(pt(p,-.966),pt(q,-.966),.107,2.314,'Lake.Fascia')
    rail=[pt(polar(center,rad-.183,angle+pi*i/(n//2)),z+.028) for i in range(n//2+1)]
    panels(rail)
    nav.barrier(name+'黑铁护栏',rail,.105,WATER-.28,z+1.38)
    b.link(name+' · 径向弧铺与驳岸')

def gallery():
    group('08A 汇德楼北 · 半圆观景廊')
    paving('汇德北半圆廊台',ARCADE,ARC_R,ARC_A,ARC_EDGE,ARC_DECK,ARC_Z)
    b=Mesh()
    def at(f,r,h=0):return pt(polar(ARCADE,ARC_R-r,ARC_A+pi*f),ARC_Z+h)
    # 贯通半圈的深色双圈梁、薄金属包边和透空径向木格。灯槽朝外并略下探，水面看得见光源。
    for i in range(96):
        u,v=i/96,(i+1)/96
        for r,w,h,d,m in ((.315,.203,3.684,.247,'Lake.Bronze'),(2.436,.185,3.684,.246,'Lake.Bronze'),
            (.183,.099,3.827,.043,'Gold.Bronze'),(2.55,.074,3.839,.053,'Gold.Bronze'),
            (.186,.125,3.598,.108,'Light.LakeArc'),(.343,.166,3.535,.048,'Light.LakeArc'),
            (2.455,.118,3.548,.043,'Light.LakeArc')):
            b.beam(at(u,r,h),at(v,r,h),w+.002,d,m)
        for j in range(2):
            f=u+j/192
            b.beam(at(f,.115,3.83),at(f,2.586,3.83),.116,.102,'Wood.Rose')
    for i in range(11):
        f=i/10
        x,y,z=at(f,1.46)
        b.cyl(x,y,z+.14,.217,.28,'Stone.Marble',12)
        b.cyl(x,y,z+.309,.172,.081,'Metal.Zinc',12)
        b.box(x,y,z+1.935,.216,.216,3.31,'Lake.Bronze',ARC_A+pi*f)
        for d in (.346,2.364):
            b.tube((x,y,z+3.052),at(f,d,3.555),.057,'Lake.Bronze',8)
        b.beam(at(f,.228,3.561),at(f,2.518,3.561),.148,.142,'Lake.Bronze')
        nav.disk('半圆廊架立柱',x,y,.217,z-.11,z+3.614)
    # B315 救生圈挂在黑栏内侧，白色四段反光带。
    from kit import material,lettering
    material('Lake.Rescue','ff581f',.41)
    for f in (.28,.69):
        def buoy(j):return at(f+.009*sin(pi*j/16),.338,.766+.352*cos(pi*j/16))
        for j in range(32):
            b.tube(buoy(j),buoy(j+1),.082,'Metal.White' if j%8 in (0,1) else 'Lake.Rescue',9)
        for k in (-.004,.004):
            b.beam(at(f+k,.15,1.106),at(f+k,.435,1.106),.032,.037,'Metal.Zinc')
        g=f+.084
        a=ARC_A+pi*g-pi/2
        x,y,z=at(g,.276,.705)
        b.box(x,y,z,1.02,.046,.61,'Sign.Navy',a)
        for line,h in [('水深危险',.819),('当心溺水',.571)]:
            lettering(line,*at(g,.306,h),.744,.163,.009,'Metal.White','simhei.ttf',angle=a)
    b.link('汇德楼北 · 黄铜光槽与半圆廊架')
    # 正对汇德楼后路，廊内沿与岸顶贯通。
    back=offset(SHORE,-12.25,True)
    for sign,i in [(-1,66),(1,74)]:
        p=offset(SHORE,-3.58,True)[i]
        q=back[i]
        panels([pt(p,ARC_Z),pt(q,ARC_Z)])
        nav.barrier('廊台侧栏'+str(sign),[p,q],.092,BANK-.15,1.492)
    inner=[at(i/24,3.73)[:2] for i in range(25)]
    nav.routes({'汇德后路至廊台': [(-36.1,200.6),ARC_BACK[4],ARCADE,inner[12]],
                '暖金廊架下半周':inner,'廊台两端横穿':[offset(SHORE,-1.96,True)[i] for i in range(66,75)]})
    nav.teleport('汇德楼北观景廊',(*inner[13],ARC_Z),(-53,304,-1.18))
    nav.opening('半圆廊台后路口',ARC_BACK[3],ARC_BACK[5],ARC_Z,12.)
    nav.info['lakeArc']={'center':nav.xyz((*ARCADE,ARC_Z)),'radius':nav.metric(ARC_R),
        'outline':nav.path2(ARC_DECK),'strip':nav.path3([at(i/96,.186,3.598) for i in range(97)]),
        'material':'Light.LakeArc'}

def west(shore_stairs):
    group('08B 龙湖西岸 · 孤树亲水挑台')
    paving('西岸半圆挑台',WEST,WEST_R,WEST_A,WEST_EDGE,WEST_DECK,WEST_Z)
    x,y=polar(WEST,2.08,WEST_A+pi/2)
    b=Mesh()
    for r,z,h,m in ((2.04,.094,.188,'Stone.Granite'),(1.944,.218,.121,'Stone.Slate'),
                    (1.926,.319,.115,'Stone.Marble'),(1.484,.383,.042,'Grass.Shade')):
        b.cyl(x,y,WEST_Z+z,r,h,m,48)
    b.link('西岸挑台 · 孤树坐池')
    tree(x,y,WEST_Z+.403,.913,6,False)
    nav.disk('挑台孤树池',x,y,2.05,WEST_Z-.1,WEST_Z+.42)
    start=offset(SHORE,-3.426,True)[325]
    end=offset(SHORE,-12.18,True)[325]
    shore_stairs('西岸观景台石阶 · 孤树',start,end,3.21)
    s=WEST_A+pi/2
    lead=polar(WEST,-15.47,s)
    path=[polar((x,y),3.24,s+pi*j/18) for j in range(37)]
    nav.routes({'北环路下行至孤树台':[lead,end,start,path[18],*path[19:]],
                '挑台绕树':path,'西岸挑台沿栏':[polar(WEST,WEST_R-1.25,WEST_A+pi*j/31) for j in range(32)]})
    nav.teleport('西岸孤树挑台',(*path[0],WEST_Z),(21.7,235.5,3.1))
    nav.info['westDeck']={'center':nav.xyz((*WEST,WEST_Z)),'radius':nav.metric(WEST_R),
                          'outline':nav.path2(WEST_DECK),'tree':nav.xyz((x,y,WEST_Z+.403))}

def arcade_steps(left,right):
    """环湖低滩通过两段贴岸石级进出高平台，避免上下两层步行面重叠。"""
    b=Mesh()
    route=[]
    for j,(a,c) in enumerate(((64,66),(76,74))):
        h0=BANK+.083
        # 两侧各有 36 mm 的收边，石板压上平台并压住第一块低滩砖。
        lap=.036/dist(left[a],left[c])
        def reach(line,t):return mix(line[a],line[c],t/14+(-lap if t==0 else lap if t==14 else 0))
        faces=[]
        path=[]
        for i in range(14):
            z=h0+(ARC_Z-h0)*(i+1)/14
            A,B=[reach(left,t) for t in (i,i+1)]
            C,D=[reach(right,t) for t in (i,i+1)]
            b.prism([A,C,D,B],BANK-.18,z,'Stone.Pearl' if i%2 else 'Bridge.Paver')
            b.beam(pt(mix(A,B,.035),z-.006),pt(mix(C,D,.035),z-.006),.033,.018,'Stone.Granite')
            faces.append([pt(p,z) for p in [A,C,D,B]])
            path.append(mix(mix(A,B,.5),mix(C,D,.5),.5))
        nav.surface('临廊石级'+('西' if j==0 else '东'),'step',faces)
        for edge in (left,right):
            u,v=pt(edge[a],h0),pt(edge[c],ARC_Z)
            b.beam(pt(u,h0+.19),pt(v,ARC_Z+.19),.117,.36,'Stone.Granite')
            b.tube(pt(u,h0+1.08),pt(v,ARC_Z+1.08),.045,'Metal.Iron',8)
            for k in range(29):
                p=mix(u,v,k/28)
                b.cyl(*p[:2],p[2]+.649,.033 if k%7==0 else .018,.872,'Metal.Iron',6)
            nav.barrier('廊台石级扶手',[u,v],.07,BANK-.15,ARC_Z+1.155)
        if not j:
            route.extend(path)
            route.extend(mix(left[i],right[i],.5) for i in range(66,75))
        else:route.extend(path[::-1])
    b.link('廊台两侧 · 青石级与铁扶手')
    nav.routes({'环湖步道 · 南岸至东岸':[mix(left[i],right[i],.5) for i in range(50,65)]+route+
                [mix(left[i],right[i],.5) for i in range(76,109)]})
