import {MANIFEST, LOCAL, VERSION} from './resource-manifest.js';

// 所有数据请求共用队列。只占用正在接收数据的时段，校验及退避不占槽。
const pending=[];
let active=0;
function drain(){
  while(active<3 && pending.length){
    pending.sort((a,b)=>a.priority()-b.priority());
    const job=pending.shift();
    job.signal.removeEventListener('abort',job.cancel);
    active++;
    Promise.resolve().then(job.run).then(job.resolve,job.reject).finally(()=>{active--;drain()});
  }
}
function schedule(priority,signal,run){
  return new Promise((resolve,reject)=>{
    signal.throwIfAborted();
    const job={priority,signal,run,resolve,reject,cancel(){
      const i=pending.indexOf(job);
      if(i>=0)pending.splice(i,1);
      reject(signal.reason);
    }};
    signal.addEventListener('abort',job.cancel,{once:true});
    pending.push(job);
    drain();
  });
}
function delay(ms,signal){
  return new Promise((resolve,reject)=>{
    signal.throwIfAborted();
    const timer=setTimeout(()=>{signal.removeEventListener('abort',abort);resolve()},ms);
    function abort(){clearTimeout(timer);reject(signal.reason)}
    signal.addEventListener('abort',abort,{once:true});
  });
}

export function resolveAsset(source){
  const url=new URL(source,location.href);
  const path=decodeURIComponent(url.pathname);
  let entry=Object.hasOwn(MANIFEST,path)&&MANIFEST[path];
  if(url.origin!==location.origin||!entry)throw Error('资源不在本版清单中');
  // 缺少浏览器 gzip 流 API 时才走鉴权后的完整原文。本次计划从一开始按原文长度计量。
  if(!LOCAL&&typeof DecompressionStream==='undefined'&&entry.sha&&entry.parts?.some(p=>p.encoding==='gzip')){
    entry={size:entry.size,sha:entry.sha,mime:entry.mime};
  }
  const parts=entry.parts||[{url:url.href,size:entry.size,sha:entry.sha}];
  const total=parts.reduce((sum,p)=>sum+(p.wireSize??p.size),0);
  if(!total||parts.reduce((sum,p)=>sum+p.size,0)!==entry.size||
      (entry.wireSize!=null&&total!==entry.wireSize))throw Error('资源清单长度不一致');
  return {url,path,entry,parts,total};
}

// 仅缓存已通过压缩态、原文双重校验的字节。网络请求不再走不可计量的 HTTP 缓存。
const cacheName='guigao-assets-'+VERSION;
const allowed=new Map();
for(const entry of Object.values(MANIFEST)){
  for(const p of entry.parts||[])allowed.set(p.wireSha||p.sha,p.wireSize??p.size);
}
const diskLimit=128*1024*1024;
const diskKey=hash=>new URL('/__gg_cache__/'+VERSION+'/'+hash,location.origin).href;
let cachePromise,writeQueue=Promise.resolve(),queuedWrites=0;
async function openCache(){
  if(LOCAL||!globalThis.isSecureContext)return null;
  try{
    return await (cachePromise??=caches.open(cacheName).catch(()=>null));
  }catch{return null}
}
// 用户禁用网站数据、配额不足或磁盘繁忙时继续使用本次会话的内存。
async function softRead(read){
  let timer;
  try{return await Promise.race([read(),new Promise(r=>{timer=setTimeout(()=>r(null),1500)})])}
  catch{return null}
  finally{clearTimeout(timer)}
}
async function diskRead(hash){
  const cache=await openCache();
  const hit=await cache?.match(diskKey(hash));
  return hit?new Uint8Array(await hit.arrayBuffer()):null;
}
function diskWrite(hash,wire){
  // 存储服务失去响应时，不让排队的写入长期持有整个场景。
  if(queuedWrites>=6||!allowed.has(hash))return;
  queuedWrites++;
  writeQueue=writeQueue.then(async()=>{
    const cache=await openCache();
    if(!cache)return;
    const keys=await cache.keys();
    let used=wire.length;
    const victims=[];
    for(const request of keys){
      const sha=request.url.split('/').pop();
      if(!allowed.has(sha)){await cache.delete(request);continue}
      if(sha!==hash){used+=allowed.get(sha);victims.push([request,allowed.get(sha)])}
    }
    while(used>diskLimit&&victims.length){
      const [key,bytes]=victims.shift();
      await cache.delete(key);
      used-=bytes;
    }
    const put=()=>cache.put(diskKey(hash),new Response(wire));
    try{await put()}catch(e){
      if(e.name==='QuotaExceededError'&&victims.length){
        // 仅回收自己的数据，最多补写一次。
        let need=wire.length;
        for(const [key,size] of victims){await cache.delete(key);if((need-=size)<=0)break}
        await put();
      }
    }
  }).catch(()=>{}).finally(()=>{queuedWrites--});
}
const partial=new Map();
let retained=0;
function forget(hash){
  if(partial.has(hash)){retained-=partial.get(hash).length;partial.delete(hash)}
}
function remember(hash,wire){
  forget(hash);
  partial.set(hash,wire);
  retained+=wire.length;
  while(retained>96*1024*1024)forget(partial.keys().next().value);
}

