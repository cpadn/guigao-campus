/*!
 * 云上贵高 · Cloud GuiGao
 * 原创项目主创 / Project Leads: ZYJ & YJY
 * 项目主页: https://guigao.pages.dev/
 * 初始开发年份: 2026
 */
import {TextureLoader} from 'three';
import {GLTFLoader} from '../vendor/loaders/GLTFLoader.js';
import {transfer,resolveAsset,rateMeter} from './asset-transfer.js';
import {formatTransfer,loadVerifiedGLB} from './verified-glb.js';
import {LOCAL} from './resource-manifest.js';

// 只统计首帧需要的文件。菜单背景和脚本先于此模块加载，宿舍精模另行后台读取。
const campus='./模型/campus.glb', nav='./模型/campus.json';
const land=name=>'./app/landscape/'+name;
const files=[
  [nav,'路网'],[campus,'校园模型'],[land('district.glb'),'周边地形'],
  [land('land-4k.jpg'),'地表贴图'],[land('dem.bin'),'高程'],
  [land('granite.jpg'),'石材贴图'],[land('mineral.jpg'),'地面贴图'],
  [land('cover.bin'),'檐口高度'],[land('beds.json'),'花坛']
];
async function loadFile(source,onProgress){
  if(source.endsWith('.glb'))return loadVerifiedGLB(new GLTFLoader(),source,onProgress);
  return transfer(resolveAsset(source),async bytes=>{
    if(source.endsWith('.json'))return JSON.parse(new TextDecoder().decode(bytes));
    if(source.endsWith('.jpg')){
      // 保留 Three 原来的 JPEG 纹理解码与色彩空间设置，网络读取走共用队列。
      const url=URL.createObjectURL(new Blob([bytes],{type:'image/jpeg'}));
      try{return await new TextureLoader().loadAsync(url)}
      finally{URL.revokeObjectURL(url)}
    }
    return bytes.buffer;
  },{onProgress});
}

export async function loadStartup(avatar,observe,render,retryButton){
  const slots=new Map(),failures=new Map(),rate=rateMeter();
  let highWater=0,lastDraw=-Infinity;
  const outfit=avatar.initialOutfit;
  for(const [source,name] of [...files,[outfit.url,'当前角色']]){
    const {path,total}=resolveAsset(source);
    slots.set(path,{name,path,total,loaded:0,cached:0,received:0,verified:0,peak:0,phase:'排队中'});
  }
  const total=[...slots.values()].reduce((sum,s)=>sum+s.total,0);
  function draw(force=false){
    const now=performance.now();
    if(!force&&now-lastDraw<150)return;
    lastDraw=now;
    let loaded=0,cached=0,peak=0,verified=0;
    const waiting=[];
    for(const s of slots.values()){
      loaded+=s.loaded;
      cached+=s.cached;
      peak+=s.peak;
      verified+=s.verified;
      if(s.phase!=='已就绪')waiting.push(s);
    }
    highWater=Math.max(highWater,peak);
    const retry=waiting.find(s=>s.retrying);
    const active=retry||waiting.find(s=>s.phase==='正在下载'||s.phase==='正在读取')||
      waiting.find(s=>s.phase!=='排队中')||waiting[0];
    const left=total-loaded-cached;
    const speed=left>0?rate():0;
    const eta=speed&&left>0&&!retry&&!failures.size?Math.ceil(left/speed):null;
    let phase=active?active.name+' · '+active.phase:'初始化场景';
    if(failures.size)phase=failures.values().next().value.reason;
    const percent=Math.min(99,Math.floor(highWater*100/total));
    render(percent,phase,formatTransfer({loaded,cached,total,speed,eta,local:LOCAL}),
      !!failures.size,verified);
  }
  observe.progress=e=>{
    const s=slots.get(e.path);
    if(!s)return;
    const changed=s.phase!==e.phase;
    rate(Math.max(0,e.received-s.received));
    Object.assign(s,e);
    draw(changed);
  };
  // 手动重试只唤醒失败文件。已成功的解析结果留在原 Promise 内，不重建渲染器。
  retryButton.onclick=()=>{
    const paused=[...failures.values()];
    failures.clear();
    retryButton.hidden=true;
    for(const f of paused)f.resume();
  };
  async function required(source,load){
    const {path}=resolveAsset(source);
    const s=slots.get(path);
    for(;;){
      try{return await load()}
      catch(err){
        const detail=err instanceof Error?err.message:'文件读取失败';
        await new Promise(resume=>{
          failures.set(path,{resume,reason:s.name+'失败 · '+detail.slice(0,60)});
          retryButton.hidden=false;
          draw(true);
        });
        s.phase='重新载入';
        s.retrying=true;
        draw(true);
      }
    }
  }
  draw(true);
  const timer=setInterval(()=>draw(),500);
  try{
    let first=true;
    const initial=required(outfit.url,()=>{
      if(first){first=false;return avatar.initialReady}
      return avatar.initialReady=avatar.setOutfit(outfit.id,{onProgress:observe.progress});
    });
    const results=await Promise.all([...files.map(([source])=>
      required(source,()=>loadFile(source,observe.progress))),initial]);
    draw(true);
    const [navigation,gltf,file,landTexture,dem,stone,grain,cover,beds]=results;
    return {nav:navigation,gltf,landscape:[file,landTexture,dem,stone,grain],cover,beds};
  }finally{
    clearInterval(timer);
    retryButton.onclick=null;
    retryButton.hidden=true;
    observe.progress=null;
  }
}
