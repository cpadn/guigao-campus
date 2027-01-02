import * as T from 'three';
import {createPost} from './post.js';
import {loadStartup} from './startup.js';
import {Ground,Walker} from './ground.js';
import {assemble,combine} from './campus.js';
import {lighting,evalTimeOfDay,formatClock} from './light.js';
import {createFireworks,FIREWORKS} from './fireworks.js';
import {createSnow,SNOWMAN_OPTIONS} from './snow.js';
import {createBasketball} from './basketball.js';
import {createFPView} from './fpview.js';
import {createDormSystem,prepareDormNavigation} from './dorm.js';
import {surroundings} from './district.js';
import {lotusBeds} from './lotus.js';
import {siteDetails,rainfall} from './weather.js';
import {garden} from './garden.js';
import {horizon,lakeSurface,cloudsTexture,skyEnvironment} from './sky.js';
import {visitor,OUTFITS,createOutfitPreview,disposeOutfitPreview} from './visitor.js';
import {loadOutfitAsset as fetchWardrobeAsset,formatTransfer as describeWardrobeTransfer} from './verified-glb.js';
import {icon} from './icons.js';
import {directory} from './map.js';
import {createPhotoSystem} from './photo.js';
import {createMultiplayer} from './multiplayer.js';

const $=s=>document.querySelector(s);
const canvas=$('#scene'),hud=$('#hud'),atlas=$('#atlas'),help=$('#instructions'),wheelEl=$('#wheel'),titleScreen=$('#titleScreen'),wardrobeScreen=$('#wardrobeScreen');
const {clamp,damp}=T.MathUtils;
const keys=new Set(),dir=new T.Vector3(),anchor=new T.Vector3();
const motion=matchMedia('(prefers-reduced-motion: reduce)').matches;
const yawTo=(x,z)=>Math.atan2(x,-z);
const yawOf=p=>yawTo(p.target[0]-p.position[0],p.target[2]-p.position[2]);
const dtKey=(pos,neg)=>Number(keys.has(pos))-Number(keys.has(neg));
const hasModal=()=>!!document.querySelector('dialog[open]');
const notify=(message,ms=2200)=>{
  clearTimeout(notify.timer);$('#tip').textContent=message;
  notify.timer=setTimeout(()=>$('#tip').textContent='',ms);
};
const menuNotify=(message,ms=2600)=>{
  const el=$('#menuToast');if(!el)return;
  clearTimeout(menuNotify.timer);el.textContent=message;el.classList.add('show');
  menuNotify.timer=setTimeout(()=>el.classList.remove('show'),ms);
};
const progress=(pct,text,detail,failed=false,verified)=>{
  const bar=$('#readyBar'),label=$('#readyText'),pill=$('#readyPill'),stats=$('#readyTransfer');
  if(pct!==null)bar.style.width=pct+'%';
  if(verified!==undefined)$('#readyVerified').textContent='已校验 '+(verified/1e6).toFixed(2)+' MB';
  if(detail!==undefined)stats.textContent=detail;
  label.textContent=text+(pct===null?'':' '+pct+'%');
  if(pct===100) {
    stats.textContent='';
    $('#readyVerified').textContent='';
  }
  pill.classList.toggle('ready',pct===100);
  pill.classList.toggle('loading',!failed&&pct!==100);
  pill.classList.toggle('error',failed);
  if(failed)titleScreen.hidden=false;
};
const fade=()=>$('#hints').classList.add('vanish');

// 1 第一人称 / 2 第二人称（正面观景） / 3 第三人称（经典追尾）
const CAM_MODES=[
  {key:1,label:'第一人称',mode:'first',first:true,dist:0},
  {key:2,label:'第二人称',mode:'front',first:false,dist:3.45},
  {key:3,label:'第三人称',mode:'third',first:false,dist:4.45}
];

const autoStart=new URLSearchParams(location.search).has('autostart');
export const tour={
  ready:false,inMenu:!autoStart,pendingEnter:false,wardrobeOpen:false,
  first:false,flying:false,freeLookUntil:0,yaw:0,pitch:.065,distance:4.45,camMode:2,
  hour:10.5,rate:60,frames:0,arm:4.45,heading:0,flyPos:new T.Vector3(),
  weatherMode:0,rain:0,
  radarExpanded:false,wheelOpen:false,wheelHold:false,wheelIndex:-1,wheelCursor:{x:0,y:0},
  fov:50,zoomFov:0,photo:null
};

// ---------------- 3D 角色换装展示台（我的角色 / 游戏内按 U 随时换装） ----------------
const wardrobe={
  inited:false,fromMenu:true,selectedId:null,pendingId:null,controller:null,
  renderer:null,scene:null,camera:null,stageGroup:null,
  previewId:null,detailed:false,currentObj:null,frogMixer:null,lastFrame:0,
  rotY:0.24,targetRotY:0.24,camClose:false,
  dragging:false,lastX:0,raf:0,loadSeq:0
};

function initWardrobeStage() {
  if(wardrobe.inited) return;
  wardrobe.inited=true;
  const c=$('#wardrobeCanvas');
  const r=new T.WebGLRenderer({canvas:c,antialias:true,alpha:true,powerPreference:'high-performance'});
  r.outputColorSpace=T.SRGBColorSpace;
  r.toneMapping=T.ACESFilmicToneMapping;
  r.toneMappingExposure=1.02;
  r.shadowMap.enabled=true;
  r.shadowMap.type=T.PCFShadowMap;
  wardrobe.renderer=r;

  const sc=new T.Scene();
  wardrobe.scene=sc;
  // 只在换装台创建一次离线影棚环境，左右柔光箱与高位顶光。
  const studio=new T.Scene();
  studio.background=new T.Color(.24,.26,.31);
  const panel=new T.PlaneGeometry(1,1);
  for(const [x,y,z,w,h,power] of [[-3,1,2,3,4,4],[3,2,1,2,4,2],[0,4,-1,4,3,3]]){
    const card=new T.Mesh(panel,new T.MeshBasicMaterial({color:new T.Color(power,power*.97,power*.93)}));
    card.position.set(x,y,z);card.scale.set(w,h,1);card.lookAt(0,0,0);
    studio.add(card);
  }
  const pmrem=new T.PMREMGenerator(r);
  sc.environment=pmrem.fromScene(studio,.12,.1,12,{size:128}).texture;
  sc.environmentIntensity=.36;
  pmrem.dispose();
  panel.dispose();
  for(const card of studio.children)card.material.dispose();


  const cam=new T.PerspectiveCamera(34,1,.1,30);
  cam.position.set(0,1.05,3.25);
  cam.lookAt(0,0.92,0);
  wardrobe.camera=cam;

  // 棚拍三点布光：暖主光 + 柔和天空补光 + 轮廓逆光
  sc.add(new T.HemisphereLight(0xdce8f8,0x333c48,1.05));
  const key=new T.DirectionalLight(0xfff5e4,2.15);
  key.position.set(2.4,3.8,3.2);
  key.castShadow=true;
  key.shadow.mapSize.set(1024,1024);
  key.shadow.bias=-.00025;
  key.shadow.normalBias=.002;
  key.shadow.radius=2;
  key.target.position.y=.88;
  sc.add(key.target);
  Object.assign(key.shadow.camera,{left:-1.16,right:1.16,top:1.16,bottom:-1.16,near:.5,far:10});
  key.shadow.camera.updateProjectionMatrix();
  sc.add(key);
  const rim=new T.DirectionalLight(0x9bc4f2,1.15);
  rim.position.set(-2.6,2.6,-2.8);
  sc.add(rim);

  // 角色展示圆形微光展台
  const pedGeo=new T.CylinderGeometry(.72,.78,.045,48);
  const pedMat=new T.MeshStandardMaterial({color:0x1b2633,roughness:.55,metalness:.25});
  const ped=new T.Mesh(pedGeo,pedMat);
  ped.position.y=-.0225;
  ped.receiveShadow=true;
  sc.add(ped);
  const ringGeo=new T.RingGeometry(.725,.755,64);
  ringGeo.rotateX(-Math.PI/2);
  const ringMat=new T.MeshBasicMaterial({color:0xe1f3a8,transparent:true,opacity:.68,side:T.DoubleSide});
  const ring=new T.Mesh(ringGeo,ringMat);
  ring.position.y=.003;
  sc.add(ring);

  wardrobe.stageGroup=new T.Group();
  sc.add(wardrobe.stageGroup);

  const resizeWardrobe=()=>{
    if(!wardrobe.renderer||wardrobeScreen.hidden) return;
    const rect=c.getBoundingClientRect();
    if(rect.width<2||rect.height<2) return;
    wardrobe.camera.aspect=rect.width/rect.height;
    wardrobe.camera.updateProjectionMatrix();
    wardrobe.renderer.setPixelRatio(Math.min(devicePixelRatio,1.75));
    wardrobe.renderer.setSize(rect.width,rect.height,false);
  };
  wardrobe.resize=resizeWardrobe;
  addEventListener('resize',resizeWardrobe);

  c.addEventListener('pointerdown',e=>{
    wardrobe.dragging=true;wardrobe.lastX=e.clientX;
    c.setPointerCapture(e.pointerId);
  });
  c.addEventListener('pointermove',e=>{
    if(!wardrobe.dragging) return;
    const dx=e.clientX-wardrobe.lastX;
    wardrobe.lastX=e.clientX;
    wardrobe.targetRotY+=dx*.012;
  });
  const endDrag=()=>{wardrobe.dragging=false;};
  c.addEventListener('pointerup',endDrag);
  c.addEventListener('pointercancel',endDrag);

  $('#wardrobeCamFull')?.addEventListener('click',()=>{
    wardrobe.camClose=false;
    $('#wardrobeCamFull').classList.add('active');
    $('#wardrobeCamClose').classList.remove('active');
  });
  $('#wardrobeCamClose')?.addEventListener('click',()=>{
    wardrobe.camClose=true;
    $('#wardrobeCamClose').classList.add('active');
    $('#wardrobeCamFull').classList.remove('active');
  });
  $('#wardrobeCamReset')?.addEventListener('click',()=>{wardrobe.targetRotY=0.22;});

  const cardsEl=$('#wardrobeCards');
  cardsEl.innerHTML='';
  for(const item of OUTFITS) {
    const btn=document.createElement('button');
    btn.type='button';
    btn.className='outfitCard';
    btn.dataset.outfit=item.id;
    btn.innerHTML=`
      <div class="outfitTop">
        <span class="outfitNameWrap"><i class="outfitSwatch" style="background:${item.accent}"></i><span class="outfitName">${item.name}</span></span>
        <span class="outfitBadge">${item.tag}</span>
      </div>
      <div class="outfitDesc">${item.desc}</div>`;
    btn.addEventListener('click',()=>selectWardrobeOutfit(item.id));
    cardsEl.appendChild(btn);
  }

  $('#wardrobeRetry').addEventListener('click',()=>selectWardrobeOutfit(wardrobe.selectedId));
  $('#wardrobeBack')?.addEventListener('click',()=>closeWardrobe(false));
  $('#wardrobeClose')?.addEventListener('click',()=>closeWardrobe(false));
  $('#wardrobeApply')?.addEventListener('click',()=>{
    const enterNow=wardrobe.fromMenu;
    closeWardrobe(false);
    if(enterNow) enterSolo();
  });
}

