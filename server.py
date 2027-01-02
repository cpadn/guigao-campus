"""本地预览。只向回环地址提供漫游所需的文件。支持直接无缝读取无损压缩的 campus.glb.gz。"""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import gzip
import webbrowser
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parent
FILES = {"/", "/index.html", "/模型/campus.glb", "/模型/campus.json", "/模型/dorm_sd202.glb", "/模型/dorm-w31.glb"}
for folder in ("app", "vendor"):
    FILES.update("/" + x.relative_to(ROOT).as_posix() for x in (ROOT/folder).rglob("*") if x.is_file())


class Campus(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript",
                      ".mjs": "text/javascript", ".glb": "model/gltf-binary", ".json": "application/json"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def send_head(self):
        req_path = unquote(urlsplit(self.path).path)
        if req_path not in FILES:
            self.send_error(404)
            return None

        # 优先支持免解压直传 campus.glb.gz，实现克隆即玩（若本地存在更新的未压缩 campus.glb 则优先用本地）
        if req_path == "/模型/campus.glb":
            raw = ROOT / "模型" / "campus.glb"
            gz = ROOT / "模型" / "campus.glb.gz"
            use_gz = gz.exists() and (not raw.exists() or gz.stat().st_mtime > raw.stat().st_mtime)
            if use_gz:
                accept_enc = self.headers.get("Accept-Encoding", "")
                if "gzip" in accept_enc.lower():
                    f = gz.open("rb")
                    stat = gz.stat()
                    self.send_response(200)
                    self.send_header("Content-Type", "model/gltf-binary")
                    self.send_header("Content-Encoding", "gzip")
                    self.send_header("Vary", "Accept-Encoding")
                    self.send_header("Content-Length", str(stat.st_size))
                    self.send_header("Last-Modified", self.date_time_string(stat.st_mtime))
                    self.end_headers()
                    return f
                else:
                    f = gzip.open(gz, "rb")
                    self.send_response(200)
                    self.send_header("Content-Type", "model/gltf-binary")
                    self.end_headers()
                    return f

        return super().send_head()

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        super().end_headers()

    def log_message(self, fmt, *args):
        if len(args) < 2 or str(args[1]) not in ("200", "304"):
            super().log_message(fmt, *args)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--no-open", action="store_true", help="只启动服务，不打开浏览器")
    args = cli.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", 0), Campus) as http:
        url = f"http://127.0.0.1:{http.server_port}/"
        print(url, flush=True)
        print("贵高校园漫游已就绪。游览时保留本窗口，退出时按 Ctrl+C 或关闭窗口。", flush=True)
        if not args.no_open:
            webbrowser.open(url)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
