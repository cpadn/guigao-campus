import {GLTFLoader} from '../vendor/loaders/GLTFLoader.js';
import {LOCAL} from './resource-manifest.js';
import {resolveAsset,transfer} from './asset-transfer.js';

export function formatTransfer({loaded,total,cached,speed,eta,local=LOCAL}){
  const mb=n=>(n/1e6).toFixed(2);
  const rate=speed>0&&speed<5000?'<0.01':mb(speed);
  const time=eta>0?(eta<60?eta+' 秒':Math.floor(eta/60)+' 分 '+eta%60+' 秒'):'—';
  return (local?'已读取 ':'已下载 ')+mb(loaded)+' MB / 总计 '+mb(total)+' MB · 缓存 '+mb(cached)+' MB\n'+
    (local?'当前读取速度 ':'当前下载速度 ')+rate+' MB/s · 预计剩余时间 '+time;
}

export function loadVerifiedGLB(loader,source,onProgress,options={}){
  const asset=resolveAsset(source);
  return transfer(asset,bytes=>{
    const view=new DataView(bytes.buffer,bytes.byteOffset,bytes.length);
    if(bytes.length<12||view.getUint32(0,true)!==0x46546c67||
       view.getUint32(4,true)!==2||view.getUint32(8,true)!==bytes.length)throw Error('GLB 文件头或长度不符');
    return loader.parseAsync(bytes.buffer,new URL('.',asset.url).href);
  },{...options,onProgress});
}

// 下载、解析各一次。每个玩家和展示台独立订阅，最后一个订阅离开才取消底层请求。
// 已解析源只读，最多为清单内的八套本体和两份精细预览。实例负责释放自己的副本。
const sources=new Map();
export function loadOutfitAsset(source,{priority=0,signal,onProgress}={}){
  const asset=resolveAsset(source);
  const {path,entry,total}=asset;
  if(!path.startsWith('/app/characters/'))return Promise.reject(Error('无效造型资源'));
  if(signal?.aborted)return Promise.reject(signal.reason);
  const key=path+'#'+entry.sha;
  let task=sources.get(key);
  if(task?.value){
    onProgress?.({path,label:'角色',loaded:0,total,cached:total,speed:0,eta:null,local:LOCAL,
      peak:total,verified:total,received:0,percent:100,phase:'已就绪'});
    return Promise.resolve(task.value);
  }
  if(!task){
    task={controller:new AbortController(),listeners:new Set(),latest:null};
    sources.set(key,task);
    const rank=()=>Math.min(2,...Array.from(task.listeners,l=>l.priority));
    const progress=state=>{
      task.latest=state;
      for(const sub of task.listeners)sub.onProgress?.(state);
    };
    task.promise=Promise.resolve().then(()=>loadVerifiedGLB(new GLTFLoader(),source,progress,
      {signal:task.controller.signal,priority:rank})).then(value=>{
        task.value=value;
        return value;
      }).catch(error=>{
        if(sources.get(key)===task)sources.delete(key);
        throw error;
      });
  }
  return new Promise((resolve,reject)=>{
    const sub={priority,onProgress};
    function detach(){
      task.listeners.delete(sub);
      signal?.removeEventListener('abort',abort);
    }
    function abort(){
      detach();
      reject(signal.reason);
      if(!task.listeners.size&&!task.value&&sources.get(key)===task){
        sources.delete(key);
        task.controller.abort();
      }
    }
    task.listeners.add(sub);
    signal?.addEventListener('abort',abort,{once:true});
    task.promise.then(value=>{detach();resolve(value)},err=>{detach();reject(err)});
    if(task.latest)onProgress?.(task.latest);
  });
}