// 衣橱只拥有自己的订阅和展示台实例。已穿上的造型以 visitor 提交值为准。
function syncWardrobeCards() {
  const committed=tour.avatar?.currentOutfit;
  const canConfirm=!!committed && committed===wardrobe.selectedId && !wardrobe.pendingId;
  $('#wardrobeApply').disabled=!canConfirm;
  $('#wardrobeClose').disabled=!canConfirm;
  for(const el of document.querySelectorAll('#wardrobeCards .outfitCard')) {
    const id=el.dataset.outfit, active=id===committed, pending=id===wardrobe.pendingId;
    el.disabled=!committed;
    el.classList.toggle('selected',active);
    el.setAttribute('role','radio');
    el.setAttribute('aria-checked',String(active));
    el.setAttribute('aria-busy',String(pending));
    el.querySelector('.outfitBadge').textContent=active?'已选中':pending?'切换中':
      id===wardrobe.selectedId?'待重试':OUTFITS.find(item=>item.id===id).tag;
  }
}

function wardrobeStatus(message,progress=null,retry=false) {
  const box=$('#wardrobeLoading');
  box.hidden=!message;
  box.classList.toggle('withPreview',!!wardrobe.currentObj);
  box.classList.toggle('failed',retry);
  $('#wardrobeStatus').textContent=message;
  $('#wardrobeTransfer').textContent=progress?describeWardrobeTransfer(progress):'';
  $('#wardrobeRetry').hidden=!retry;
}

function cancelWardrobeRequest() {
  wardrobe.loadSeq++;
  wardrobe.controller?.abort();
  wardrobe.controller=null;
  wardrobe.pendingId=null;
}

function releaseWardrobePreview(obj,mixer) {
  if(!obj) return;
  mixer?.stopAllAction();
  mixer?.uncacheRoot(obj);
  obj.removeFromParent();
  disposeOutfitPreview(obj);
}

function installWardrobePreview(obj,mixer,id,detailed=false) {
  wardrobe.stageGroup.add(obj);
  releaseWardrobePreview(wardrobe.currentObj,wardrobe.frogMixer);
  wardrobe.currentObj=obj;
  wardrobe.frogMixer=mixer;
  wardrobe.previewId=id;
  wardrobe.detailed=detailed;
}

async function prepareWardrobe() {
  const avatar=tour.avatar;
  if(!avatar?.currentOutfit) {
    // 等待启动流程的首次提交，关闭衣橱只移除这里的进度订阅。
    cancelWardrobeRequest();
    const seq=wardrobe.loadSeq;
    const controller=wardrobe.controller=new AbortController();
    wardrobe.selectedId=wardrobe.pendingId=avatar?.initialOutfit?.id??null;
    syncWardrobeCards();
    wardrobeStatus('正在准备当前造型…');
    try {
      const ready=tour.initialWardrobeReady??avatar?.initialReady;
      if(!ready) throw Error('尚未开始载入角色');
      const watch=avatar.pendingOutfit===avatar.initialOutfit.id
        ?fetchWardrobeAsset(avatar.initialOutfit.url,{priority:0,signal:controller.signal,onProgress:p=>{
          if(seq===wardrobe.loadSeq) wardrobeStatus('当前造型 · '+p.phase,p);
        }}):null;
      await Promise.all([ready,watch]);
      if(seq!==wardrobe.loadSeq || tour.avatar!==avatar) return;
      if(!avatar.currentOutfit) throw Error('角色尚未就绪');
      cancelWardrobeRequest();
    } catch {
      if(seq!==wardrobe.loadSeq) return;
      cancelWardrobeRequest();
      wardrobe.selectedId=null;
      syncWardrobeCards();
      wardrobeStatus('当前造型未能载入，请返回主菜单重试。');
      $('#wardrobeLoading').classList.add('failed');
      return;
    }
  }
  return selectWardrobeOutfit(avatar.currentOutfit);
}

async function selectWardrobeOutfit(id) {
  const avatar=tour.avatar, spec=OUTFITS.find(o=>o.id===id);
  if(!tour.wardrobeOpen || !avatar?.currentOutfit || !spec) return;
  if(wardrobe.controller && wardrobe.selectedId===id) return;
  cancelWardrobeRequest();
  const seq=wardrobe.loadSeq;
  const controller=wardrobe.controller=new AbortController();
  const current=()=>seq===wardrobe.loadSeq && tour.wardrobeOpen && tour.avatar===avatar;
  wardrobe.selectedId=id;
  wardrobe.pendingId=avatar.currentOutfit===id?null:id;
  syncWardrobeCards();
  let obj=null, mixer=null, last=null, upgrading=false;
  const options={priority:0,signal:controller.signal,onProgress:p=>{
    if(!current()) return;
    last=p;
    const title=upgrading?'精细预览':spec.short;
    wardrobeStatus(title+' · '+p.phase,p);
  }};
  try {
    if(wardrobe.pendingId || wardrobe.previewId!==id) {
      wardrobeStatus('准备造型 · '+spec.short);
      // 连续点选只为最终停留的卡片发起请求。
      if(wardrobe.pendingId) await new Promise(resolve=>setTimeout(resolve,180));
      if(!current()) return;
      const gltf=await fetchWardrobeAsset(spec.url,options);
      if(!current()) return;
      obj=createOutfitPreview(gltf);
      if(id==='xiaonaiwa') {
        mixer=new T.AnimationMixer(obj);
        mixer.clipAction(T.AnimationClip.findByName(gltf.animations,'idle')).play();
      }
      if(avatar.currentOutfit!==id) {
        wardrobeStatus('正在应用造型 · '+spec.short);
        // 与展示台复用同一份已解析源，角色和预览各自持有材质与骨骼。
        await avatar.setOutfit(id,options);
        if(!current()) return;
        if(avatar.currentOutfit!==id) throw Error('造型未提交');
        tour.multiplayer?.publishOutfit();
      }
      installWardrobePreview(obj,mixer,id);
      obj=mixer=null;
      wardrobe.pendingId=null;
      syncWardrobeCards();
    }
    wardrobeStatus('');
    // 第七、八套另有更精细的展示模型。换装已成功，可立即确认或关闭。
    if(spec.previewUrl && !wardrobe.detailed) {
      upgrading=true;
      last=null;
      await new Promise(resolve=>setTimeout(resolve,300));
      if(!current()) return;
      wardrobeStatus('准备精细预览…');
      const detail=await fetchWardrobeAsset(spec.previewUrl,options);
      if(!current() || avatar.currentOutfit!==id) return;
      obj=createOutfitPreview(detail);
      installWardrobePreview(obj,null,id,true);
      obj=null;
      wardrobeStatus('');
    }
    return spec;
  } catch(err) {
    if(!current()) return;
    const reason=err?.name==='AbortError'?'操作中断':String(err?.message||'请检查资源后重试').slice(0,100);
    const what=upgrading?'精细预览失败，当前造型可用':avatar.currentOutfit===id?'预览失败':'换装失败，已保留原造型';
    wardrobeStatus(what+' · '+reason,last && {...last,speed:0,eta:null},true);
  } finally {
    releaseWardrobePreview(obj,mixer);
    if(current()) {
      wardrobe.pendingId=null;
      wardrobe.controller=null;
      syncWardrobeCards();
    }
  }
}

function tickWardrobe(ts) {
  if(!tour.wardrobeOpen) return;
  wardrobe.raf=requestAnimationFrame(tickWardrobe);
  if(!wardrobe.dragging) wardrobe.targetRotY+=0.0028;
  wardrobe.rotY+=(wardrobe.targetRotY-wardrobe.rotY)*.12;
  if(wardrobe.stageGroup) {
    wardrobe.stageGroup.rotation.y=wardrobe.rotY;
    wardrobe.stageGroup.position.y=0;
  }
  const cam=wardrobe.camera;
  const frog=wardrobe.frogMixer?.getRoot()===wardrobe.currentObj;
  if(frog) wardrobe.frogMixer.update(Math.min(.085,(ts-wardrobe.lastFrame)*.001));
  wardrobe.lastFrame=ts;
  const ty=wardrobe.camClose?(frog?1.51:1.42):1.02;
  const tz=frog?Math.max(wardrobe.camClose?2.32:3.95,2.72/cam.aspect):(wardrobe.camClose?1.32:3.25);
  const ly=wardrobe.camClose?(frog?1.31:1.40):0.90;
  cam.position.y+=(ty-cam.position.y)*.12;
  cam.position.z+=(tz-cam.position.z)*.12;
  cam.lookAt(0,ly,0);
  wardrobe.renderer.render(wardrobe.scene,cam);
}

function openWardrobe(fromMenu=false) {
  if(tour.wheelOpen) closeWheel(false);
  if(hasModal()) document.querySelector('dialog[open]').close();
  unlock();
  initWardrobeStage();
  if(fromMenu) tour.pendingEnter=false;
  wardrobe.fromMenu=fromMenu;
  tour.wardrobeOpen=true;
  wardrobeScreen.hidden=false;
  $('#wardrobeBackText').textContent=fromMenu?'返回主菜单':'返回校园';
  $('#wardrobeApply').textContent=fromMenu?'确认并进入单人漫游':'确认并返回校园';
  $('#wardrobeClose').hidden=!fromMenu;
  wardrobe.resize?.();
  frogBar.hidden=true;
  prepareWardrobe();
  cancelAnimationFrame(wardrobe.raf);
  wardrobe.raf=requestAnimationFrame(tickWardrobe);
}

function closeWardrobe(silent=false) {
  if(!tour.wardrobeOpen) return;
  tour.wardrobeOpen=false;
  cancelWardrobeRequest();
  releaseWardrobePreview(wardrobe.currentObj,wardrobe.frogMixer);
  wardrobe.currentObj=wardrobe.frogMixer=wardrobe.previewId=null;
  wardrobe.selectedId=tour.avatar?.currentOutfit??null;
  wardrobe.dragging=false;
  wardrobeStatus('');
  cancelAnimationFrame(wardrobe.raf);
  wardrobeScreen.hidden=true;
  if(!tour.inMenu && !silent) {
    const spec=OUTFITS.find(o=>o.id===wardrobe.selectedId);
    if(spec) notify('当前造型：'+spec.name,1800);
    canvas.focus({preventScroll:true});
  }
}
tour.openWardrobe=openWardrobe;
tour.closeWardrobe=closeWardrobe;
tour.selectOutfit=id=>tour.wardrobeOpen?selectWardrobeOutfit(id):tour.avatar?.setOutfit(id);

