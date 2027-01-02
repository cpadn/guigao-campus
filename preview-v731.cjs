const http=require('http'),fs=require('fs'),path=require('path'),{spawn}=require('child_process');
const root=__dirname,port=Number(process.env.PREVIEW_PORT||8780);
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.mjs':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.json':'application/json','.glb':'model/gltf-binary','.svg':'image/svg+xml','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp','.woff2':'font/woff2','.mp3':'audio/mpeg','.wav':'audio/wav'};
http.createServer((req,res)=>{try{if(!['GET','HEAD'].includes(req.method))return res.writeHead(405).end();let url=decodeURIComponent(new URL(req.url,'http://localhost').pathname);if(url==='/')url='/index.html';if(!(/^\/(app|vendor|模型)\//.test(url)||url==='/index.html'))return res.writeHead(404).end();let file=path.resolve(root,'.'+url);if(!file.startsWith(root+path.sep))return res.writeHead(403).end();let s=fs.statSync(file);if(!s.isFile())return res.writeHead(404).end();res.writeHead(200,{'Content-Type':mime[path.extname(file).toLowerCase()]||'application/octet-stream','Content-Length':s.size,'Cache-Control':'no-cache','Cross-Origin-Resource-Policy':'same-origin'});if(req.method==='HEAD')return res.end();fs.createReadStream(file).pipe(res)}catch{res.writeHead(404).end()}}).listen(port,'127.0.0.1',()=>{let u='http://127.0.0.1:'+port+'/';console.log('V7.3.1 campus: '+u);if(!process.argv.includes('--no-open')){let chrome='C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';let c=fs.existsSync(chrome)?spawn(chrome,[u],{detached:true,stdio:'ignore',windowsHide:false}):spawn('cmd.exe',['/c','start','',u],{detached:true,stdio:'ignore',windowsHide:true});c.unref();}});






