param(
    [switch]$NoOpen
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Root = $PSScriptRoot
$hasCampus = (Test-Path (Join-Path $Root '模型\campus.glb')) -or (Test-Path (Join-Path $Root '模型\campus.glb.gz'))
if (-not (Test-Path (Join-Path $Root 'index.html')) -or -not $hasCampus) {
    Write-Host '未检测到完整校园文件（缺少 index.html 或 模型\campus.glb / campus.glb.gz）。' -ForegroundColor Red
    Write-Host '请先右键压缩包选择【全部解压缩】，再双击解压文件夹里的「启动漫游.cmd」！' -ForegroundColor Yellow
    exit 1
}

$code = @'
using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading;
using System.Threading.Tasks;

public class GuigaoStaticServer : IDisposable {
    private readonly string _root;
    private readonly HashSet<string> _allowed;
    private readonly TcpListener _listener;
    private readonly CancellationTokenSource _cts = new CancellationTokenSource();

    public int Port { get; private set; }

    public GuigaoStaticServer(string root) {
        _root = Path.GetFullPath(root);
        _allowed = new HashSet<string>(StringComparer.OrdinalIgnoreCase) {
            "/", "/index.html", "/模型/campus.glb", "/模型/campus.json", "/模型/dorm_sd202.glb", "/模型/dorm-w31.glb"
        };
        foreach (var folder in new[] { "app", "vendor" }) {
            string dir = Path.Combine(_root, folder);
            if (!Directory.Exists(dir)) continue;
            foreach (var file in Directory.GetFiles(dir, "*", SearchOption.AllDirectories)) {
                string rel = "/" + file.Substring(_root.Length).TrimStart('\\', '/').Replace('\\', '/');
                _allowed.Add(rel);
            }
        }
        _listener = new TcpListener(IPAddress.Loopback, 0);
        _listener.Start();
        Port = ((IPEndPoint)_listener.LocalEndpoint).Port;
    }

    public void StartBackground() {
        Task.Run(async () => {
            while (!_cts.IsCancellationRequested) {
                try {
                    var client = await _listener.AcceptTcpClientAsync();
                    var _ = Task.Run(() => HandleClient(client));
                } catch {
                    if (_cts.IsCancellationRequested) break;
                }
            }
        });
    }

    private static string GetMime(string path) {
        string ext = Path.GetExtension(path).ToLowerInvariant();
        switch (ext) {
            case ".html": return "text/html; charset=utf-8";
            case ".js":
            case ".mjs": return "text/javascript; charset=utf-8";
            case ".css": return "text/css; charset=utf-8";
            case ".json": return "application/json; charset=utf-8";
            case ".glb": return "model/gltf-binary";
            case ".gltf": return "model/gltf+json";
            case ".svg": return "image/svg+xml";
            case ".png": return "image/png";
            case ".jpg":
            case ".jpeg": return "image/jpeg";
            case ".webp": return "image/webp";
            case ".bin": return "application/octet-stream";
            case ".wasm": return "application/wasm";
            default: return "application/octet-stream";
        }
    }

    private void HandleClient(TcpClient client) {
        using (client) {
            client.NoDelay = true;
            client.ReceiveTimeout = 15000;
            client.SendTimeout = 60000;
            try {
                using (var ns = client.GetStream()) {
                    var rawHeaders = ReadRequestHeaders(ns);
                    if (string.IsNullOrEmpty(rawHeaders)) return;
                    var lines = rawHeaders.Split(new[] { "\r\n", "\n" }, StringSplitOptions.None);
                    var reqLine = lines.Length > 0 ? lines[0].Trim() : "";
                    if (string.IsNullOrEmpty(reqLine)) return;
                    bool acceptGzip = false;
                    for (int i = 1; i < lines.Length; i++) {
                        if (lines[i].StartsWith("Accept-Encoding:", StringComparison.OrdinalIgnoreCase) &&
                            lines[i].IndexOf("gzip", StringComparison.OrdinalIgnoreCase) >= 0) {
                            acceptGzip = true;
                            break;
                        }
                    }
                    var parts = reqLine.Split(' ');
                    if (parts.Length < 2) return;
                    string method = parts[0].ToUpperInvariant();
                    string rawTarget = parts[1];
                    int qIdx = rawTarget.IndexOf('?');
                    if (qIdx >= 0) rawTarget = rawTarget.Substring(0, qIdx);
                    string reqPath = Uri.UnescapeDataString(rawTarget);

                    if (method != "GET" && method != "HEAD") {
                        WriteSimple(ns, "405 Method Not Allowed", "Method Not Allowed");
                        return;
                    }
                    if (!_allowed.Contains(reqPath)) {
                        WriteSimple(ns, "404 Not Found", "Not Found");
                        return;
                    }
                    if (reqPath == "/") reqPath = "/index.html";
                    string localPath = Path.GetFullPath(Path.Combine(_root, reqPath.TrimStart('/').Replace('/', Path.DirectorySeparatorChar)));
                    if (!localPath.StartsWith(_root, StringComparison.OrdinalIgnoreCase)) {
                        WriteSimple(ns, "404 Not Found", "Not Found");
                        return;
                    }

                    // 支持无缝返回无损压缩版 campus.glb.gz，实现克隆即玩
                    if (string.Equals(reqPath, "/模型/campus.glb", StringComparison.OrdinalIgnoreCase)) {
                        string gzPath = localPath + ".gz";
                        bool rawExists = File.Exists(localPath);
                        bool gzExists = File.Exists(gzPath);
                        bool useGz = gzExists && (!rawExists || File.GetLastWriteTimeUtc(gzPath) > File.GetLastWriteTimeUtc(localPath));
                        if (useGz) {
                            var gzInfo = new FileInfo(gzPath);
                            if (acceptGzip) {
                                string gzHeader =
                                    "HTTP/1.1 200 OK\r\n" +
                                    "Content-Type: model/gltf-binary\r\n" +
                                    "Content-Encoding: gzip\r\n" +
                                    "Vary: Accept-Encoding\r\n" +
                                    "Content-Length: " + gzInfo.Length + "\r\n" +
                                    "Cache-Control: no-cache\r\n" +
                                    "Cross-Origin-Resource-Policy: same-origin\r\n" +
                                    "Connection: close\r\n\r\n";
                                byte[] gzHdrBytes = Encoding.ASCII.GetBytes(gzHeader);
                                ns.Write(gzHdrBytes, 0, gzHdrBytes.Length);
                                if (method == "GET") {
                                    using (var fs = new FileStream(gzPath, FileMode.Open, FileAccess.Read, FileShare.Read, 65536)) {
                                        fs.CopyTo(ns, 65536);
                                    }
                                }
                                ns.Flush();
                                return;
                            } else {
                                string plainHeader =
                                    "HTTP/1.1 200 OK\r\n" +
                                    "Content-Type: model/gltf-binary\r\n" +
                                    "Cache-Control: no-cache\r\n" +
                                    "Cross-Origin-Resource-Policy: same-origin\r\n" +
                                    "Connection: close\r\n\r\n";
                                byte[] pHdrBytes = Encoding.ASCII.GetBytes(plainHeader);
                                ns.Write(pHdrBytes, 0, pHdrBytes.Length);
                                if (method == "GET") {
                                    using (var fs = new FileStream(gzPath, FileMode.Open, FileAccess.Read, FileShare.Read, 65536))
                                    using (var gzs = new GZipStream(fs, CompressionMode.Decompress)) {
                                        gzs.CopyTo(ns, 65536);
                                    }
                                }
                                ns.Flush();
                                return;
                            }
                        }
                    }

                    if (!File.Exists(localPath)) {
                        WriteSimple(ns, "404 Not Found", "Not Found");
                        return;
                    }

                    var fi = new FileInfo(localPath);
                    string header =
                        "HTTP/1.1 200 OK\r\n" +
                        "Content-Type: " + GetMime(localPath) + "\r\n" +
                        "Content-Length: " + fi.Length + "\r\n" +
                        "Cache-Control: no-cache\r\n" +
                        "Cross-Origin-Resource-Policy: same-origin\r\n" +
                        "Connection: close\r\n\r\n";
                    byte[] hdrBytes = Encoding.ASCII.GetBytes(header);
                    ns.Write(hdrBytes, 0, hdrBytes.Length);
                    if (method == "GET") {
                        using (var fs = new FileStream(localPath, FileMode.Open, FileAccess.Read, FileShare.Read, 65536)) {
                            fs.CopyTo(ns, 65536);
                        }
                    }
                    ns.Flush();
                }
            } catch {
                // Ignore client abort / broken pipe
            }
        }
    }

    private static string ReadRequestHeaders(NetworkStream ns) {
        var ms = new MemoryStream();
        int b;
        while (ms.Length < 16384 && (b = ns.ReadByte()) != -1) {
            ms.WriteByte((byte)b);
            if (ms.Length >= 4) {
                byte[] arr = ms.ToArray();
                int n = arr.Length;
                if (arr[n-4] == '\r' && arr[n-3] == '\n' && arr[n-2] == '\r' && arr[n-1] == '\n') {
                    break;
                }
            }
        }
        return Encoding.ASCII.GetString(ms.ToArray());
    }

    private static void WriteSimple(NetworkStream ns, string status, string body) {
        byte[] bodyBytes = Encoding.UTF8.GetBytes(body);
        string header =
            "HTTP/1.1 " + status + "\r\n" +
            "Content-Type: text/plain; charset=utf-8\r\n" +
            "Content-Length: " + bodyBytes.Length + "\r\n" +
            "Connection: close\r\n\r\n";
        byte[] hdrBytes = Encoding.ASCII.GetBytes(header);
        ns.Write(hdrBytes, 0, hdrBytes.Length);
        ns.Write(bodyBytes, 0, bodyBytes.Length);
        ns.Flush();
    }

    public void Dispose() {
        _cts.Cancel();
        try { _listener.Stop(); } catch {}
    }
}
'@

if (-not ('GuigaoStaticServer' -as [type])) {
    Add-Type -TypeDefinition $code -Language CSharp
}

$srv = New-Object GuigaoStaticServer($Root)
try {
    $srv.StartBackground()
    $url = "http://127.0.0.1:$($srv.Port)/"
    Write-Output $url
    Write-Host '贵高校园漫游已就绪（Windows 原生免安装模式，无需 Python）。' -ForegroundColor Green
    Write-Host '游览时请保留本窗口，退出时按 Ctrl+C 或直接关闭窗口。'
    if (-not $NoOpen) {
        Start-Process $url
    }
    while ($true) {
        Start-Sleep -Seconds 1
    }
} finally {
    $srv.Dispose()
}