function enterSolo() {
  if(!tour.inMenu) return;
  if(!tour.ready) {
    tour.pendingEnter=true;
    menuNotify('校园地图正在最后载入，就绪后自动进入单人漫游…',3000);
    return;
  }
  tour.inMenu=false;
  tour.pendingEnter=false;
  keys.clear();
  hud.hidden=false;
  if(titleScreen) {
    titleScreen.classList.add('leaving');
    setTimeout(()=>{if(!tour.inMenu)titleScreen.hidden=true;},motion?0:460);
  }
  canvas.focus({preventScroll:true});
  notify('欢迎来到贵港市高级中学 · 点击画面环视，WASD 漫游',3200);
}
tour.enterSolo=enterSolo;
function returnHome(){
  unlock();tour.pendingEnter=false;tour.inMenu=true;hud.hidden=true;
  if(titleScreen){titleScreen.classList.remove('leaving');titleScreen.hidden=false;}
  const hint=$('#menuEnterHint');if(hint)hint.hidden=false;
  $('#startSolo')?.focus({preventScroll:true});
}

function initTitleMenu() {
  const wTag=document.querySelector('#openWardrobe .wardrobeTag');
  if(wTag) wTag.textContent=`已开通 · ${OUTFITS.length}套造型换装`;
  const wBtn=$('#wardrobeBtn');
  if(wBtn) wBtn.title=`角色换装：切换 ${OUTFITS.length} 套造型 (U)`;
  if(!titleScreen) return;
  if(autoStart) {titleScreen.hidden=true;return;}
  $('#startSolo')?.addEventListener('click',()=>enterSolo());
  $('#openWardrobe')?.addEventListener('click',()=>openWardrobe(true));
  $('#openAlbumMenu')?.addEventListener('click',()=>tour.photo?.openAlbum({fromMenu:true}));
  for(const btn of titleScreen.querySelectorAll('[data-locked]')) {
    btn.addEventListener('click',()=>menuNotify(btn.dataset.locked||'当前版本仅开通「单人漫游」功能'));
  }
  addEventListener('keydown',e=>{
    if(tour.photo?.albumOpen || hasModal() || e.target?.hasAttribute?.('data-exit')) return;
    if(e.target?.id==='readyRetry')return;
    if(tour.wardrobeOpen && e.code==='Escape') {e.preventDefault();closeWardrobe(false);return;}
    if(!tour.inMenu||tour.wardrobeOpen||e.repeat||e.metaKey||e.ctrlKey||e.altKey) return;
    if(e.code==='Enter'||e.code==='Space') {
      e.preventDefault();
      enterSolo();
    }
  });
}

function unlock() {
  cancelInput();
  if(document.pointerLockElement) document.exitPointerLock();
}
function openPanel(dialog) {
  if(tour.wheelOpen) closeWheel(false);
  if(dialog.open){dialog.close();return;}
  unlock();fade();
  if(hasModal())document.querySelector('dialog[open]').close();
  dialog.showModal();
  if(dialog===atlas) tour.guide.show();
}
const flightText=$('#flightText'), collisionSwitch=$('#flightCollision');
const soloFlight=()=>tour.player?.flying && !tour.flying && !tour.player.skating && !tour.multiplayer?.inRoom;
function syncFlightBar() {
  const solo=soloFlight();
  $('#flight').hidden=!tour.flying && !solo;
  collisionSwitch.hidden=!solo;
  $('#fly').title=tour.flying?'返回角色 (F)':solo?'安全落地 (F) · 切换碰撞 (L)':'单人飞行 (F) · 起飞默认开启碰撞';
  if(!solo) return;
  const on=tour.player.flightCollision;
  collisionSwitch.setAttribute('aria-checked',String(on));
  $('#flightCollisionState').textContent=on?'碰撞 开':'碰撞 关';
  collisionSwitch.title=on?'关闭碰撞，可穿过实体 (L)':'开启碰撞，必要时上移至安全位置 (L)';
}
function toggleFlightCollision() {
  if(!soloFlight() || !playing()) return;
  const lifted=tour.player.toggleFlightCollision();
  if(lifted) tour.reset=true;
  syncFlightBar();
  notify(!tour.player.flightCollision?'碰撞已关闭 · 可穿过实体':
    lifted?'碰撞已开启 · 已上移至安全位置':'碰撞已开启',1800);
}
function mode() {
  const a=tour, pFly=!!a.player?.flying, pSkate=!!a.player?.skating;
  const cm=CAM_MODES[a.camMode]||CAM_MODES[2];
  $('#personText').textContent=cm.label;
  $('#person span').innerHTML=icon(cm.first?'eye':'person');
  $('#flyText').textContent=a.flying?'返回角色':(pFly?'落地':'飞行');
  $('#fly span').innerHTML=icon((a.flying||pFly)?'back':'fly');
  $('#fly').classList.toggle('selected',a.flying||pFly);
  $('#person').classList.toggle('selected',!a.flying&&!pFly&&!pSkate);
  const sb=$('#skateBtn');
  if(sb) {
    sb.classList.toggle('selected',pSkate);
    $('#skateText').textContent=pSkate?'下板':'滑板';
  }
  syncFlightBar();
  hud.classList.toggle('first',a.first&&!a.flying);
  $('#packBtn').disabled=!canEquip();
  if(!canEquip()) $('#diy').hidden=true;
  const sh=$('#skateHud');
  if(sh) sh.hidden=!pSkate || a.flying;
  if(pSkate) fade();
}
function toggleSkate() {
  const a=tour, p=a.player;
  if(!p) return;
  if(a.flying) fly();
  cancelInput();
  if(p.skating) {
    p.stopSkate();
    notify('已收起滑板 · 切换步行模式',1800);
  } else {
    if(!p.startSkate(a.yaw)) {notify('头顶空间不足，无法踏上滑板',1600);return;}
    a.heading=a.yaw;
    notify('街头滑板已就绪 · W 加速 · Shift 极速 · C 漂移 · E 抬头 · 空格 豚跳',3400);
  }
  mode();fade();
}
function setCamMode(idx, silent=false) {
  const a=tour;
  if(a.flying) fly();
  const next=clamp(idx,0,CAM_MODES.length-1);
  a.camMode=next;
  const cm=CAM_MODES[next];
  a.first=cm.first;
  if(!cm.first) {
    a.distance=cm.dist;
    a.arm=Math.min(a.arm,cm.dist);
  } else {
    a.arm=0;
  }
  a.reset=true;
  mode();fade();
  if(!silent) notify(`视角已切换：${cm.key} · ${cm.label}`,1300);
}
tour.setCamMode=setCamMode;
function person() {
  const a=tour;
  if(a.flying) {
    fly();
    return;
  }
  setCamMode((a.camMode+1)%CAM_MODES.length);
}
function baseFov() {
  return innerWidth/innerHeight<1.26?58:50;
}
function lens(degrees) {
  tour.zoomFov=degrees;
  tour.fov=degrees || baseFov();
  tour.camera.fov=tour.fov;
  tour.camera.updateProjectionMatrix();
}
function toggleRadar() {
  tour.radarExpanded=!tour.radarExpanded;
  $('#radarWrap').classList.toggle('expanded',tour.radarExpanded);
  tour.guide?.setExpanded(tour.radarExpanded);
  notify(tour.radarExpanded?'战术雷达：已放大 (Z 缩回)':'战术雷达：标准尺寸',1200);
}
function toggleCrouch() {
  if(tour.flying||!tour.player||tour.player.flying) return;
  const ok=tour.player.toggleCrouch();
  if(!ok) notify('头顶净空不足，无法起立',1400);
  else fade();
}
function toggleWalk() {
  if(tour.flying||!tour.player||tour.player.flying) return;
  tour.player.walking=!tour.player.walking;
  notify(tour.player.walking?'步伐：沉稳漫步':'步伐：常态慢跑',1200);
}
function panorama(id) {
  if(tour.multiplayer?.inRoom)return notify('联机模式禁止飞行与鸟瞰');
  // U07 沿用建模端 compositions.py 第 46 镜，从启德楼高窗向南门四塔东望。
  const a=tour;
  atlas.close();
  cancelInput();
  if(a.player?.flying) a.player.stopFlight();
  if(!a.flying) a.saved=[a.yaw,a.pitch];
  a.flying=true;
  a.shot=id;
  if(id) {
    const view=a.nav.views[id];
    a.flyPos.fromArray(view.eye);
    const [x,y,z]=view.target.map((v,i)=>v-view.eye[i]);
    a.yaw=yawTo(x,z);a.pitch=Math.atan2(y,Math.hypot(x,z));
    lens(T.MathUtils.radToDeg(2*Math.atan(view.sensorWidth/(2*view.aspect*view.focalMM))));
  } else {
    a.flyPos.set(162,395,223);
    a.yaw=-.39;a.pitch=-.759;lens(54);
  }
  mode();fade();$('#tip').textContent='';
}
function nextView(step) {
  if(tour.multiplayer?.inRoom)return notify('联机模式禁止飞行与鸟瞰');
  const shots=tour.nav.checkpoint;
  const i=tour.shot?shots.indexOf(tour.shot):step>0?-1:0;
  panorama(shots[(i+step+shots.length)%shots.length]);
  notify(tour.shot.replaceAll('_',' ')+'　·　F 返回角色');
}
function fly() {
  if(tour.multiplayer?.inRoom)return notify('联机模式禁止飞行');
  const a=tour,p=a.player;
  cancelInput();
  // 若当前处于全校鸟瞰/机位校样，按 F 退回角色视角
  if(a.flying) {
    if(a.saved) [a.yaw,a.pitch]=a.saved;
    a.shot=null;a.flying=false;lens(0);
    $('#tip').textContent='';
    mode();fade();
    return;
  }
  // 每次起飞启用碰撞，飞行中由 L 或底栏开关切换。
  if(!p.flying) {
    p.startFlight();
    a.heading=a.yaw;
    notify('单人飞行 · 碰撞已开启 · L 切换碰撞 · F 落地',2800);
  } else {
    const spot=p.stopFlight();
    a.reset=true;
    notify(spot?.adjusted
      ? `已就近安全降落至地面（${spot.y.toFixed(1)} m）`
      : `已直接降落至当前地面（${(spot?.y??p.y).toFixed(1)} m）`,2200);
  }
  mode();fade();
}
const clockPanel=$('#clockPanel');
const filmResult=$('#filmResult');
function openClock() {openPanel(clockPanel);}
function setTime(hour) {
  const a=tour;
  a.hour=(hour%24+24)%24;
  const minute=Math.floor(a.hour*60+1e-8)%1440;
  if(minute===a.minute) return;
  a.minute=minute;
  $('#hours').value=Math.floor(minute/60);
  $('#minutes').value=minute%60;
  $('#dayline').value=minute;
  $('#clockText').textContent=$('#photoTime').textContent=formatClock(a.hour+1e-10);
  $('#period').textContent=evalTimeOfDay(a.hour).periodLabel;
  for(const b of clockPanel.querySelectorAll('[data-minute]')) b.classList.toggle('chosen',+b.dataset.minute===minute);
}
function initClock() {
  for(const [id,n] of [['hours',24],['minutes',60]]) {
    const field=$('#'+id);
    for(let i=0;i<n;i++) field.add(new Option(String(i).padStart(2,'0'),i));
    field.onchange=()=>setTime(+$('#hours').value+$('#minutes').value/60);
  }
  $('#dayline').oninput=e=>setTime(e.target.value/60);
  $('#backHour').onclick=()=>setTime(tour.hour-1);
  $('#nextHour').onclick=()=>setTime(tour.hour+1);
  const rates=clockPanel.querySelectorAll('[data-rate]');
  function speed(rate) {
    tour.rate=rate;
    for(const b of rates) b.setAttribute('aria-pressed',+b.dataset.rate===rate);
    $('#clock').classList.toggle('paused',!rate);
  }
  for(const b of rates) b.onclick=()=>speed(+b.dataset.rate);
  for(const b of clockPanel.querySelectorAll('[data-minute]')) b.onclick=()=>setTime(b.dataset.minute/60);
  speed(tour.rate);
  setTime(tour.hour);
}

