"""用法见全校验收.md。只读复开 BLEND，以同一场景顺次渲染，无桌面，无另存，无贴图合成。"""
import sys,bpy,json,time,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import cameras
from illumination import twilight,sunshine,EVENING,DAY,BOARD

args=sys.argv[sys.argv.index('--')+1:]
dst=Path(args[0])
dst.mkdir(parents=True,exist_ok=True)
samples,width=int(args[1]),int(args[2])
s=bpy.context.scene
if args[3]=='三轮':
    from compositions import CHECKPOINT
    assert len(args[4:])==16 and args[4:]==[k.split('_')[0] for k in CHECKPOINT]
    assert (width,samples)==(1280,16)
    selected=CHECKPOINT
elif args[3]=='全校':
    from compositions import shots
    selected={k:v for k,v in shots.items() if not args[4:] or k.split('_')[0] in args[4:]}
else:
    selected=json.loads(Path(args[3]).read_text('utf8'))
s.render.engine='CYCLES'
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.color_depth='16' if width>=1920 else '8'
s.render.image_settings.compression=34
s.render.use_persistent_data=True
s.cycles.use_denoising=True
s.cycles.samples=samples
s.cycles.use_adaptive_sampling=True
s.cycles.adaptive_threshold=.012 if samples>=40 else .024
s.cycles.adaptive_min_samples=max(4,samples//5)
s.cycles.device='CPU'
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.refresh_devices()
if any(d.type=='OPTIX' for d in prefs.devices):
    prefs.compute_device_type='OPTIX'
    for d in prefs.devices:d.use=d.type=='OPTIX'
    s.cycles.device='GPU'
if args[3]=='三轮':
    info=json.loads(Path(bpy.data.filepath).with_suffix('.json').read_text('utf8'))
    assert list(selected)==info['checkpoint'][:len(selected)]
    assert all(info['views'][k]['focalMM']==v[2] for k,v in selected.items())
print('BLEND',bpy.data.filepath,hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
      bpy.app.version_string,'Cycles',s.cycles.device,'samples',s.cycles.samples,flush=True)
night=False
for name,(eye,look,focal,lighting,*options) in selected.items():
    exposure=options[0] if options else None
    mark=time.time()
    if lighting=='dusk':
        if not night:twilight(s)
        night=True
        s.view_settings.exposure=.287 if exposure==None else exposure
    else:
        assert not night,'日景在前、夜景在后'
        sunshine(s,lighting=='west',.124 if exposure==None else exposure)
        if lighting in ('board','plan'):s.world=bpy.data.worlds[BOARD]
    w=int(width*float(options[1])) if width>=1920 and len(options)>1 else width
    key='18_全校地块' if lighting=='plan' else name
    cameras.VIEWS[key]=eye,look,focal
    cameras.camera(s,key,w,round(w*9/16))
    s.render.filepath=str(dst/(name+'.png'))
    print('RENDER',json.dumps(dict(name=name,eye=eye,target=look,focal=focal,lighting=lighting,
           size=[w,s.render.resolution_y],exposure=s.view_settings.exposure,world=s.world.name,
           engine=s.render.engine,samples=s.cycles.samples,projection=s.camera.data.type),
           ensure_ascii=False),flush=True)
    assert 'FINISHED' in bpy.ops.render.render(write_still=True)
    print('FINISH',name,round(time.time()-mark,2),flush=True)