async function verify(bytes,size,sha){
  if(bytes.length!==size)throw Error('资源长度不符');
  // 开发版允许在没有 Web Crypto 的离线非安全上下文中按原文件长度及 GLB 头检查。
  if(LOCAL&&!globalThis.crypto?.subtle)return;
  if(!sha||!globalThis.crypto?.subtle)throw Error('缺少 SHA-256 校验环境或摘要');
  const digest=await crypto.subtle.digest('SHA-256',bytes);
  const hex=Array.from(new Uint8Array(digest),v=>v.toString(16).padStart(2,'0')).join('');
  if(hex!==sha)throw Error('SHA-256 校验不符');
}
async function unpack(wire,p){
  if(p.encoding&&p.encoding!=='gzip')throw Error('不支持的分块编码');
  if(p.encoding!=='gzip'){await verify(wire,p.size,p.sha);return wire}
  await verify(wire,p.wireSize,p.wireSha);
  const stream=new Blob([wire]).stream().pipeThrough(new DecompressionStream('gzip'));
  const bytes=new Uint8Array(await new Response(stream).arrayBuffer());
  await verify(bytes,p.size,p.sha);
  return bytes;
}

async function download(p,signal,slot,report){
  signal.throwIfAborted();
  const request=new AbortController();
  const cancel=()=>request.abort(signal.reason);
  signal.addEventListener('abort',cancel,{once:true});
  let timer,reader;
  function arm(ms,reason){
    clearTimeout(timer);
    timer=setTimeout(()=>request.abort(Error(reason)),ms);
  }
  try{
    slot.phase=LOCAL?'打开本地文件':'正在连接';
    slot.lastData=performance.now();
    arm(35000,'连接超时');
    const res=await fetch(p.url,{credentials:'same-origin',mode:'same-origin',cache:'no-store',
      signal:request.signal,redirect:'error'});
    if(res.status!==200||!res.body){
      const err=Error([401,403].includes(res.status)?'授权已失效，请刷新页面':'HTTP '+res.status);
      err.permanent=[400,401,403,404,410].includes(res.status);
      throw err;
    }
    const expected=p.wireSize??p.size;
    const bytes=new Uint8Array(expected);
    reader=res.body.getReader();
    arm(45000,'等待数据超时');
    for(;;){
      const {done,value}=await reader.read();
      if(done)break;
      if(!value?.byteLength)continue;
      arm(45000,'数据传输停滞');
      if(slot.live+value.length>expected)throw Error('资源长度超出清单');
      bytes.set(value,slot.live);
      slot.live+=value.length;
      slot.lastData=performance.now();
      slot.peak=Math.max(slot.peak,slot.live);
      slot.phase=LOCAL?'正在读取':'正在下载';
      report(value.length);
    }
    if(slot.live!==expected)throw Error('数据提前结束');
    return bytes;
  }catch(error){
    const cause=request.signal.aborted?request.signal.reason:error;
    request.abort();
    throw cause;
  }finally{
    clearTimeout(timer);
    signal.removeEventListener('abort',cancel);
    reader?.releaseLock();
  }
}

async function piece(slot,signal,priority,report){
  const p=slot.part,hash=p.wireSha||p.sha;
  if(!LOCAL&&allowed.has(hash)){
    const cached=partial.get(hash) || await softRead(()=>diskRead(hash));
    signal.throwIfAborted();
    if(cached){
      slot.phase='校验缓存';
      try{
        const raw=await unpack(cached,p);
        slot.cached=cached.length;
        slot.done=true;
        remember(hash,cached);
        return raw;
      }catch{
        forget(hash);
        openCache().then(c=>c?.delete(diskKey(hash))).catch(()=>{});
      }
    }
  }
  for(let attempt=0;attempt<4;attempt++){
    signal.throwIfAborted();
    slot.live=0;
    slot.phase='排队中';
    try{
      const wire=await schedule(priority,signal,()=>download(p,signal,slot,report));
      slot.phase='正在校验';
      report(0,true);
      const raw=await unpack(wire,p);
      if(!LOCAL&&allowed.has(hash)){remember(hash,wire);diskWrite(hash,wire)}
      slot.done=true;
      slot.retry='';
      return raw;
    }catch(error){
      signal.throwIfAborted();
      slot.live=0;
      if(error.permanent||attempt>=3)throw error;
      slot.retry='重试 '+(attempt+1)+'/3';
      slot.phase='等待重试';
      report(0,true);
      await delay(800*2**attempt+Math.random()*300,signal);
    }
  }
}