const slots=[
  {id:'hand',key:'0',name:'空手',kind:'常规',sub:'收起当前道具'},
  ...FIREWORKS.map((item,i)=>({
    ...item,key:String(4+i),label:['鞭炮','喷泉','礼花','彩蝶','仙女棒','加特林'][i],
    kind:item.held?'手持类':'放置类',sub:item.held?'按住 E 燃放':'R 放置 · E 点火',
    tone:item.held?'red':'gold'
  })),
  {id:'snowball',key:'X',name:'雪球',winter:true,sub:'按住 E 蓄力，松开抛出'},
  {id:'snowman',key:'Y',name:'DIY 堆雪人',label:'堆雪人',winter:true,sub:'R 放置 · J 造型'}
];
const gearEl=$('#gear'),gearUse=$('#gearUse');
const canEquip=()=>!tour.flying && !tour.player.skating && !tour.player.flying;
const playing=()=>!tour.inMenu && !tour.chatTyping && !tour.wardrobeOpen && !tour.wheelOpen && !tour.photo.active && !tour.photo.albumOpen && !hasModal();
let heldBy=null,drag=null;
function cancelInput() {
  keys.clear();
  drag=heldBy=null;
  const {fw,snow,bball}=tour;
  if(fw?.holding) fw.hold(false);
  if(snow?.charging) snow.select('snowball');
  bball?.cancelCharge();
  bball?.setDefending(false);
}
function setWeatherMode(mode,fromNetwork=false) {
  if(tour.multiplayer?.connected&&!fromNetwork){tour.multiplayer.setWeather(((mode%3)+3)%3);return;}
  const m=((mode%3)+3)%3;
  const {snow}=tour;
  tour.weatherMode=m;
  if(m!==2 && snow.current) equip(slots[0]);
  snow.setWeather(m===2);
  const icons=['sun','rain','snow'], labels=['晴朗','细雨','大雪'];
  $('#weather').setAttribute('aria-pressed',m>0);
  $('#weather span').innerHTML=icon(icons[m]);
  $('#weatherText').textContent=labels[m];
  $('#weather').title='切换天气：晴朗 / 细雨 / 大雪 (N)';
  const msgs=[
    '晴朗 · 校园放晴，雪人与湖冰消融',
    '细雨 · 檐下遮雨、湿地涟漪与灯影倒映',
    '大雪 · 龙湖结冰 · 按住 Q 选道具 · X 雪球 · Y 堆雪人'
  ];
  notify(msgs[m],2400);
}
function weather() {
  setWeatherMode(tour.weatherMode+1);
}
tour.setWeatherMode=setWeatherMode;
function equip(slot) {
  const {fw,snow,bball}=tour;
  if(fw.ignition || (!canEquip() && slot.id!=='hand')) return;
  if(slot.winter && !snow.enabled) return notify('按 N 开启大雪');
  if(slot.id!=='hand' && bball?.holding) bball.dropBall(true);
  heldBy=null;
  fw.select(slot.winter || slot.id==='hand'?null:slot.id);
  snow.select(slot.winter?slot.id:null);
  $('#diy').hidden=true;
  $('#gearName').innerHTML=icon(slot.id)+slot.name;
  gearEl.classList.toggle('winter',!!slot.winter);
  $('#styleBtn').hidden=slot.id!=='snowman';
  fade();
}
async function aim() {
  $('#diy').hidden=true;
  fade();
  canvas.focus({preventScroll:true});
  try {await canvas.requestPointerLock();}
  catch {notify('可按住鼠标拖动环视');}
}
function initGear(actions) {
  for(const slot of slots) actions[(slot.winter?'Key':'Digit')+slot.key]=()=>equip(slot);
  const labels={body:'体型',hat:'帽子',scarf:'围巾',nose:'鼻子',face:'表情',arms:'手持',buttons:'纽扣'};
  const s=tour.snow;
  for(const [key,values] of Object.entries(SNOWMAN_OPTIONS)) {
    const label=document.createElement('label'),field=document.createElement('select');
    label.textContent=labels[key];
    for(const value of values) field.add(new Option(value,value));
    field.value=s.style[key];
    field.onchange=()=>{s.configure({[key]:field.value});field.blur();};
    label.append(field);$('#parts').append(label);
  }
  $('#styleBtn').onclick=$('#foldDIY').onclick=actions.KeyJ=()=>{
    if(!canEquip() || s.current!=='snowman') return;
    $('#diy').hidden=!$('#diy').hidden;
    if(!$('#diy').hidden) unlock();
    canvas.focus({preventScroll:true});
  };
  $('#finishDIY').onclick=aim;
  $('#undoMan').onclick=()=>s.undo();
  $('#clearMen').onclick=()=>s.clearOwned();
  $('#placeMan').onclick=()=>useItem('KeyR');
  equip(slots[0]);
  $('#hints').classList.remove('vanish');
}
function useItem(code) {
  const {fw,snow}=tour;
  if(!canEquip() || heldBy || fw.ignition) return;
  const mouse=code==='Mouse0';
  if(snow.current==='snowman') {
    if((mouse || code==='KeyR') && !snow.place()) notify('请移至平坦空地');
  } else if(snow.current==='snowball' || (fw.current && !fw.preview)) {
    if(code==='KeyR') return;
    heldBy=code;
    (snow.current?snow:fw).hold(true);
  } else if(code==='KeyE' || (mouse && fw.nearby)) {
    if(!fw.ignite() && fw.current) notify('请先放置，再走近引信');
  } else if(fw.preview) {
    if(fw.place()) notify('已放置 · 走近后按 E 或锁鼠左键点火');
    else notify(fw.nearby?'靠近引信 · 按 E 点火':'请对准平坦开阔处，留出燃放空间');
  }
}
function releaseItem(code) {
  if(heldBy!==code) return;
  heldBy=null;
  if(tour.snow.charging) tour.snow.hold(false);
  if(tour.fw.holding) tour.fw.hold(false);
}
function itemPrompt(active) {
  const {snow,fw,player,bball}=tour;
  const el=$('#actionPrompt');
  const gear=active && (snow.current || fw.current);
  const locked=document.pointerLockElement===canvas;
  const placeKey=locked?'左键 / R':'R',useKey=locked?'左键 / E':'E';
  let key='',text='';
  if(active) {
    const bp=bball?.getPrompt?.();
    if(fw.ignition) text=fw.ignition.elapsed<fw.ignition.contact?'正在点火':'引信已燃 · 请后退';
    else if(snow.current==='snowball') {
      key=useKey;
      text=snow.charging?'松开抛出 '+Math.round(100*snow.charge)+'%':'蓄力后松开';
    } else if(snow.preview) {
      key=placeKey;
      text=(snow.preview.visible?'放置':'换个位置')+' · 已堆 '+snow.placed.length;
      $('#placeMan').disabled=!snow.preview.visible;
      $('#undoMan').disabled=$('#clearMen').disabled=!snow.placed.length;
    } else if(fw.nearby) {key=useKey;text='点燃引信';}
    else if(fw.preview) {key=placeKey;text=fw.preview.visible?'放置 · 走近点火':'移至空地或靠近引信';}
    else if(fw.current) {key=useKey;text='按住燃放';}
    else if(bp) {key=bp.key;text=bp.text;}
    else if(player.parkourHint) {key='空格';text=player.parkourHint.label;}
  }
  if(bball?.holding) fade();
  gearEl.hidden=!gear || !!bball?.holding;
  el.hidden=!!gear || !!bball?.holding || !text;
  if(gear) {
    const hint=key?key+' '+text:text;
    if(gearUse.textContent!==hint) gearUse.textContent=hint;
    return;
  }
  if(!text) return;
  const k=el.firstElementChild,t=el.lastElementChild;
  k.hidden=!key;
  if(k.textContent!==key) k.textContent=key;
  if(t.textContent!==text) t.textContent=text;
}

async function fullscreen() {
  try {
    if(document.fullscreenElement)await document.exitFullscreen();
    else await document.documentElement.requestFullscreen();
  } catch {notify('请使用浏览器全屏快捷键');}
}
function place(spot) {
  const a=tour,[x,y,z]=spot.position,[tx,ty,tz]=spot.target;
  if(atlas.open)atlas.close();
  keys.clear();fade();$('#tip').textContent='';
  a.shot=null;a.flying=false;lens(0);
  a.player.place(x,z,y);
  a.yaw=a.heading=yawOf(spot);
  const dist=Math.hypot(tx-x,tz-z);
  a.pitch=clamp(Math.atan2(ty-a.player.y-1.60,dist),-.32,.4);
  a.arm=a.first?0:a.distance;
  a.reset=true;
  a.guide.arrive(spot);
  mode();
}
function look(dx,dy) {
  const a=tour;
  if((dx||dy) && a.player?.skating) a.freeLookUntil=performance.now()+350;
  a.yaw+=dx*.0021;
  a.pitch=clamp(a.pitch-dy*.0021,-1.527,1.466);
}

