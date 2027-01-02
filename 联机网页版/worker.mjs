/*!
 * 云上贵高 · Cloud GuiGao
 * 原创项目主创 / Project Leads: ZYJ & YJY
 * 项目主页: https://guigao.pages.dev/
 * 初始开发年份: 2026
 */
import { DurableObject } from 'cloudflare:workers';
import chunks from './chunks.json';
const CAP=30,V=2,FIRE=new Set(['crackers','fountain','shell','butterfly']),OUTFITS=new Set(['uniform','daily','summer','gg_summer_polo','gg_autumn_jacket','xiaonaiwa','girl_1','man_1']),GEARS=new Set(['hand','crackers','fountain','shell','butterfly','sparkler','gatling','snowman','snowball','basketball']);
const BALL_HOMES=[
  {id:'ball-1',courtKey:'篮球场十片 · 01',home:[-246.8,0.17,-247.8]},
  {id:'ball-2',courtKey:'篮球场十片 · 02',home:[-228.1,0.17,-247.8]},
  {id:'ball-3',courtKey:'篮球场十片 · 03',home:[-209.4,0.17,-247.8]},
  {id:'ball-4',courtKey:'篮球场十片 · 05',home:[-172.0,0.17,-247.8]},
  {id:'ball-5',courtKey:'篮球场十片 · 07',home:[-228.1,0.17,-281.0]},
  {id:'ball-6',courtKey:'篮球场十片 · 09',home:[-190.7,0.17,-281.0]},
  {id:'ball-7',courtKey:'露天球场 · 01',home:[-150.5,0.17,-247.8]},
  {id:'ball-8',courtKey:'露天球场 · 02',home:[-150.5,0.17,-281.0]},
  {id:'ball-9',courtKey:'跑道东球场 · 01',home:[-84.6,0.17,-385.5]},
  {id:'ball-10',courtKey:'跑道东球场 · 02',home:[-84.6,0.17,-418.7]},
  {id:'ball-11',courtKey:'体育馆南馆 · 室内球场',home:[-228.4,2.26,-344.2]},
  {id:'ball-12',courtKey:'体育馆南馆 · 室内球场',home:[-228.4,2.26,-352.2]}
];
const validVec=(v,max=45)=>Array.isArray(v)&&v.length===3&&v.every(Number.isFinite)&&Math.hypot(...v)<=max;
const makeBalls=()=>{const m=new Map();for(const s of BALL_HOMES){const jx=(Math.random()*2-1)*3.6,jz=(Math.random()*2-1)*5.2;const p=[+(s.home[0]+jx).toFixed(3),s.home[1],+(s.home[2]+jz).toFixed(3)];m.set(s.id,{id:s.id,courtKey:s.courtKey,home:s.home,state:'free',holder:null,p,v:[0,0,0],updatedAt:Date.now(),scoredAt:0})}return m};
const STYLES={body:['双层','三层','胖萌'],hat:['红毛线帽','黑礼帽','虎头帽','无'],scarf:['大红','贵高蓝白','暖金','无'],nose:['胡萝卜','红圆鼻','树枝'],face:['煤球笑脸','弯弯眼','酷墨镜'],arms:['树枝','扫帚','小红灯笼','福字牌'],buttons:['煤球','金扣','无']};
const enc=new TextEncoder();
const hex=b=>[...new Uint8Array(b)].map(v=>v.toString(16).padStart(2,'0')).join('');
const safeEqual=(a,b)=>{if(typeof a!=='string'||typeof b!=='string')return false;const x=enc.encode(a),y=enc.encode(b);let d=x.length^y.length;for(let i=0;i<Math.max(x.length,y.length);i++)d|=(x[i]||0)^(y[i]||0);return d===0};
const digest=async k=>hex(await crypto.subtle.digest('SHA-256',enc.encode('guigao-beta-cookie-v2:'+k)));
const token=()=>hex(crypto.getRandomValues(new Uint8Array(24)));
const validPos=p=>Array.isArray(p)&&p.length===3&&p.every(Number.isFinite)&&Math.abs(p[0])<=5000&&p[1]>=-30&&p[1]<=2000&&Math.abs(p[2])<=5000;
const validQuat=q=>Array.isArray(q)&&q.length===4&&q.every(Number.isFinite)&&Math.abs(Math.hypot(...q)-1)<.04;
const validName=n=>typeof n==='string'&&n.trim().length>0&&n.trim().length<=16&&!/[\u0000-\u001f\u007f]/.test(n);
const near=(p,pos,d)=>validPos(pos)&&Math.hypot(...pos.map((x,i)=>x-p.state.p[i]))<=d;
const goodStyle=s=>s&&typeof s==='object'&&Object.entries(STYLES).every(([k,v])=>v.includes(s[k]));
const blank=()=>({p:[0,0,41.05],yaw:0,speed:0,anim:'idle',outfit:'uniform',gear:'hand',holding:false,defending:false,grounded:true,crouching:false,vy:0});
function gate(msg=''){return new Response('<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>网上贵高 · Beta 0.4</title><style>*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 20% 0%,#26484a,#101b25 60%);color:#edf4f5;font:16px system-ui;min-height:100vh;display:grid;place-items:center}main{width:min(420px,90vw);padding:32px;background:#172b32;border:1px solid #43616a;border-radius:22px;box-shadow:0 24px 90px #071217aa}p{color:#bdcdd1;line-height:1.6}input,button{width:100%;border-radius:12px;padding:14px 16px;font:inherit;margin-top:10px}input{border:1px solid #678087;background:#10242b;color:white}button{background:#e1edbb;color:#182526;border:0;font-weight:700;cursor:pointer}small{color:#f7bbad}.joinNotice{margin:18px 0 4px;padding:14px 16px;border:1px solid #dbe9ad;border-radius:12px;background:#dce9b7;color:#192c22;text-align:center;font-weight:750;line-height:1.45}.joinNotice strong{display:block;font-size:24px;letter-spacing:1px;font-variant-numeric:tabular-nums}</style><main><small>GUIGAO ONLINE · V7.3.3</small><h1>网上贵高</h1><p>V7.3.3 · 10人联机内测。请输入项目管理员提供的访问码，模型与房间仅供受邀校友体验。</p><div class="joinNotice" role="note">加入我们，qq：<strong>826164845</strong></div><form action="/login" method="post"><input type="password" name="code" placeholder="内测访问码" autocomplete="off" required maxlength="128"><button type="submit">进入校园</button></form><small>'+msg+'</small></main></html>',{status:msg?403:200,headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store','X-Robots-Tag':'noindex, nofollow','Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"}})}
// V7.3.3 — this dispatch runs after the existing login and /room checks.
// The compressed files are independent gzip members. A .bin response contains
// the gzip bytes as application data, never as a Content-Encoding.
const partIndex = new Map();
for (const entry of Object.values(chunks)) {
  let size = 0, wireSize = 0;
  for (const part of entry.parts) {
    if (!part.url.startsWith('/chunks/') || (part.encoding && part.encoding !== 'gzip')) {
      throw new Error('Invalid chunk manifest');
    }
    size += part.size;
    wireSize += part.wireSize ?? part.size;
    partIndex.set(part.url, part);
  }
  if (size !== entry.size || (entry.wireSize != null && wireSize !== entry.wireSize)) {
    throw new Error('Inconsistent chunk lengths');
  }
}

function privateHeaders(type, length) {
  return {
    'Content-Type': type,
    'Content-Length': String(length),
    'Cache-Control': 'private, no-cache, no-transform',
    'Vary': 'Cookie',
    'X-Content-Type-Options': 'nosniff',
    'X-Robots-Tag': 'noindex, nofollow'
  };
}

async function readPart(env, origin, part) {
  // Only manifest URLs; do not forward cookies, range/conditional headers or
  // retry query parameters to the assets binding.
  const source = new Request(new URL(part.url, origin), {
    headers: { 'Accept-Encoding': 'identity' }, redirect: 'manual'
  });
  const res = await env.ASSETS.fetch(source);
  if (res.status !== 200 || !res.body) throw new Error('Missing chunk');
  const bytes = await res.arrayBuffer();
  if (bytes.byteLength !== (part.wireSize ?? part.size) ||
      hex(await crypto.subtle.digest('SHA-256', bytes)) !== (part.wireSha ?? part.sha)) {
    throw new Error('Corrupt chunk');
  }
  return bytes;
}

// Stream direct /...glb, JSON, image and binary requests in the original
// representation. Never buffer a complete model in the Worker. The manifest
// binds each verified wire digest to its independent gzip member and raw size.
async function directBody(env, origin, entry) {
  let index = 0, reader = null, count = 0, cancelled = false;
  let first = await readPart(env, origin, entry.parts[0]);
  const source = new ReadableStream({
    async pull(controller) {
      for (;;) {
        if (cancelled) return;
        if (index === entry.parts.length) { controller.close(); return; }
        const part = entry.parts[index];
        if (!reader) {
          const wire = first ?? await readPart(env, origin, part);
          first = null;
          if (cancelled) return;
          const body = new Response(wire).body;
          reader = (part.encoding === 'gzip'
            ? body.pipeThrough(new DecompressionStream('gzip')) : body).getReader();
          count = 0;
        }
        const {done, value} = await reader.read();
        if (cancelled) return;
        if (done) {
          reader.releaseLock();
          reader = null;
          if (count !== part.size) throw new Error('Incomplete chunk');
          index++;
          continue;
        }
        count += value.byteLength;
        if (count > part.size) {
          await reader.cancel();
          throw new Error('Oversized chunk');
        }
        controller.enqueue(value);
        return;
      }
    },
    cancel(reason) { cancelled = true; return reader?.cancel(reason); }
  });
  // Workers derive Content-Length from the body. A regular stream is used
  // only in runtimes without the Workers fixed-length stream implementation.
  if (typeof FixedLengthStream === 'undefined') return source;
  const fixed = new FixedLengthStream(entry.size);
  source.pipeTo(fixed.writable).catch(() => {
    // pipeTo propagates errors to the response and cancels on client abort.
  });
  return fixed.readable;
}

async function servePrivateAsset(req, env, url) {
  let path;
  try { path = decodeURIComponent(url.pathname); }
  catch { return new Response('Bad request', {status:400}); }
  const head = req.method === 'HEAD';
  if (path === '/chunks.json') {
    const body = enc.encode(JSON.stringify(chunks));
    const headers = privateHeaders('application/json; charset=utf-8', body.length);
    headers['Cache-Control'] = 'private, no-store, no-transform';
    return new Response(head ? null : body, {headers});
  }
  try {
    if (path === '/chunks' || path.startsWith('/chunks/')) {
      const part = partIndex.get(path);
      if (!part) return new Response('Not found', {status:404});
      const headers = privateHeaders('application/octet-stream', part.wireSize ?? part.size);
      return new Response(head ? null : await readPart(env, url.origin, part), {headers});
    }
    if (Object.hasOwn(chunks, path)) {
      const entry = chunks[path];
      const headers = privateHeaders(entry.mime, entry.size);
      return new Response(head ? null : await directBody(env, url.origin, entry), {headers});
    }
  } catch {
    return new Response('Resource unavailable', {
      status:502, headers:{'Cache-Control':'no-store'}
    });
  }
  const response = await env.ASSETS.fetch(req);
  const headers = new Headers(response.headers);
  headers.set('Cache-Control', /\.(html|js|mjs|css)$/.test(path) || path === '/'
    ? 'private, no-store' : 'private, no-cache');
  headers.append('Vary', 'Cookie');
  headers.set('X-Robots-Tag', 'noindex, nofollow');
  headers.set('X-Content-Type-Options', 'nosniff');
  return new Response(head ? null : response.body, {status:response.status, headers});
}

export default {
 async fetch(req,env,ctx){
   const url=new URL(req.url);
   // Only the designated Pages entry and local development are open.
   const local=url.hostname==='127.0.0.1'||url.hostname==='localhost';
   if(!local&&url.hostname!=='guigao.pages.dev')return new Response('旧联机入口已停止，请使用 https://guigao.pages.dev/',{status:410,headers:{'Content-Type':'text/plain; charset=utf-8','Cache-Control':'no-store'}});
   if(url.pathname==='/health')return Response.json({ok:true,version:V,release:"V7.3.3",publicLabel:"Beta 0.4",capacity:CAP,configured:true,inviteRequired:false},{headers:{'Cache-Control':'no-store'}});
   if(url.pathname==='/room'){
      if(req.headers.get('Upgrade')?.toLowerCase()!=='websocket'||req.headers.get('Origin')!==url.origin)return new Response('Forbidden',{status:403});
      return env.ROOM.getByName('beta').fetch(req);
   }
   if(!['GET','HEAD'].includes(req.method))return new Response('Method not allowed',{status:405});
   return servePrivateAsset(req, env, url);
 }
};
export class Room extends DurableObject {
 constructor(ctx,env){super(ctx,env);this.sockets=new Map();this.reserved=new Map();this.objects=new Map();this.balls=makeBalls();this.weather=0;this.pending=false;
   ctx.blockConcurrencyWhile(async()=>{const world=await ctx.storage.get('world');if(world){this.weather=world.weather||0;this.objects=new Map((world.objects||[]).map(o=>[o.netId,o]))}const rs=await ctx.storage.get('reserved');for(const p of rs||[])if(Date.now()-p.disconnectedAt<=30000)this.reserved.set(p.token,p);for(const ws of ctx.getWebSockets()){const p=ws.deserializeAttachment();this.sockets.set(ws,p||{joined:false,connectedAt:Date.now(),last:Date.now(),count:0,windowStart:Date.now()})}this.prune()})}
 releaseHeldBalls(playerId,pos){for(const b of this.balls.values()){if(b.holder===playerId){b.state='free';b.holder=null;if(validPos(pos))b.p=[pos[0],Math.max(0.17,pos[1]+0.35),pos[2]];b.v=[0,0.4,0];b.updatedAt=Date.now();this.event({event:'ball_update',ball:b})}}}
 snapshot(){return [...this.sockets.values()].filter(p=>p.joined).map(p=>({id:p.id,name:p.name,...p.state}))}
 send(ws,m){try{ws.send(JSON.stringify(m))}catch{}}
 broadcast(m){for(const [ws,p] of this.sockets)if(p.joined)this.send(ws,m)}
 event(m){this.broadcast({type:'world',...m})}
 schedule(){if(this.pending)return;this.pending=true;setTimeout(()=>{this.pending=false;this.broadcast({type:'snapshot',t:Date.now(),players:this.snapshot()})},90)}
 async saveWorld(){await this.ctx.storage.put('world',{weather:this.weather,objects:[...this.objects.values()]})}
 async saveReserved(){await this.ctx.storage.put('reserved',[...this.reserved.values()])}
 prune(){const t=Date.now();for(const [k,p] of this.reserved)if(t-p.disconnectedAt>30000)this.reserved.delete(k);for(const [k,o] of this.objects)if((o.litAt&&t-o.litAt>16000)||t-o.createdAt>1800000){this.objects.delete(k);this.event({event:'remove',netId:k})}}
 async fetch(req){if(req.headers.get('Upgrade')?.toLowerCase()!=='websocket')return new Response('Not found',{status:404});this.prune();for(const [ws,p] of this.sockets){if(!p.joined&&Date.now()-p.connectedAt>15000){this.sockets.delete(ws);try{ws.close(4008,'join timeout')}catch{}}}if(this.sockets.size>=40)return new Response('Busy',{status:503});const pair=new WebSocketPair(),client=pair[0],server=pair[1];this.ctx.acceptWebSocket(server);const st={joined:false,connectedAt:Date.now(),last:Date.now(),windowStart:Date.now(),count:0,violations:0};this.sockets.set(server,st);server.serializeAttachment(st);return new Response(null,{status:101,webSocket:client})}
 async webSocketMessage(ws,raw){let p=this.sockets.get(ws)||ws.deserializeAttachment();if(!p)return;const now=Date.now();this.prune();p.last=now;if(now-p.windowStart>=1000){p.windowStart=now;p.count=0}if(++p.count>25){p.violations=(p.violations||0)+1;if(p.violations>5)try{ws.close(4008,'rate limit')}catch{};return}
 const error=(message,close=false)=>{this.send(ws,{type:'error',message});if(close)try{ws.close(4008,'invalid request')}catch{}};
 try{
 if(typeof raw!=='string'||enc.encode(raw).length>2048)return error('无效消息',true);
 let m;try{m=JSON.parse(raw)}catch{return error('无效消息')};if(!m||typeof m!=='object'||Array.isArray(m))return error('无效消息');
 if(m.type==='join'){
   if(p.joined)return error('已经加入');if(m.v!==V)return error('版本不一致，请刷新',true);
   if(!validName(m.name))return error('昵称需为1至16字',true);
   const old=typeof m.resume==='string'?this.reserved.get(m.resume):null;
   if(old){this.reserved.delete(m.resume);p={...old,joined:true,last:now,count:0,windowStart:now,seq:-1};delete p.disconnectedAt;await this.saveReserved()}
   else {if(this.snapshot().length+this.reserved.size>=CAP)return error('房间已满（30人）',true);p={...p,joined:true,id:crypto.randomUUID(),token:token(),name:m.name.trim(),seq:-1,state:blank()}}
   // New joins start at blank().outfit; a resume keeps its last valid outfit.
   if(OUTFITS.has(m.outfit))p.state={...p.state,outfit:m.outfit};
   this.sockets.set(ws,p);this.send(ws,{type:'welcome',id:p.id,resume:p.token,capacity:CAP,players:this.snapshot(),objects:[...this.objects.values()],balls:[...this.balls.values()],weather:this.weather,t:now,v:V});this.schedule();return;
 }
 if(!p.joined)return error('尚未加入',true);
 if(m.type==='ping'){this.send(ws,{type:'pong',t:m.t});return}
 if(m.type==='leave'){this.releaseHeldBalls(p.id,p.state?.p);this.sockets.delete(ws);this.broadcast({type:'left',id:p.id});p.joined=false;ws.serializeAttachment({joined:false});ws.close(1000,'leave');if(!this.snapshot().length&&!this.reserved.size){this.objects.clear();this.balls=makeBalls();this.weather=0;await this.saveWorld()}return}
 if(m.type==='chat'){
   if(!p.stateAt)return error('请等待位置同步');
   if(typeof m.text!=='string')return error('请输入文字');
   const body=m.text.trim().normalize('NFC');
   if(!body||Array.from(body).length>80||enc.encode(body).length>360||/[\u0000-\u001f\u007f-\u009f]/u.test(body))return error('请输入1至80字的单行消息');
   if(now-(p.chatAt||0)<1200)return error('请稍等再发言');
   p.chatAt=now;
   const channel=m.channel??'nearby';if(channel!=='nearby'&&channel!=='global')return error('未知聊天频道');
   const event={type:'chat',id:p.id,name:p.name,text:body,channel,t:now};
   for(const [peer,q] of this.sockets){
     if(!q.joined)continue;
     if(channel==='global'||peer===ws||q.stateAt&&Math.abs(q.state.p[1]-p.state.p[1])<=3.2&&Math.hypot(...q.state.p.map((v,i)=>v-p.state.p[i]))<=25)this.send(peer,event);
   }
   return;
 }
 if(m.type==='world'){
   if(!p.stateAt)return error('等待角色位置同步');
   if(m.event==='weather'){if(!Number.isInteger(m.mode)||m.mode<0||m.mode>2||now-(p.weatherAt||0)<500)return error('天气操作无效');p.weatherAt=now;this.weather=m.mode;if(this.weather!==2)for(const [k,o] of this.objects)if(o.kind==='snowman')this.objects.delete(k);await this.saveWorld();this.event({event:'weather',mode:this.weather});return}
   if(m.event==='place'){const kind=m.kind;if(!(FIRE.has(kind)||kind==='snowman'&&this.weather===2&&goodStyle(m.style)))return error('道具类型或天气不符合放置条件');if(!near(p,m.p,6))return error('放置距离无效，请靠近并稍等位置同步');if(!validQuat(m.q)||!Number.isFinite(m.yaw)||Math.abs(m.yaw)>1e6)return error('道具方向无效');if(now-(p.placeAt||0)<300||this.objects.size>=45||[...this.objects.values()].filter(x=>x.owner===p.id).length>=12)return error('道具数量或频率已达上限');if([...this.objects.values()].some(x=>Math.hypot(...x.p.map((n,i)=>n-m.p[i]))<.65))return error('这里已有道具');p.placeAt=now;const item={netId:crypto.randomUUID(),owner:p.id,kind,p:m.p,q:m.q,yaw:Math.atan2(Math.sin(m.yaw),Math.cos(m.yaw)),createdAt:now};if(kind==='snowman')item.style=Object.fromEntries(Object.keys(STYLES).map(k=>[k,m.style[k]]));this.objects.set(item.netId,item);await this.saveWorld();this.event({event:'placed',item});return}
   if(m.event==='ignite'){const o=this.objects.get(m.netId);if(!o||!FIRE.has(o.kind)||o.litAt||!near(p,o.p,4))return error('这个烟花不可点燃');o.litAt=now;await this.saveWorld();this.event({event:'ignited',netId:o.netId,by:p.id,litAt:now,t:now});return}
   if(m.event==='remove'){const o=this.objects.get(m.netId);if(o?.kind!=='snowman'||o.owner!==p.id)return error('只能撤销自己的雪人');this.objects.delete(o.netId);await this.saveWorld();this.event({event:'remove',netId:o.netId});return}
   if(m.event==='snowball'){if(this.weather!==2||!near(p,m.p,4)||!Array.isArray(m.vel)||m.vel.length!==3||!m.vel.every(Number.isFinite)||Math.hypot(...m.vel)>32||now-(p.ballAt||0)<250)return error('雪球操作无效');p.ballAt=now;this.event({event:'snowball',by:p.id,p:m.p,vel:m.vel});return}
   if(m.event==='ball_pickup'){
     const b=this.balls.get(m.ballId);if(!b||b.state==='held'&&b.holder!==p.id)return;
     const ref=validPos(m.p)?m.p:p.state.p;
     if(b.state==='free'&&Math.hypot(b.p[0]-ref[0],b.p[2]-ref[2])>8)return error('离篮球太远');
     this.releaseHeldBalls(p.id,ref);
     b.state='held';b.holder=p.id;b.p=ref;b.v=[0,0,0];b.updatedAt=now;
     this.event({event:'ball_update',ball:b});return;
   }
   if(m.event==='ball_drop'){
     const b=this.balls.get(m.ballId);if(!b||b.holder!==p.id)return;
     b.state='free';b.holder=null;if(validPos(m.p))b.p=m.p;b.v=validVec(m.v,20)?m.v:[0,0.4,0];b.updatedAt=now;
     this.event({event:'ball_update',ball:b});return;
   }
   if(m.event==='ball_launch'){
     const b=this.balls.get(m.ballId);if(!b||b.holder!==p.id)return;
     if(!validPos(m.p)||!validVec(m.v,38))return error('投篮参数无效');
     b.state='flight';b.holder=null;b.p=m.p;b.v=m.v;b.updatedAt=now;
     this.event({event:'ball_launch',ballId:b.id,by:p.id,byName:p.name,kind:m.kind==='pass'?'pass':'shoot',p:m.p,v:m.v,spin:validVec(m.spin,40)?m.spin:[0,0,0],targetHoop:Number.isInteger(m.targetHoop)?m.targetHoop:-1,green:!!m.green,forceMiss:!!m.forceMiss,shotType:typeof m.shotType==='string'?m.shotType.slice(0,16):'jump',from3pt:!!m.from3pt,passTo:typeof m.passTo==='string'?m.passTo:null});return;
   }
   if(m.event==='ball_steal'){
     if(now-(p.stealAt||0)<750)return;
     const b=this.balls.get(m.ballId);if(!b||b.state!=='held'||!b.holder||b.holder===p.id)return;
     let holderPeer=null;for(const q of this.sockets.values())if(q.joined&&q.id===b.holder){holderPeer=q;break}
     if(!holderPeer||!holderPeer.stateAt)return;
     const dist=Math.hypot(holderPeer.state.p[0]-p.state.p[0],holderPeer.state.p[2]-p.state.p[2]);
     if(dist>3.4||Math.abs(holderPeer.state.p[1]-p.state.p[1])>2.2)return;
     p.stealAt=now;
     if(dist>1.65&&Math.random()>0.72)return;
     this.releaseHeldBalls(p.id,p.state.p);
     b.state='held';b.holder=p.id;b.p=p.state.p;b.v=[0,0,0];b.updatedAt=now;
     this.event({event:'ball_stolen',ballId:b.id,by:p.id,byName:p.name,from:holderPeer.id});return;
   }
   if(m.event==='ball_block'){
     const b=this.balls.get(m.ballId);if(!b||b.state!=='flight')return;
     if(!validPos(m.p)||!validVec(m.v,30))return;
     b.p=m.p;b.v=m.v;b.updatedAt=now;
     this.event({event:'ball_blocked',ballId:b.id,by:p.id,byName:p.name,p:m.p,v:m.v});return;
   }
   if(m.event==='ball_score'){
     const b=this.balls.get(m.ballId);if(!b||now-(b.scoredAt||0)<1400)return;
     if(!Number.isInteger(m.hoopId)||m.hoopId<0||m.hoopId>=64)return;
     b.scoredAt=now;
     this.event({event:'ball_scored',ballId:b.id,hoopId:m.hoopId,points:m.points===3?3:2,swish:!!m.swish,green:!!m.green,shotType:typeof m.shotType==='string'?m.shotType.slice(0,16):'jump',shooterId:p.id,shooterName:p.name});return;
   }
   if(m.event==='ball_rest'){
     const b=this.balls.get(m.ballId);if(!b||b.state==='held')return;
     if(validPos(m.p)){b.state='free';b.p=m.p;b.v=[0,0,0];b.updatedAt=now;
       const off=Math.hypot(b.p[0]-b.home[0],b.p[2]-b.home[2]);
       if(off>38){b.p=[...b.home];b.v=[0,1.6,0];this.event({event:'ball_update',ball:b});}
     }return;
   }
   return error('未知互动');
 }
 if(m.type!=='state'||!Number.isSafeInteger(m.seq)||m.seq<=p.seq||!validPos(m.p)||!Number.isFinite(m.yaw)||Math.abs(m.yaw)>Math.PI*4||!Number.isFinite(m.speed)||m.speed<0||m.speed>65||!['idle','walk','run','skate','jump','crouch'].includes(m.anim))return error('状态无效');
 const d=Math.hypot(...m.p.map((n,i)=>n-p.state.p[i])),dt=Math.max(.1,(now-(p.stateAt||now))/1000);
 if(p.stateAt&&d>Math.min(600,dt*65+8)&&m.teleport!==true)return error('移动过快');if(m.teleport===true){if(p.teleportAt&&now-p.teleportAt<1500)return error('传送过快');p.teleportAt=now}
 p.seq=m.seq;p.stateAt=now;p.state={p:m.p,yaw:m.yaw,speed:m.speed,anim:m.anim,outfit:OUTFITS.has(m.outfit)?m.outfit:'uniform',gear:GEARS.has(m.gear)?m.gear:'hand',gesture:m.outfit==='xiaonaiwa'&&['wave','stretch_yawn','sit_swing','spin_cute'].includes(m.gesture)?m.gesture:'',holding:!!m.holding,defending:!!m.defending,grounded:m.grounded!==false,crouching:!!m.crouching,vy:Number.isFinite(m.vy)?Math.max(-50,Math.min(20,m.vy)):0};this.schedule();
 }finally{if(this.sockets.has(ws))try{ws.serializeAttachment(p)}catch{}}
 }
 async webSocketClose(ws){const p=this.sockets.get(ws)||ws.deserializeAttachment();this.sockets.delete(ws);if(p?.joined){this.releaseHeldBalls(p.id,p.state?.p);p.disconnectedAt=Date.now();this.reserved.set(p.token,p);await this.saveReserved();this.broadcast({type:'left',id:p.id})}try{ws.close(1000,'closed')}catch{}}
 async webSocketError(ws){await this.webSocketClose(ws)}
}