// 滑动窗口按实际到达量测速。已完成量只计一份，每次重试从该块的零偏移重新累计。
export function rateMeter(){
  const samples=[];
  let started=0,last=0;
  return (n=0)=>{
    const now=performance.now();
    if(n){
      if(!last||now-last>4000){started=now;samples.length=0}
      last=now;
      const prev=samples.at(-1);
      if(prev&&now-prev.t<150)prev.n+=n;
      else samples.push({t:now,n});
    }
    while(samples.length&&samples[0].t<now-4000)samples.shift();
    const elapsed=Math.min(4000,now-started);
    if(now-last>3000||elapsed<450||!samples.length)return 0;
    return samples.reduce((sum,s)=>sum+s.n,0)*1000/elapsed;
  };
}
export async function transfer(asset,decode,{onProgress,signal,priority=0}={}){
  const {parts,path,entry,total}=asset,controller=new AbortController();
  const abort=()=>controller.abort(signal.reason);
  signal?.throwIfAborted();
  signal?.addEventListener('abort',abort,{once:true});
  const rank=typeof priority==='function'?priority:()=>priority;
  let offset=0,cursor=0,stage='',lastReport=-Infinity,received=0;
  const rate=rateMeter();
  const slots=parts.map(part=>{
    const slot={part,offset,phase:'排队中',retry:'',cached:0,live:0,peak:0,done:false};
    offset+=part.size;
    return slot;
  });
  function report(n=0,force=false){
    received+=n;
    const speed=rate(n);
    if(!onProgress||signal?.aborted||(!force&&performance.now()-lastReport<140))return;
    lastReport=performance.now();
    let loaded=0,cached=0,peak=0,verified=0;
    for(const s of slots){
      loaded+=s.live;
      cached+=s.cached;
      peak+=s.cached+s.peak;
      if(s.done)verified+=s.cached+s.live;
    }
    const left=total-loaded-cached;
    const current=slots.filter(s=>!s.done);
    const retry=current.find(s=>s.retry);
    const active=retry||current.find(s=>s.phase!=='排队中');
    const idle=active&&['正在下载','正在读取','正在连接'].includes(active.phase)&&
      performance.now()-active.lastData>3000;
    const phase=stage||((retry?retry.retry+' · ':'')+
      (idle?'等待数据':active?.phase||'正在校验'));
    const ready=stage==='已就绪';
    onProgress({path,label:entry.label||path.split('/').pop(),loaded,total,cached,peak,verified,received,
      speed:left>0?speed:0,eta:speed&&left>0&&!retry?Math.ceil(left/speed):null,
      phase,local:LOCAL,retrying:!!retry,percent:ready?100:Math.min(99,Math.floor(100*peak/total))});
  }
  const timer=onProgress?setInterval(()=>report(),450):null;
  try{
    report(0,true);
    const result=parts.length>1?new Uint8Array(entry.size):null;
    let single;
    async function next(){
      while(cursor<slots.length){
        controller.signal.throwIfAborted();
        const s=slots[cursor++];
        const raw=await piece(s,controller.signal,rank,report);
        controller.signal.throwIfAborted();
        if(result)result.set(raw,s.offset);
        else single=raw;
        report(0,true);
      }
    }
    const count=Math.min(rank()>=2?1:2,slots.length);
    await Promise.all(Array.from({length:count},next));
    const bytes=result||single;
    stage='正在校验';
    report(0,true);
    if(result&&entry.sha)await verify(bytes,entry.size,entry.sha);
    signal?.throwIfAborted();
    stage=path.endsWith('.glb')?'解析模型':path.endsWith('.jpg')?'解码贴图':'解析数据';
    report(0,true);
    const data=await decode(bytes);
    signal?.throwIfAborted();
    stage='已就绪';
    report(0,true);
    if(!LOCAL)for(const s of slots)forget(s.part.wireSha||s.part.sha);
    return data;
  }catch(e){
    controller.abort();
    for(const slot of slots)if(!slot.done)slot.live=0;
    stage='载入失败';
    report(0,true);
    throw e;
  }finally{
    clearInterval(timer);
    signal?.removeEventListener('abort',abort);
  }
}