// ---------------- 径向功能轮盘 ----------------
const WHEEL_ITEMS=[
  {id:'view',label:'切换人称',sub:'1 第一人称 / 2 第二人称 / 3 第三人称 (1-3 / V)',icon:'person',run:person},
  {id:'skate',label:'街头滑板',sub:'高速滑行 · C 漂移 · E 抬头 · 空格 豚跳 (B)',icon:'skate',run:toggleSkate},
  {id:'wardrobe',label:'角色换装',sub:`打开 3D 角色衣橱，切换 ${OUTFITS.length} 套造型 (U)`,icon:'wardrobe',run:()=>openWardrobe(false)},
  {id:'fly',label:'单人飞行',sub:'F 起飞或落地 · L 切换碰撞，起飞默认开启',icon:'fly',run:fly},
  {id:'photo',label:'拍照模式',sub:'P 自由取景 · 可穿过场景，按 M 添加运镜机位',icon:'camera',run:()=>tour.photo?.enter()},
  {id:'album',label:'校园相册',sub:'浏览、收藏与下载你定格的校园照片 (K)',icon:'album',run:()=>tour.photo?.openAlbum()},
  {id:'clock',label:'校园时钟',sub:'调整时间和流速 (T)',icon:'clock',run:openClock},
  {id:'weather',label:'晴朗 / 大雪',sub:'切换天气，解锁雪球和雪人 (N)',icon:'snow',run:weather},
  {id:'map',label:'校园大地图',sub:'打开总平图与全校地标传送 (M)',icon:'map',run:()=>openPanel(atlas)},
  {id:'pack',label:'道具',sub:'步行时点选道具，也可按住 Q 快选',icon:'pack',run:()=>openWheel(slots)}
];
const wheelWedges=[], wheelSlotEls=[];
let wheelChoices;

function drawWheel(choices) {
  wheelChoices=choices;
  const svg=$('#wheelSvg'), labels=$('#wheelSlots');
  svg.replaceChildren();labels.replaceChildren();
  wheelWedges.length=wheelSlotEls.length=0;
  const n=choices.length, step=Math.PI*2/n, rIn=74, rOut=188, gap=.026;
  const ns='http://www.w3.org/2000/svg';
  for(let i=0;i<n;i++) {
    const item=choices[i];
    const a0=-Math.PI/2-step/2+i*step+gap;
    const a1=-Math.PI/2+step/2+i*step-gap;
    const mid=-Math.PI/2+i*step;
    const x0=Math.cos(a0)*rOut, y0=Math.sin(a0)*rOut;
    const x1=Math.cos(a1)*rOut, y1=Math.sin(a1)*rOut;
    const x2=Math.cos(a1)*rIn,  y2=Math.sin(a1)*rIn;
    const x3=Math.cos(a0)*rIn,  y3=Math.sin(a0)*rIn;
    const path=document.createElementNS(ns,'path');
    path.setAttribute('d',`M${x0.toFixed(1)},${y0.toFixed(1)} A${rOut},${rOut} 0 0,1 ${x1.toFixed(1)},${y1.toFixed(1)} L${x2.toFixed(1)},${y2.toFixed(1)} A${rIn},${rIn} 0 0,0 ${x3.toFixed(1)},${y3.toFixed(1)} Z`);
    path.setAttribute('class','wedge');
    path.dataset.index=String(i);
    path.addEventListener('click',()=>{
      if(!tour.wheelHold) {highlightWheel(i);closeWheel(true);}
    });
    svg.appendChild(path);
    wheelWedges.push(path);

    const slot=document.createElement('div');
    slot.className='wheelSlot';
    const rMid=(rIn+rOut)*.515;
    slot.style.left=(50+Math.cos(mid)*rMid/4)+'%';
    slot.style.top=(50+Math.sin(mid)*rMid/4)+'%';
    const tone=item.winter?'ice':item.tone;
    if(tone) {path.classList.add(tone);slot.classList.add(tone);}
    slot.innerHTML=icon(item.icon||item.id)+'<span>'+(item.label||item.name)+'</span>'+
      (item.key?'<small>'+item.key+'</small>':'');
    labels.appendChild(slot);
    wheelSlotEls.push(slot);
  }
}
function initWheel() {
  wheelEl.addEventListener('pointermove',e=>{
    if(!tour.wheelOpen || document.pointerLockElement) return;
    const rect=wheelEl.querySelector('.wheelPanel').getBoundingClientRect();
    const dx=e.clientX-(rect.left+rect.width/2);
    const dy=e.clientY-(rect.top+rect.height/2);
    selectWheelVector(dx,dy,rect.width*.18);
  });
  wheelEl.addEventListener('click',e=>{
    if(!tour.wheelHold && e.target===wheelEl) closeWheel(false);
  });
}
function highlightWheel(i) {
  tour.wheelIndex=i;
  for(let k=0;k<wheelChoices.length;k++) {
    wheelWedges[k].classList.toggle('active',k===i);
    wheelSlotEls[k].classList.toggle('active',k===i);
  }
  const item=wheelChoices[i];
  if(wheelChoices===slots) {
    const locked=item?.winter && !tour.snow.enabled;
    $('#wheelIcon').innerHTML=icon(item?.id||'pack');
    $('#wheelTitle').textContent=item?.name||'道具轮盘';
    $('#wheelKind').textContent=item?.winter?'雪天专属':item?.kind||'随身道具';
    const hint=tour.wheelHold?'指向后松开 Q':'指向后点击选择';
    $('#wheelSub').textContent=locked?'按 N 开启大雪':item?.sub||hint;
    return;
  }
  $('#wheelTitle').textContent=item?item.label:'功能轮盘';
  $('#wheelSub').textContent=item?item.sub:(tour.wheelHold?'移动选择 · 松开 Tab 执行':'点击任意扇区执行功能');
}
function selectWheelVector(dx,dy,deadZone) {
  const n=wheelChoices.length;
  const angle=Math.atan2(dx,-dy);
  const idx=Math.hypot(dx,dy)<deadZone?-1:(Math.round(angle*n/(Math.PI*2))+n)%n;
  if(idx!==tour.wheelIndex) highlightWheel(idx);
}
function syncSnowSlots() {
  const locked=!tour.snow.enabled;
  slots.forEach((slot,i)=>{
    if(!slot.winter) return;
    wheelWedges[i].setAttribute('aria-disabled',locked);
    wheelSlotEls[i].querySelector('small').innerHTML=locked?icon('lock'):slot.key;
  });
}
function openWheel(choices=WHEEL_ITEMS,hold=false) {
  if(hasModal()) return;
  const pack=choices===slots;
  if(pack && !canEquip()) return notify('步行时可使用道具');
  if(hud.hidden) hud.hidden=false;
  cancelInput();
  if(wheelChoices!==choices) drawWheel(choices);
  wheelEl.classList.toggle('pack',pack);
  wheelEl.setAttribute('aria-label',pack?'道具轮盘':'功能轮盘');
  if(pack) syncSnowSlots();
  tour.wheelOpen=true;
  tour.wheelHold=hold;
  tour.wheelCursor.x=0;tour.wheelCursor.y=0;
  wheelEl.hidden=false;
  highlightWheel(-1);
  fade();
}
function closeWheel(execute=false) {
  if(!tour.wheelOpen) return;
  const item=wheelChoices[tour.wheelIndex];
  tour.wheelOpen=false;
  tour.wheelHold=false;
  wheelEl.hidden=true;
  tour.wheelIndex=-1;
  if(execute && item) {
    if(wheelChoices===slots) equip(item);
    else item.run();
  }
}

const frogBar=$('#frogActions');
const frogButtons=new Map();
const canGesture=()=>tour.avatar.isFrog&&playing()&&canEquip()&&$('#diy').hidden;
function triggerFrog(button) {
  if(!canGesture()) return;
  const p=tour.player;
  if(!p.grounded||p.parkour||Math.hypot(p.vx,p.vz)>.03) return notify('停下脚步再做动作',1200);
  if(tour.first) setCamMode(1,true);
  tour.avatar.playFrogAction(button.dataset.clip);
  fade();
  canvas.focus({preventScroll:true});
}

