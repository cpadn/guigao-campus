"""在 Blender 后台直接复建同一版校园。用法见上级使用说明。"""
from pathlib import Path
import runpy
import sys
import bpy

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
dst = Path(sys.argv[sys.argv.index('--')+1]).resolve()
dst.mkdir(parents=True, exist_ok=True)
if any((dst/('campus.'+x)).exists() for x in ('glb','blend','json')):
    raise FileExistsError('请指定新的输出目录，以保留现有成果')
sys.path.insert(0, str(here))
sys.argv = ['blender','--',str(here/'campus.py'),str(dst)]
bpy.ops.wm.read_factory_settings(use_empty=True)
runpy.run_path(str(here/'campus.py'), run_name='__main__')
if 'FINISHED' not in bpy.ops.wm.save_as_mainfile(filepath=str(dst/'campus.blend')):
    raise RuntimeError('BLEND 保存失败')
status = bpy.ops.export_scene.gltf(filepath=str(dst/'campus.glb'), export_format='GLB',
    export_extras=True, export_cameras=False, export_lights=False, use_visible=True, use_active_scene=True)
if 'FINISHED' not in status:
    raise RuntimeError('GLB 导出失败')
print('校园复建完成', dst)
