"""贵港市高级中学新校区。由 blender-model 以空场景执行，所有同批文件同名。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
from kit import scene,palette,close_fonts
import cameras, navdata, terrain, gate, plaza, huide, bridges, lakeside, pavilion, ornament, teaching
import hongde, athletics, courts, refectory, residence, exhibits, botany, streets

def build(dst):
    palette()
    botany.palette()
    terrain.build()
    gate.build()
    plaza.build()
    huide.build()
    bridges.build()
    lakeside.build()
    pavilion.build()
    teaching.build()
    hongde.build()
    for zone in (athletics,courts,refectory,residence):
        zone.build()
        navdata.routes(zone.ROUTES)
    ornament.build()
    exhibits.build()
    navdata.interiors()
    navdata.indoor_routes()
    streets.build()
    close_fonts()
    cameras.light(scene)
    navdata.save(dst)
    import nanyuan
    nanyuan.viewpoints()

if __name__=='__main__':
    build(Path(sys.argv[sys.argv.index('--')+2]))