function bindControls() {
  for(const button of frogBar.querySelectorAll('button')) {
    frogButtons.set(button.dataset.key,button);
    button.onclick=()=>triggerFrog(button);
  }
  const actions={
    BracketLeft:()=>nextView(-1),BracketRight:()=>nextView(1),
    Digit1:()=>setCamMode(0),Digit2:()=>setCamMode(1),Digit3:()=>setCamMode(2),
    KeyV:person,KeyB:toggleSkate,KeyU:()=>openWardrobe(false),KeyF:fly,
    KeyP:()=>tour.photo?.enter(),KeyK:()=>tour.photo?.openAlbum(),
    KeyM:()=>openPanel(atlas),KeyT:openClock,KeyN:weather,
    KeyH:()=>{hud.hidden=!hud.hidden;},KeyG:fullscreen,Slash:()=>openPanel(help),
    KeyZ:toggleRadar,CapsLock:toggleWalk
  };
  const moves=['KeyW','KeyA','KeyS','KeyD','KeyQ','KeyE','ShiftLeft','ShiftRight','Space',
    'ArrowRight','ArrowLeft','ArrowUp','ArrowDown'];

  initClock();
  initGear(actions);
  addEventListener('keydown',e=>{
    if(e.defaultPrevented || e.isComposing || e.metaKey || tour.photo.albumOpen || tour.chatTyping) return;
    const code=e.code;
    if(hasModal()) {
      if(code==='Escape' || (clockPanel.open && code==='KeyT') ||
          (atlas.open && code==='KeyM' && e.target.tagName!=='INPUT') || (help.open && code==='Slash')) {
        e.preventDefault();
        if(!e.repeat) document.querySelector('dialog[open]').close();
      }
      return;
    }
    if(tour.wardrobeOpen) {
      if(code==='KeyU' && !e.repeat) closeWardrobe(false);
      return;
    }
    if(tour.inMenu) return;
    if(tour.photo.active) {
      if(moves.includes(code) && code!=='Space' && !(code.startsWith('Arrow') && e.target.matches('input,select'))) {
        e.preventDefault();
        if(!e.repeat) keys.add(code);
      }
      return;
    }
    if(tour.wheelOpen) {
      e.preventDefault();
      if(code==='Escape') closeWheel(false);
      if(code==='KeyN' && !e.repeat && wheelChoices===slots) {
        weather();syncSnowSlots();highlightWheel(tour.wheelIndex);
      }
      return;
    }
    if(code==='KeyL' && soloFlight() && !e.ctrlKey && !e.altKey &&
       !e.target.isContentEditable && !e.target.matches?.('input,textarea,select')) {
      e.preventDefault();
      if(!e.repeat) toggleFlightCollision();
      return;
    }
    if(tour.avatar.isFrog && frogButtons.has(code)) {
      if(e.repeat||e.altKey||e.ctrlKey||e.target.isContentEditable||e.target.matches?.('input,textarea,select')) return;
      e.preventDefault();
      triggerFrog(frogButtons.get(code));
      return;
    }
    if(e.target.tagName==='SELECT' && ['Space','Enter','ArrowDown','ArrowUp','ArrowLeft','ArrowRight'].includes(code)) return;
    if(code==='KeyQ' && canEquip() && tour.bball?.holding) {
      e.preventDefault();
      if(!e.repeat) tour.bball.triggerPass();
      return;
    }
    if(code==='Tab' || (code==='KeyQ' && canEquip())) {
      e.preventDefault();
      if(!e.repeat) openWheel(code==='Tab'?WHEEL_ITEMS:slots,code);
      return;
    }
    if(code==='Escape') {
      if(document.pointerLockElement) unlock();
      else if(!$('#diy').hidden) actions.KeyJ();
      return;
    }
    if(code==='ControlLeft' || code==='KeyC') {
      e.preventDefault();
      if(tour.player.flying || tour.player.skating) keys.add(code);
      else if(code==='KeyC' && tour.bball?.holding) { if(!e.repeat) tour.bball.triggerCrossover(); }
      else if(!e.repeat) toggleCrouch();
      return;
    }
    if(code==='AltLeft') {
      e.preventDefault();
      if(!e.repeat) toggleWalk();
      return;
    }
    if(e.altKey || (e.ctrlKey && !keys.has('ControlLeft'))) return;
    if(canEquip() && (code==='KeyR'||code==='KeyE')) {
      e.preventDefault();
      if(!e.repeat) {
        if(code==='KeyR' && tour.bball?.holding) { tour.bball.dropBall(); return; }
        if(code==='KeyE' && tour.bball?.holding) { tour.bball.startShotCharge('KeyE'); return; }
        if(code==='KeyE' && !tour.fw.current && !tour.snow.current && tour.bball?.tryPickupOrSteal()) return;
        useItem(code);
      }
      return;
    }
    if(moves.includes(code)) {
      e.preventDefault();fade();
      if(!e.repeat) keys.add(code);
      if(!e.repeat && code==='Space' && !tour.flying) {
        if(tour.player.skating) tour.player.ollie();
        else if(!tour.player.flying) {
          tour.player.triggerSpace(Math.sin(tour.yaw),-Math.cos(tour.yaw));
          tour.bball?.tryBlockOrReboundOnJump();
        }
      }
    } else if(actions[code] && !e.repeat) {
      e.preventDefault();
      actions[code]();
    }
  });
  addEventListener('keyup',e=>{
    keys.delete(e.code);
    releaseItem(e.code);
    if(e.code==='KeyE') tour.bball?.releaseShotCharge('KeyE');
    if(e.code===tour.wheelHold) {e.preventDefault();closeWheel(true);}
  });
  function blurGame() {cancelInput();closeWheel(false);}
  addEventListener('blur',blurGame);
  document.addEventListener('visibilitychange',blurGame);

  canvas.addEventListener('contextmenu',e=>e.preventDefault());
  canvas.addEventListener('pointerdown',e=>{
    if(tour.wheelOpen && !tour.wheelHold && e.button===0) {closeWheel(true);return;}
    if(!playing()) return;
    if(document.pointerLockElement===canvas) {
      if(e.button===0) {
        if(tour.bball?.holding) tour.bball.startShotCharge('Mouse0');
        else useItem('Mouse0');
      } else if(e.button===2) {
        if(tour.bball?.holding) tour.bball.triggerPass();
        else tour.bball?.setDefending(true);
      }
      return;
    }
    if(e.button!==0 && e.button!==2) return;
    drag={x:e.clientX,y:e.clientY,moved:false};
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove',e=>{
    if(!drag||document.pointerLockElement||!playing())return;
    const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
    if(!drag.moved && Math.hypot(dx,dy)<=4) return;
    drag.moved=true;
    look(dx,dy);fade();
    drag.x=e.clientX;drag.y=e.clientY;
  });
  canvas.addEventListener('pointercancel',cancelInput);
  canvas.addEventListener('pointerup',e=>{
    if(e.button===0) {
      releaseItem('Mouse0');
      tour.bball?.releaseShotCharge('Mouse0');
    } else if(e.button===2) {
      tour.bball?.setDefending(false);
    }
    const click=drag && !drag.moved;
    drag=null;
    if(!click || e.button!==0 || !playing() || document.pointerLockElement || e.pointerType==='touch') return;
    aim();
  });

  // 锁定鼠标偶尔会单轴跳过半个屏幕。仅暂存孤立的大样本，连续同向甩鼠保留完整位移。
  let lastMouse=0,lastX=0,lastY=0;
  function lockedDelta(value,last,recent) {
    const same=recent && value*last>0 && Math.min(Math.abs(value),Math.abs(last))*6>=Math.max(Math.abs(value),Math.abs(last));
    if(same && Math.abs(last)>560) return value+last;
    return Math.abs(value)>560 && !same?0:value;
  }
  document.addEventListener('mousemove',e=>{
    if(document.pointerLockElement===canvas && !hasModal() && !tour.photo?.active) {
      if(tour.wheelOpen) {
        // 限制半径而非逐轴截断，快速斜向移动仍落在原方向的扇区。
        const cursor=tour.wheelCursor;
        const x=cursor.x+e.movementX,y=cursor.y+e.movementY;
        const scale=160/Math.max(160,Math.hypot(x,y));
        cursor.x=x*scale;cursor.y=y*scale;
        selectWheelVector(cursor.x,cursor.y,26);
      } else {
        const recent=e.timeStamp-lastMouse<40;
        const dx=lockedDelta(e.movementX,lastX,recent),dy=lockedDelta(e.movementY,lastY,recent);
        lastMouse=e.timeStamp;
        lastX=dx===0?e.movementX:clamp(e.movementX,-560,560);
        lastY=dy===0?e.movementY:clamp(e.movementY,-560,560);
        look(dx,dy);
      }
    }
  });
  document.addEventListener('pointerlockchange',()=>{
    lastMouse=lastX=lastY=0;
    const locked=document.pointerLockElement===canvas;
    hud.classList.toggle('locked',locked);
    if(locked)notify('Esc 释放鼠标 · 步行时按住 Q 选道具');
    else cancelInput();
  });
  canvas.addEventListener('wheel',e=>{
    if(!playing()) return;
    e.preventDefault();
    if(tour.flying)tour.flyPos.y=clamp(tour.flyPos.y-e.deltaY*.105,1.8,560);
    else {
      if(tour.camMode===0) {
        if(e.deltaY>0) setCamMode(2,true);
        return;
      }
      tour.distance=clamp(tour.distance+Math.sign(e.deltaY)*.55,2.2,7.8);
      mode();
    }
  },{passive:false});

  for(const [id,fn] of Object.entries({
    clock:openClock,weather,person,fly,skateBtn:toggleSkate,fullscreen,help:actions.Slash,guide:actions.KeyM,
    flightCollision:toggleFlightCollision,photoBtn:()=>tour.photo?.enter(),
    albumBtn:()=>tour.photo?.openAlbum(),
    wardrobeBtn:()=>openWardrobe(false),
    wheelBtn:()=>openWheel(),packBtn:()=>openWheel(slots)
  })) {
    $('#'+id).onclick=e=>{fn();e.currentTarget.blur();};
  }
  $('#panorama').onclick=()=>panorama(false);
  $('#twilight').onclick=()=>{
    const u07=Object.keys(tour.nav.views).find(k=>k.includes('暮色')&&k.includes('U07'))
      || tour.nav.checkpoint.find(k=>k.includes('U07'))
      || tour.nav.checkpoint.find(k=>k.includes('暮色'));
    setTime(18+10/60);
    panorama(u07);
  };
  $('#districtBtn')?.addEventListener('click',()=>{
    if(tour.multiplayer?.inRoom)return notify('联机模式禁止飞行与鸟瞰');
    atlas.close();
    tour.flying=true;tour.shot=null;
    tour.flyPos.set(0,320,380);
    tour.yaw=0;tour.pitch=-0.42;
    mode();
    notify('周边三公里鸟瞰 · WASD 飞行 · Q/E 升降 · F 返回角色',3000);
  });
  for(const dialog of [help,atlas,clockPanel]) {
    for(const button of dialog.querySelectorAll('[data-close]')) button.onclick=()=>dialog.close();
    dialog.addEventListener('close',()=>canvas.focus({preventScroll:true}));
    dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close();});
  }
  document.addEventListener('fullscreenchange',()=>$('#fullscreen span').innerHTML=icon(document.fullscreenElement?'contract':'expand'));
}

function updateHUD(player) {
  // 无限体力跑路：已取消能量条，保留简洁姿态与楼层/高度状态栏
  const badge=$('#stanceBadge');
  let label='站立', state='stand';
  if(tour.flying) {label='鸟瞰';state='parkour';}
  else if(player.flying) {label='飞行';state='fly';}
  else if(player.skating) {
    if(!player.grounded) {label='豚跳';state='parkour';}
    else if(player.drifting) {label='漂移';state='drift';}
    else if(player.manual) {label='抬头';state='manual';}
    else if(player.boostTimer>0 || player.sprinting) {label='极速滑板';state='skate';}
    else {label='滑板';state='skate';}
  }
  else if(player.bball?.dunk) {label='战斧暴扣';state='sprint';}
  else if(player.bball?.euro) {label='欧洲步';state='parkour';}
  else if(player.bball?.layup) {label='飞身上篮';state='parkour';}
  else if(player.bball?.stepback) {label='后撤步';state='parkour';}
  else if(player.bball?.charging) {label='跳投';state='parkour';}
  else if(player.bball?.moveKind==='spin') {label='转身过人';state='drift';}
  else if(player.bball?.moveKind==='behind') {label='背后运球';state='drift';}
  else if(player.bball?.moveKind==='cross') {label='大变向';state='drift';}
  else if(player.bball?.holding) {label='运球';state='skate';}
  else if(player.bball?.defending) {label='防守';state='crouch';}
  else if(player.parkour) {label=player.parkour.label;state='parkour';}
  else if(!player.grounded) {label='腾空';state='parkour';}
  else if(player.crouching) {label='下蹲';state='crouch';}
  else if(player.sprinting) {label='冲刺';state='sprint';}
  else if(player.walking) {label='漫步';state='stand';}
  if(badge.textContent!==label) {badge.textContent=label;badge.dataset.state=state;}

  // 滑板实时速度表与特技徽标（漂移 / 抬头计时 / 豚跳 / 出弯增压）
  if(player.skating && !tour.flying) {
    const kmh=Math.round(Math.hypot(player.vx||0,player.vz||0)*3.6);
    const sv=$('#skateSpeedVal');if(sv) sv.textContent=String(kmh);
    const tr=$('#skateTrick');
    if(tr) {
      let txt='', kind='';
      if(!player.grounded) {txt='豚跳 OLLIE';kind='air';}
      else if(player.drifting) {txt='漂移 POWERSLIDE';kind='drift';}
      else if(player.manual) {txt=`抬头 MANUAL ${player.manualTime.toFixed(1)}s`;kind='manual';}
      else if(player.boostTimer>0) {txt='出弯增压 BOOST!';kind='boost';}
      tr.hidden=!txt;
      if(txt) {tr.textContent=txt;tr.dataset.kind=kind;}
    }
  }

  const floorEl=$('#floorBadge');
  const floorStr=$('#area').dataset.floor;
  const elev=tour.flying
    ? (tour.flyPos.y.toFixed(0)+'m')
    : (player.flying ? (player.y.toFixed(1)+'m') : (floorStr?(floorStr+'F'):(player.y.toFixed(1)+'m')));
  if(floorEl.textContent!==elev) floorEl.textContent=elev;

}

