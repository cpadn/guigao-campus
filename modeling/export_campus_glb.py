"""
从总装文件 campus_master.blend 一键导出网页漫游所需的 campus.glb。
不修改 campus_master.blend 本身，直接读取所有 Link 进来的 MOD 模块。
用法：
  blender --background modeling/campus_master.blend --python modeling/export_campus_glb.py -- 模型/campus.glb
"""
import gzip
import shutil
import sys
from pathlib import Path
import bpy


def main():
    here = Path(__file__).resolve().parent
    default_out = (here.parent / "模型" / "campus.glb").resolve()
    if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 1:
        out_path = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    else:
        out_path = default_out

    out_path.parent.mkdir(parents=True, exist_ok=True)

    # 1. 检查所有 Link 库路径是否完整，防止导出残缺场景
    missing_libs = []
    for lib in bpy.data.libraries:
        abs_p = Path(bpy.path.abspath(lib.filepath))
        if not abs_p.exists():
            missing_libs.append(f"{lib.filepath} -> {abs_p}")
    if missing_libs:
        raise FileNotFoundError("检测到缺失的子模块文件，已中止导出:\n" + "\n".join(missing_libs))

    # 2. 检查贴图是否存在（兼容 Link 子库的相对路径）
    missing_imgs = []
    for img in bpy.data.images:
        if img.source == "FILE" and not img.packed_file and img.filepath:
            abs_p = Path(bpy.path.abspath(img.filepath, library=img.library))
            if not abs_p.exists():
                missing_imgs.append(f"{img.name}: {img.filepath} -> {abs_p}")
    if missing_imgs:
        raise FileNotFoundError("检测到缺失的公共贴图，已中止导出:\n" + "\n".join(missing_imgs))

    # 3. 导出 GLB（与官方 rebuild.py 参数完全一致）
    print(f"[EXPORT] 开始导出 GLB -> {out_path}")
    status = bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        export_extras=True,
        export_cameras=False,
        export_lights=False,
        use_visible=True,
        use_active_scene=True,
    )
    if "FINISHED" not in status:
        raise RuntimeError(f"GLB 导出失败: {status}")

    size_mb = out_path.stat().st_size / (1024 * 1024)
    print(f"[OK] 导出完成: {out_path} ({size_mb:.2f} MB)")

    # 4. 同步生成无损 gzip 版 campus.glb.gz（约 32 MB，可直接入库实现克隆即玩）
    gz_path = out_path.with_name(out_path.name + ".gz")
    with out_path.open("rb") as f_in, gzip.open(gz_path, "wb", compresslevel=6) as f_out:
        shutil.copyfileobj(f_in, f_out)
    gz_mb = gz_path.stat().st_size / (1024 * 1024)
    print(f"[OK] 同步生成无损压缩包: {gz_path} ({gz_mb:.2f} MB，可直接提交 Git)")


if __name__ == "__main__":
    main()
