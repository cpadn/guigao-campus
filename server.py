"""本地预览。只向回环地址提供漫游所需的文件。"""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import webbrowser
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parent
FILES = {"/", "/index.html", "/模型/campus.glb", "/模型/campus.json", "/模型/dorm_sd202.glb"}
for folder in ("app", "vendor"):
    FILES.update("/" + x.relative_to(ROOT).as_posix() for x in (ROOT/folder).rglob("*") if x.is_file())

class Campus(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js":"text/javascript",
                      ".mjs":"text/javascript", ".glb":"model/gltf-binary", ".json":"application/json"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def send_head(self):
        if unquote(urlsplit(self.path).path) not in FILES:
            self.send_error(404)
            return
        return super().send_head()

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        super().end_headers()

    def log_message(self, fmt, *args):
        if len(args)<2 or str(args[1]) not in ('200', '304'):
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