// 步行、滑板和实体飞行共用同一镜头。锚点高度与镜臂解耦，收臂时不再反向改变探测高度。
function followCamera(dt) {
  const a=tour,p=a.player,cam=a.camera;
  const cm=CAM_MODES[a.camMode],front=cm.mode==='front';
  const bump=-Math.sin(p.landImpact*Math.PI)*.065;
  const eye=p.eyeHeight+(a.avatar.isFrog?(p.skating?.012:-.049):0);
  const target=p.viewY+eye+(cm.first?0:p.skating?.22:.26)+bump;
  const sign=front?1:-1;
  const rx=sign*dir.x,ry=sign*dir.y,rz=sign*dir.z;
  if(p.flying && !p.flightCollision) {
    // 无碰撞飞行时直接使用人物视点和用户设定的镜距，不做头顶、镜臂或转向预测检测。
    anchor.set(p.x,target,p.z);
    a.arm=a.lastMargin=cm.first?0:a.distance;
  } else {
    const y=a.reset||motion?target:Math.min(p.y+p.eyeHeight+.55,damp(anchor.y,target,p.grounded?16:32,dt));
    const head=p.y+(p.crouching?.48:.85);
    const ceiling=a.ground.raycastSolid3D(p.x,head,p.z,0,1,0,Math.max(.25,y-head+.25),true);
    anchor.set(p.x,clamp(y,head,head+Math.max(0,ceiling-.22)),p.z);
    const goal=cm.first?0:a.distance*clamp((1.14+sign*a.pitch)*1.55,.35,1);
    const margin=a.ground.boomAlong(anchor,rx,ry,rz,goal,true);
    if(a.reset || motion) a.arm=margin;
    else {
      // 转向楼板、墙角前先缓收。预测只参与平滑，当前的实测间距始终是硬上限。
      const turn=clamp((a.yaw-a.lastYaw)*.15/dt,-.52,.52);
      let clear=Math.min(a.lastMargin,margin);
      if(goal && Math.abs(turn)>.025) {
        const c=Math.cos(turn),s=Math.sin(turn);
        const ahead=a.ground.boomAlong(anchor,rx*c-rz*s,ry,rz*c+rx*s,goal,true);
        clear=Math.min(clear,ahead);
      }
      const next=damp(a.arm,clear,clear<a.arm?22:6,dt);
      a.arm=Math.min(margin,a.arm+dt*6,next);
    }
    a.lastMargin=margin;
  }
  a.lastYaw=a.yaw;
  const hide=front?.72:.92;
  a.avatar.model.visible=!cm.first && a.arm>(a.avatar.model.visible?hide:hide+.28);
  cam.position.set(anchor.x+rx*a.arm,anchor.y+ry*a.arm,anchor.z+rz*a.arm);
  // 三种人称共用原有构图。
  const tilt=cm.first?0:front?.21:.135;
  cam.rotation.set(Math.max(-1.54,(front?-a.pitch:a.pitch)-tilt),-a.yaw-(front?Math.PI:0),0,'YXZ');
}

function updateCamera(dt,elapsed) {
  const a=tour,player=a.player,cam=a.camera;
  if(!a.wheelOpen) {
    look(dtKey('ArrowRight','ArrowLeft')*dt*815,dtKey('ArrowDown','ArrowUp')*dt*703);
  }
  const s=Math.sin(a.yaw),c=Math.cos(a.yaw),sp=Math.sin(a.pitch),cp=Math.cos(a.pitch);
  dir.set(s*cp,sp,-c*cp);

  const forward=a.wheelOpen?0:dtKey('KeyW','KeyS');
  const right=a.wheelOpen?0:dtKey('KeyD','KeyA');
  const moving=forward!==0||right!==0;
  const shiftHeld=!a.wheelOpen && (keys.has('ShiftLeft')||keys.has('ShiftRight'));

  // 取消体力消耗：按住 Shift 无限全速冲刺（慢跑 3.85 / 漫步 1.75 / 下蹲 2.1 / 无限冲刺 7.8）；2K 持球/防守时采用 2K 节奏
  let sprinting=false;
  const bbHolding=!!a.bball?.holding, bbDef=!!a.bball?.defending;
  if(!a.flying && !player.flying) {
    const canTurbo=!bbHolding || (a.bball?.stamina??1)>0.06;
    if(shiftHeld && moving && !player.crouching && !player.parkour && !bbDef && canTurbo) {
      sprinting=true;
      player.walking=false;
    }
    player.sprinting=sprinting;
  } else {
    player.sprinting=false;
  }

  const bbBoost=a.bball?.speedBoost?1.65:0;
  const moveSpeed=a.flying
    ? (shiftHeld?Math.min(240,85+a.flyPos.y*.18):Math.min(72,28+a.flyPos.y*.035))
    : player.flying
      ? (shiftHeld?42:14)
      : bbDef ? 3.35
      : bbHolding ? (a.bball?.charging?1.4:(sprinting?7.4+bbBoost:4.75+bbBoost))
      : (player.crouching?2.1:(sprinting?7.8:(player.walking?1.75:3.85)));
  const speed=moveSpeed/Math.max(1,Math.hypot(forward,right));
  const dx=(s*forward+c*right)*speed, dz=(-c*forward+s*right)*speed;
  const previous=player.stride;

  if(a.flying) {
    const p=a.flyPos;
    p.x+=dx*dt;p.z+=dz*dt;
    if(!a.wheelOpen && (keys.has('KeyE')||keys.has('KeyQ')))
      p.y=clamp(p.y+dtKey('KeyE','KeyQ')*speed*dt,1.5,1800);
    a.district?.limit(p);
    cam.position.copy(p);
    flightText.textContent='鸟瞰高度　'+p.y.toFixed(0)+' m　·　Q / E 升降 · F 返回角色';
    a.avatar.model.visible=false;
  } else if(player.skating) {
    const driftHeld=!a.wheelOpen && (keys.has('KeyC')||keys.has('ControlLeft'));
    const manualHeld=!a.wheelOpen && (keys.has('KeyE')||keys.has('KeyQ'));
    player.tickSkate(dt,{throttle:forward,steer:right,boost:shiftHeld,drift:driftHeld,manual:manualHeld,camYaw:a.yaw});
    player.parkourHint=null;

    // 极限国度式平滑追尾镜头：滑行转向时相机自然轻柔跟随板头方向，依然随时可鼠标自由环视
    const spd=Math.hypot(player.vx,player.vz);
    if(spd>1.8 && !a.wheelOpen && Math.abs(right)>.01 && performance.now()>a.freeLookUntil) {
      const dH=Math.atan2(Math.sin(player.skateHeading-a.yaw),Math.cos(player.skateHeading-a.yaw));
      a.yaw+=dH*(1-Math.exp(-dt*(player.drifting?2.4:3.6)));
      dir.set(Math.sin(a.yaw)*cp,sp,-Math.cos(a.yaw)*cp);
    }
    a.heading=player.skateHeading;
    a.avatar.pose(player,player.skateHeading,spd,elapsed,dt,a.reset);

    // 高速滑行动态 FOV 极速感（50° -> 最高 61°）
    if(!a.zoomFov) {
      const boostFov=clamp((spd-6.5)*.95,0,11)+(player.boostTimer>0?2.5:0);
      const targetFov=baseFov()+boostFov;
      a.fov=motion?targetFov:damp(a.fov,targetFov,6.0,dt);
      if(Math.abs(cam.fov-a.fov)>.02){cam.fov=a.fov;cam.updateProjectionMatrix();}
    }

  } else {
    let dy=0;
    if(player.flying) {
      const up=!a.wheelOpen && (keys.has('Space')||keys.has('KeyE')) ? 1 : 0;
      const dn=!a.wheelOpen && (keys.has('KeyQ')||keys.has('KeyC')||keys.has('ControlLeft')) ? 1 : 0;
      dy=(up-dn)*(shiftHeld?24:9.5);
    }
    player.tick(dt,dx,dz,dy);
    if(player.flying) {
      player.parkourHint=null;
      flightText.textContent='单人飞行　高度 '+player.y.toFixed(1)+' m　·　Space/E 上升 · Q/C 下降 · Shift 加速 · F 落地';
    } else {
      // 实时探测前方是否可翻越或攀爬
      player.parkourHint=a.ground.probeParkour(player,s,-c);
    }

    const pace=player.flying ? Math.hypot(player.vx,player.vz) : Math.abs(player.stride-previous)/dt;
    if(a.bball?.spinning) {}
    else if(a.bball?.charging || a.bball?.defending) a.heading=a.bball.faceYaw;
    else if(a.fw.current && !a.fw.preview && canEquip() && !player.parkour) a.heading=a.yaw;
    else if(moving && !player.parkour) a.heading=yawTo(dx,dz);
    else if(player.parkour) a.heading=player.parkour.heading;
    else if(player.flying) a.heading=a.yaw;
    a.avatar.pose(player,a.heading,pace,elapsed,dt,a.reset);

    // 冲刺 / 加速飞行动态 FOV 拉升（50° -> 55°/57°）
    if(!a.zoomFov) {
      const boostFov=player.flying ? (shiftHeld&&moving?7:2) : (sprinting&&pace>4.5?5:0);
      const targetFov=baseFov()+boostFov;
      a.fov=motion?targetFov:damp(a.fov,targetFov,6.5,dt);
      if(Math.abs(cam.fov-a.fov)>.02){cam.fov=a.fov;cam.updateProjectionMatrix();}
    }

  }
  if(!a.flying) {
    followCamera(dt);
    a.reset=false;
  }

  // 高空时提升近裁剪面，避免毫米级球场白线与大面积草坪争抢深度。
  const highY=a.flying || player.flying;
  const near=highY?Math.max(.118,(Math.floor(cam.position.y/5)*5-63)*.22):.118;
  if(cam.near!==near){cam.near=near;cam.updateProjectionMatrix();}
  if(a.flying) cam.rotation.set(a.pitch,-a.yaw,0,'YXZ');
  cam.updateMatrixWorld();

  updateHUD(player);
}

