"""构建与复开实染用相机。机位和目标都是未缩放的 Blender xyz，焦距是 mm。"""
import bpy
from mathutils import Vector
from math import radians
from plan import S, AZIMUTH

VIEWS={
    'campus':((262,-437,478),(-26,141,4),28.71),
    '01_南门正视':((-.26,-26.35,1.74),(0,1,10.94),16.18),
    '02_汇德楼正视':((-1.18,94.23,2.6),(0,168,23.41),21.16),
    '03_汇德楼侧视':((-87.25,110.4,4.2),(-9.12,171,22.37),21.29),
    '04_龙湖荷花亭':((15.3,230.92,6.46),(26.65,241.24,5.42),23.115),
    '05_龙湖双桥':((100,97,190),(-57,267,0),27.45),
    '06_中轴鸟瞰':((7.35,-117,76),(-1.2,88,3.18),28.1),
    '07_西桥起坡':((-119.4,136,1.82),(-124.7,199,2.83),34),
    '08_回望南门':((.5,156.5,7.45),(0,56,15.26),21.7),
    '10_四塔全景':((.32,-45.6,2.56),(0,2,9.35),16.85),
    '11_汇德楼全貌':((-8.8,81.3,3.9),(0,168,23.5),23.61),
    '09_临水步道':((9.57,267.61,-.58),(24,296,-1.03),25),
    '12_桥侧平台':((-84,251,-.07),(-121,206,-.112),30),
    '13_东桥与北渠':((19,210,29),(-1,355,-4),33),
    '15_凉亭木构':((22.289,238.63,5.49),(31.71,238.9,6.064),22.2),
    '16_荷花拼花':((15.98,226.47,15.78),(26.13,239.279,5.41),22.54),
    '18_全校地块':((-19,278,807),(-19,278,0),33),
    '17_柳岸回望':((14.762,275.664,-.65),(-9.98,250.3,-1.172),29),
    '6277_北岸南望':((-66.7,327.6,2.12),(6.4,185,15.85),29.86),
    'U07_启德楼东望':((-220.03,29.3,15.89),(-97.8,28.27,16.9),46.44),
    '21_门廊与石阶':((19.94,133.538,3.21),(1.39,159.74,8.268),24.35),
    '14_临水近景':((-108,257,1.14),(-101,220,-1.49),25),
    '22_湖岸护栏':((15.652,275.19,-.761),(13.67,276.96,-1.127),24.15),
}
from plaza import VIEWS as SQUARE
VIEWS.update(SQUARE)

def camera(s,key,width=1920,height=1080):
    v,t,lens=VIEWS[key]
    cam=s.camera
    if not cam:
        cam=bpy.data.objects.new('机位 · 校园',bpy.data.cameras.new('取景'))
        s.collection.objects.link(cam)
        s.camera=cam
    # 复开不同道数的 BLEND 也按文件内比例取景。
    scale=s.get('campusScale',S)
    cam.location=Vector(v)*scale
    cam.rotation_euler=(Vector(t)*scale-cam.location).to_track_quat('-Z','Y').to_euler()
    if key=='18_全校地块':
        cam.data.type='ORTHO'
        cam.data.ortho_scale=697*scale
        height=width
    else:
        cam.data.type='PERSP'
    cam.data.lens=lens
    cam.data.sensor_width=36
    cam.data.clip_start=.07
    cam.data.clip_end=2000
    s.render.resolution_x=width
    s.render.resolution_y=height
    s.render.resolution_percentage=100

def light(s):
    s.unit_settings.system='METRIC'
    s['campusScale']=S
    s['axisClockwise']=AZIMUTH
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=.328
    s.render.engine='CYCLES'
    s['reviewEyeHeight']=1.56*S
    s['reviewFovY']=50.
    s.cycles.max_bounces=7
    s.cycles.diffuse_bounces=4
    s.cycles.glossy_bounces=3
    s.cycles.sample_clamp_indirect=18
    s.cycles.use_denoising=True
    s.render.image_settings.color_mode='RGB'
    s.cycles.transparent_max_bounces=12
    sun=bpy.data.objects.new('晴日 · 东南',bpy.data.lights.new('午前日照','SUN'))
    s.collection.objects.link(sun)
    sun.data.energy=3.48
    sun.data.color=(1,.906,.816)
    sun.data.angle=radians(4.38)
    sun.location=(90,-32,158)
    sun.rotation_euler=Vector((-.592,.814,-1.205)).to_track_quat('-Z','Y').to_euler()
    from illumination import install,sunshine,BOARD
    from navdata import info
    install(s,info)
    sunshine(s,False,-.138)
    # 默认打开即为晴昼天空，正交总平另用 BOARD。
    camera(s,'campus')
