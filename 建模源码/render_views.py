"""后台复开同版 BLEND 后运行。-- 输出目录 采样数 宽度 [视图编号 ...]"""
import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
from cameras import camera,VIEWS
args=sys.argv[sys.argv.index('--')+1:]
dst=Path(args[0])
dst.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene
s.render.engine='CYCLES'
s.render.image_settings.file_format='PNG'
s.cycles.use_denoising=True
s.cycles.samples=int(args[1])
s.cycles.adaptive_threshold=.014
s.cycles.device='CPU'
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.refresh_devices()
if any(d.type=='OPTIX' for d in prefs.devices):
    prefs.compute_device_type='OPTIX'
    for d in prefs.devices:d.use=d.type=='OPTIX'
    s.cycles.device='GPU'
s.render.use_persistent_data=True
print('BLEND',bpy.data.filepath,'Cycles',s.cycles.device,'samples',s.cycles.samples,flush=True)
for key in VIEWS:
    if args[3:]:
        if key.split('_')[0] not in args[3:]:continue
    elif key=='campus':continue
    width=int(args[2])
    camera(s,key,width,round(width*9/16))
    s.render.filepath=str(dst/(key+'.png'))
    print('RENDER',key,flush=True)
    assert 'FINISHED' in bpy.ops.render.render(write_still=True)