function frame(stamp) {
  const a=tour;
  const dt=clamp(((stamp-a.previous)||16.67)*.001,.001,.085);
  a.previous=stamp;
  const inPhoto=!!a.photo?.active;
  const viewing=a.photo?.albumOpen || filmResult.open;
  const showActions=canGesture();
  if(frogBar.hidden===showActions) frogBar.hidden=!showActions;
  if(showActions||frogBar.dataset.active) {
    const name=showActions&&a.avatar.frogAction||'';
    if(frogBar.dataset.active!==name) {
      frogBar.dataset.active=name;
      for(const b of frogButtons.values()) b.classList.toggle('active',b.dataset.clip===name);
    }
  }
  if(!a.ready || (!a.inMenu && !a.wardrobeOpen && !viewing)) {
    const time=stamp*.001, p=a.player, modal=hasModal();
    if(a.rate && !a.inMenu) setTime(a.hour+dt*a.rate/3600);
    const active=!inPhoto && !a.inMenu && !modal && !a.wheelOpen && canEquip();
    a.bball?.preUpdate(dt,active,{f:dtKey('KeyW','KeyS'),r:dtKey('KeyD','KeyA'),shift:keys.has('ShiftLeft')||keys.has('ShiftRight')});
    if(inPhoto) a.photo.tickCamera(dt,keys);
    else if(!modal) updateCamera(dt,time);
    const first=a.first && !inPhoto && !a.flying && !a.inMenu;
    const state={player:p,yaw:a.yaw,pitch:a.pitch,first,active};
    const shore=a.snow.update(dt,state);
    if(shore) {
      a.avatar.pose(p,p.skating?p.skateHeading:a.heading,0,time,dt,true);
      if(!inPhoto && !a.flying) {
        a.reset=true;
        followCamera(dt);
        a.camera.updateMatrixWorld();
        a.reset=false;
      }
      notify('湖冰已融 · 已返回岸边');
    }
    if(active && !first && a.fw.current && !a.fw.preview) {
      if(a.avatar.isFrog) state.grip=a.avatar.frogGrip();
      else state.handGrip=a.avatar.handGrip;
    }
    a.fw.update(dt,a.fp.prepare(state));
    a.bball?.postUpdate(dt,active);
    if(a.avatar.isFrog) a.fp.setVisible(false);
    else a.fp.update(dt,state);
    itemPrompt(active);
    a.camera.getWorldDirection(dir);
    a.model.update(a.camera.position);
    const rainTarget=a.weatherMode===1?1:0;
    a.rain=motion?rainTarget:clamp(a.rain+Math.sign(rainTarget-a.rain)*dt*.9,0,1);
    a.lights.update(a.camera.position,p,{hour:a.hour,snow:a.snow.amount,rain:a.rain},time,
      a.flying||p.flying&&p.y>25,dir,a.nav.views[a.shot]?.light==='west'?'west':'east',a.avatar.model.visible);
    if(a.district) {
      a.district.rainLevel.value=a.rain;
      a.district.update(a.camera.position,a.lights.uniforms.dusk.value,a.lights.uniforms.night.value,a.snow.amount,true);
    }
    a.shower?.update(true);
    a.garden?.update(a.camera.position,true);
    if(a.flowers) {
      a.flowers.update(a.camera.position,true);
      if(a.snow.amount>.35) a.flowers.root.visible=false;
    }
    a.dorm?.update(a.camera.position,p,dt,a.lights.uniforms.lampGlow.value,a.rain);
    a.avatar.updateLight(a.renderer,p);
    a.multiplayer?.tick(dt,stamp);
    a.reflect(a.renderer,a.scene,a.camera,dir,stamp*.001);
    a.post.render(a.scene,a.camera);
    if(inPhoto) a.photo.afterFrame();
    if(!inPhoto) {
      a.guide.update(a.flying?a.flyPos:a.player,a.yaw,a.flying,stamp,
        a.flying?{x:a.player.x,z:a.player.z,yaw:a.saved?.[0]??a.yaw}:null);
    }
    a.frames++;
  }
  if(!a.ready) {
    a.ready=true;
    if(document.querySelector('#startMulti')) document.querySelector('#startMulti').disabled=false;
    progress(100,'校园地图资源已就绪');
    a.dorm?.preload();
    const hint=$('#menuEnterHint');
    if(hint && a.inMenu) hint.hidden=false;
    if(a.pendingEnter || !a.inMenu) {
      if(a.inMenu) enterSolo();
      else {if(titleScreen) titleScreen.hidden=true;hud.hidden=false;}
    }
  }
  requestAnimationFrame(frame);
}

async function start() {
  initTitleMenu();
  const a=tour;
  a.renderer=new T.WebGLRenderer({canvas,antialias:false,powerPreference:'high-performance',alpha:false});
  a.scene=new T.Scene();
  a.camera=new T.PerspectiveCamera(50,1,.078,8500);
  function size(){
    a.camera.aspect=innerWidth/innerHeight;
    if(a.photo?.active) a.camera.updateProjectionMatrix();
    else lens(a.zoomFov);
    a.renderer.setPixelRatio(Math.min(devicePixelRatio,1.7,Math.sqrt(2750000/(innerWidth*innerHeight))));
    a.renderer.setSize(innerWidth,innerHeight,false);
  }
  size();addEventListener('resize',size);
  const observer={};
  a.avatar=visitor({onProgress:e=>observer.progress?.(e)});
  const {nav,gltf,landscape,cover,beds}=await loadStartup(a.avatar,observer,progress,$('#readyRetry'));
  progress(99,'初始化场景 · 地形与路网');
  await new Promise(requestAnimationFrame);
  const district=await surroundings(a.renderer,landscape);
  const details=await siteDetails(cover,beds);
  a.nav=nav;
  const dormRooms=prepareDormNavigation(gltf,nav);
  a.ground=new Ground(nav);
  a.lights=lighting(a.scene,a.renderer,nav);
  a.post=createPost(a.renderer,a.lights.uniforms);
  if(details?.cover) a.lights.uniforms.coverMap.value=details.cover;
  if(district) {
    a.district=district;
    a.scene.add(district.root);
    Object.assign(a.lights.uniforms,district.uniforms);
  }
  a.model=assemble(gltf,nav,a.ground,a.lights.material);
  a.dorm=createDormSystem(a,gltf,a.model.plates,nav,dormRooms,combine);
  a.ground.dormSystem=a.dorm;
  a.lights.addRoom(a.dorm.group);
  a.avatar.connectLight(a.lights.uniforms);
  a.lights.uniforms.cloudsMap={value:cloudsTexture(a.renderer,a.lights.uniforms)};
  const treeShade=horizon(a.scene,a.lights.uniforms,nav,a.model,a.lights.material);
  if(a.district) a.district.shade.value=treeShade;
  a.lights.setEnv(skyEnvironment(a.renderer,a.lights.uniforms,nav));
  a.shower=rainfall(a.camera,a.lights.uniforms);
  if(details?.beds) a.garden=garden(details.beds,a.ground);
  a.flowers=lotusBeds(nav,a.ground,a.lights.uniforms.time);
  a.reflect=lakeSurface(a.model.lake,a.lights.uniforms,nav);
  a.player=new Walker(a.ground,0,41.05);
  a.player.interactive=true;
  a.reset=true;
  a.scene.add(a.model.campus,a.dorm.group,a.model.lake,a.avatar.model,a.shower.mesh,a.flowers.root);
  if(a.garden) a.scene.add(a.garden.root);
  a.fw=createFireworks(a);
  a.snow=createSnow(a);
  a.bball=createBasketball(a,gltf,notify);
  a.fp=createFPView(a,a.snow,a.fw);
  // 食堂白栅梯和庭梯从路线首点出发，面向第一段，和模型中的餐厅落点并列。
  const stairSpots=nav.routes.filter(r=>r.name.includes('梯经二层')).map(r=>{
    const [[x,z],[tx,tz]]=r.centerline;
    const y=a.ground.height(x,z,r.startY);
    return {name:r.name.split('经二层')[0]+'入口',position:[x,y,z],target:[tx,y+2.2,tz]};
  });
  a.guide=directory({...nav,teleports:nav.teleports.concat(stairSpots)},place);
  a.photo=createPhotoSystem({
    tour:a,hud,icon,notify,unlock,baseFov,
    openClock,weather,
    closeWheel:()=>closeWheel(false)
  });
  a.multiplayer=createMultiplayer(a,enterSolo,notify,unlock,returnHome);
  a.fw.network=a.multiplayer; a.snow.network=a.multiplayer; a.bball.network=a.multiplayer;
  initWheel();
  progress(99,'初始化场景 · 编译着色器');
  await new Promise(requestAnimationFrame);
  // 镜面与主场景现在共享线性离屏着色器，只预编译一套。
  const target=new T.WebGLRenderTarget(1,1,{type:T.HalfFloatType});
  a.renderer.setRenderTarget(target);
  const shaders=a.renderer.extensions.has('KHR_parallel_shader_compile')
    ? a.renderer.compileAsync(a.scene,a.camera) : a.renderer.compile(a.scene,a.camera);
  a.renderer.setRenderTarget(null);
  a.ground.warmSolids();
  await shaders;
  progress(99,'初始化场景 · 绘制首帧');
  await new Promise(requestAnimationFrame);
  // 部分驱动到首次绘制才完成链接。以出生点预绘一个像素，同时上传首屏几何。
  a.camera.position.set(a.player.x,a.player.y+a.player.eyeHeight,a.player.z+a.distance);
  a.avatar.model.position.set(a.player.x,a.player.y,a.player.z);
  a.model.update(a.camera.position);
  a.dorm?.update(a.camera.position,a.player,0.016,a.lights.uniforms.lampGlow.value);
  a.avatar.updateLight(a.renderer,a.player);
  a.renderer.setRenderTarget(target);
  a.renderer.render(a.scene,a.camera);
  a.renderer.setRenderTarget(null);
  target.dispose();
  await new Promise(requestAnimationFrame);
  bindControls();mode();frame(performance.now());
}
if(location.protocol!=='file:')start().catch(err=>{
  console.error(err);
  progress(null,'初始化失败，请检查 WebGL 2 和资源文件',undefined,true);
  const retry=$('#readyRetry');retry.hidden=false;retry.onclick=()=>location.reload();
});

for(const b of document.querySelectorAll('[data-exit]'))b.addEventListener('click',()=>{if(confirm('返回校园主菜单？')){if(tour.multiplayer?.inRoom)tour.multiplayer.exit();else returnHome();}});
