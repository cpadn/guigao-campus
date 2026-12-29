import * as T from 'three';
import {formatClock} from './light.js';
import {createCinema} from './cinema.js';

const photoTime=item=>Number.isFinite(item.hour)?formatClock(item.hour+1e-10):(item.dusk?'晚霞':'晴昼');

const DB_NAME='guigao_campus_album_v1';
const STORE='photos';

export const PHOTO_FILTERS=[
  {id:'none',name:'原片',css:'none',tint:null},
  {id:'fresh',name:'日系清新',css:'brightness(1.06) contrast(0.95) saturate(1.14) hue-rotate(-4deg)',tint:'rgba(170,224,255,0.08)'},
  {id:'film',name:'胶片复古',css:'contrast(1.08) saturate(0.90) sepia(0.18) brightness(0.99)',tint:'rgba(245,204,142,0.09)'},
  {id:'golden',name:'黄金晚霞',css:'contrast(1.06) saturate(1.24) sepia(0.14) brightness(1.03)',tint:'rgba(255,156,92,0.10)'},
  {id:'cinema',name:'青橙电影',css:'contrast(1.14) saturate(1.12) hue-rotate(-6deg)',tint:'rgba(42,126,158,0.10)'},
  {id:'mono',name:'黑白纪实',css:'grayscale(1) contrast(1.18) brightness(1.02)',tint:null}
];

function openAlbumDB() {
  return new Promise((resolve,reject)=>{
    if(typeof indexedDB==='undefined') {reject(new Error('IndexedDB unavailable'));return;}
    const req=indexedDB.open(DB_NAME,1);
    req.onupgradeneeded=()=>{
      const db=req.result;
      if(!db.objectStoreNames.contains(STORE)) {
        const st=db.createObjectStore(STORE,{keyPath:'id'});
        st.createIndex('createdAt','createdAt');
      }
    };
    req.onsuccess=()=>resolve(req.result);
    req.onerror=()=>reject(req.error);
  });
}

async function dbGetAll() {
  try {
    const db=await openAlbumDB();
    return await new Promise((resolve,reject)=>{
      const tx=db.transaction(STORE,'readonly');
      const req=tx.objectStore(STORE).getAll();
      req.onsuccess=()=>resolve((req.result||[]).sort((a,b)=>b.createdAt-a.createdAt));
      req.onerror=()=>reject(req.error);
    });
  } catch {
    try {
      const raw=localStorage.getItem('guigao_album_fallback');
      return raw?JSON.parse(raw):[];
    } catch {return [];}
  }
}

async function dbPut(item) {
  try {
    const db=await openAlbumDB();
    await new Promise((resolve,reject)=>{
      const tx=db.transaction(STORE,'readwrite');
      tx.objectStore(STORE).put(item);
      tx.oncomplete=()=>resolve();
      tx.onerror=()=>reject(tx.error);
    });
  } catch {
    try {
      const list=await dbGetAll();
      const idx=list.findIndex(x=>x.id===item.id);
      if(idx>=0) list[idx]=item; else list.unshift(item);
      localStorage.setItem('guigao_album_fallback',JSON.stringify(list.slice(0,12)));
    } catch {}
  }
}

async function dbDelete(id) {
  try {
    const db=await openAlbumDB();
    await new Promise((resolve,reject)=>{
      const tx=db.transaction(STORE,'readwrite');
      tx.objectStore(STORE).delete(id);
      tx.oncomplete=()=>resolve();
      tx.onerror=()=>reject(tx.error);
    });
  } catch {
    try {
      const list=(await dbGetAll()).filter(x=>x.id!==id);
      localStorage.setItem('guigao_album_fallback',JSON.stringify(list));
    } catch {}
  }
}

// 零外联 Web Audio 拟真快门声
function playShutterSound() {
  try {
    const Ctx=window.AudioContext||window.webkitAudioContext;
    if(!Ctx) return;
    const ctx=playShutterSound.ctx||(playShutterSound.ctx=new Ctx());
    if(ctx.state==='suspended') ctx.resume().catch(()=>{});
    const now=ctx.currentTime;
    const dur=0.055;
    const buf=ctx.createBuffer(1,Math.floor(ctx.sampleRate*dur),ctx.sampleRate);
    const ch=buf.getChannelData(0);
    for(let i=0;i<ch.length;i++) {
      const env=Math.exp(-i/(ctx.sampleRate*0.012));
      ch[i]=(Math.random()*2-1)*env*0.42;
    }
    const src=ctx.createBufferSource();
    src.buffer=buf;
    const filt=ctx.createBiquadFilter();
    filt.type='bandpass';
    filt.frequency.setValueAtTime(1900,now);
    filt.Q.setValueAtTime(1.1,now);
    const gain=ctx.createGain();
    gain.gain.setValueAtTime(0.55,now);
    gain.gain.exponentialRampToValueAtTime(0.001,now+dur);
    src.connect(filt).connect(gain).connect(ctx.destination);
    src.start(now);

    const osc=ctx.createOscillator();
    const g2=ctx.createGain();
    osc.type='triangle';
    osc.frequency.setValueAtTime(240,now+0.018);
    osc.frequency.exponentialRampToValueAtTime(95,now+0.068);
    g2.gain.setValueAtTime(0.16,now+0.018);
    g2.gain.exponentialRampToValueAtTime(0.001,now+0.072);
    osc.connect(g2).connect(ctx.destination);
    osc.start(now+0.018);
    osc.stop(now+0.075);
  } catch {}
}

function formatDate(ts, forFile=false) {
  const d=new Date(ts);
  const pad=n=>String(n).padStart(2,'0');
  const Y=d.getFullYear(), M=pad(d.getMonth()+1), D=pad(d.getDate());
  const h=pad(d.getHours()), m=pad(d.getMinutes()), s=pad(d.getSeconds());
  return forFile ? `${Y}${M}${D}_${h}${m}${s}` : `${Y}.${M}.${D} ${h}:${m}`;
}

export function createPhotoSystem(ctx) {
  const $=s=>document.querySelector(s);
  const overlay=$('#photoMode');
  const albumScreen=$('#albumScreen');
  const lightbox=$('#photoLightbox');
  const flashEl=$('#photoFlash');
  const gridEl=$('#photoGridOverlay');
  const vigEl=$('#photoVignetteOverlay');
  const toastEl=$('#photoShotToast');
  const sceneCanvas=$('#scene');
  const panel=$('#cameraSettings');
  const settings=$('#photoSettings');
  const restore=$('#photoRestore');
  const stopButton=$('#stopFilm');
  let hideTimer,shutter;

  const state={
    active:false,
    immersive:false,
    albumOpen:false,
    albumFromMenu:false,
    albumFromPhoto:false,
    photos:[],
    lightboxId:null,
    filterOnlyFav:false,
    // 自由拍照机位参数
    pos:new T.Vector3(),
    anchor:new T.Vector3(),
    yaw:0,
    pitch:0,
    roll:0,
    fov:48,
    filterId:'none',
    vignette:0.22,
    exposure:0,
    showGrid:true,
    showStamp:true,
    hideAvatar:false,
    savedAvatarVis:true,
    savedFov:50,
    savedRoll:0,
    dragging:false,
    lastX:0,
    lastY:0
  };

  function getFilter() {
    return PHOTO_FILTERS.find(f=>f.id===state.filterId)||PHOTO_FILTERS[0];
  }

  function filterCSS(f) {
    const exposure=state.exposure?`brightness(${(1+state.exposure*.35).toFixed(3)})`:'';
    return [f.css==='none'?'':f.css,exposure].join(' ').trim()||'none';
  }

  function applyVisualPreview() {
    if(!state.active) {
      sceneCanvas.style.filter='';
      if(vigEl) vigEl.style.opacity='0';
      return;
    }
    const f=getFilter();
    sceneCanvas.style.filter=filterCSS(f);
    if(vigEl) {
      vigEl.style.opacity='1';
      vigEl.style.background=`radial-gradient(circle, transparent 30vmin, rgba(4,8,14,${.76*state.vignette}) 112%) ${f.tint||'transparent'}`;
    }
    if(gridEl) gridEl.hidden=!state.showGrid;
  }

  function updateCountBadges() {
    const n=state.photos.length;
    for(const sel of ['#albumCount','#photoAlbumCount','#menuAlbumCount']) {
      const el=$(sel);
      if(!el) continue;
      el.textContent=n>0?String(n):'';
      el.hidden=n===0;
    }
  }

  function syncControlsUI() {
    const fovEl=$('#photoFov'), fovVal=$('#photoFovVal');
    if(fovEl) fovEl.value=String(Math.round(state.fov));
    if(fovVal) fovVal.textContent=Math.round(state.fov)+'°';
    const rollEl=$('#photoRoll'), rollVal=$('#photoRollVal');
    if(rollEl) rollEl.value=String(Math.round(state.roll));
    if(rollVal) rollVal.textContent=Math.round(state.roll)+'°';
    const vigInput=$('#photoVignette'), vigVal=$('#photoVignetteVal');
    if(vigInput) vigInput.value=String(Math.round(state.vignette*100));
    if(vigVal) vigVal.textContent=Math.round(state.vignette*100)+'%';
    const expInput=$('#photoExposure'), expVal=$('#photoExposureVal');
    if(expInput) expInput.value=String(Math.round(state.exposure*100));
    if(expVal) expVal.textContent=(state.exposure>=0?'+':'')+Math.round(state.exposure*100)+'%';

    $('#photoGridBtn')?.classList.toggle('active',state.showGrid);
    $('#photoStampBtn')?.classList.toggle('active',state.showStamp);
    $('#photoHideCharBtn')?.classList.toggle('active',state.hideAvatar);

    for(const btn of document.querySelectorAll('#photoFilters .photoFilterBtn')) {
      btn.classList.toggle('active',btn.dataset.filter===state.filterId);
    }
    const loc=$('#area')?.textContent||'贵港市高级中学';
    const locEl=$('#photoLocLabel');
    if(locEl) locEl.textContent=loc;
    applyVisualPreview();
  }

  function setPanel(open) {
    panel.hidden=!open;
    settings.setAttribute('aria-expanded',open);
  }

  function updateSky() {
    const mode=ctx.tour.weatherMode ?? (ctx.tour.snow.enabled?2:0);
    const icons=['sun','rain','snow'], labels=['晴朗','细雨','大雪'];
    $('#photoWeather span').innerHTML=ctx.icon(icons[mode]);
    $('#photoSky').textContent=labels[mode];
    $('#photoWeather').setAttribute('aria-pressed',mode>0);
  }

  function toggleSky() {
    ctx.weather();
    updateSky();
  }

  function revealButton() {
    if(!state.active || state.albumOpen || (!state.immersive && !cinema.busy)) return;
    const button=cinema.busy?stopButton:restore;
    clearTimeout(hideTimer);
    button.classList.add('reveal');
    hideTimer=setTimeout(()=>button.classList.remove('reveal'),1800);
  }

  function updateViewfinder() {
    const playing=cinema.busy;
    const clean=state.immersive || playing;
    clearTimeout(hideTimer);
    restore.hidden=!state.immersive;
    stopButton.hidden=!playing;
    for(const btn of [restore,stopButton]) btn.classList.remove('reveal');
    overlay.classList.toggle('playing',playing);
    $('#photoChrome').inert=clean;
    if(clean) {
      toastEl.classList.remove('show');
      sceneCanvas.focus({preventScroll:true});
    }
    if(state.immersive) revealButton();
  }

  function toggleImmersion() {
    state.immersive=!state.immersive;
    updateViewfinder();
  }

  function enterPhotoMode() {
    if(state.active || ctx.tour.inMenu || ctx.tour.wardrobeOpen) return;
    if(state.albumOpen) closeAlbum();
    ctx.unlock();
    ctx.closeWheel?.();
    if(document.querySelector('dialog[open]')) document.querySelector('dialog[open]').close();

    state.active=true;
    state.savedFov=ctx.tour.camera.fov;
    state.savedAvatarVis=ctx.tour.avatar.model.visible;
    state.hideAvatar=ctx.tour.first || !state.savedAvatarVis;
    state.roll=0;
    state.fov=T.MathUtils.clamp(ctx.tour.camera.fov,24,85);

    // 漫游时围绕角色构图，鸟瞰时以当前机位为中心，避免首次移镜跳回地面。
    const cam=ctx.tour.camera;
    state.pos.copy(cam.position);
    const p=ctx.tour.player;
    if(ctx.tour.flying) state.anchor.copy(cam.position);
    else state.anchor.set(p.x,p.viewY+1.45,p.z);
    const eul=new T.Euler().setFromQuaternion(cam.quaternion,'YXZ');
    state.pitch=T.MathUtils.clamp(eul.x,-1.45,1.45);
    state.yaw=-eul.y;

    state.savedHudHidden=ctx.hud.hidden;
    ctx.hud.hidden=true;
    overlay.hidden=false;
    setPanel(innerWidth>960);
    setTab(false);
    updateSky();
    syncControlsUI();
    ctx.tour.avatar.model.visible=!state.hideAvatar;
    ctx.notify('已进入拍照模式 · 拖动调整角度 · WASD/QE 移动构图 · 空格快门',3200);
  }

  function exitPhotoMode() {
    if(!state.active) return;
    if(cinema.busy) cinema.stop();
    if(state.immersive) toggleImmersion();
    cinema.clear();
    shutter?.();
    shutter=null;
    toastEl.classList.remove('show');
    ctx.unlock();
    state.dragging=false;
    state.active=false;
    overlay.hidden=true;
    sceneCanvas.style.filter='';
    if(vigEl) vigEl.style.opacity='0';
    ctx.tour.camera.fov=state.savedFov||ctx.baseFov();
    ctx.tour.camera.updateProjectionMatrix();
    ctx.tour.avatar.model.visible=state.savedAvatarVis;
    ctx.hud.hidden=state.savedHudHidden;
    ctx.tour.reset=true;
    sceneCanvas.focus({preventScroll:true});
  }

  function tickPhotoCamera(dt, keys) {
    if(!state.active) return;
    cinema.updateGuides(dt,!!shutter);
    const cam=ctx.tour.camera;
    if(cinema.busy) return applyCamera(cam,cinema.sample());
    const fKey=Number(keys.has('KeyW'))-Number(keys.has('KeyS'));
    const rKey=Number(keys.has('KeyD'))-Number(keys.has('KeyA'));
    const uKey=Number(keys.has('KeyE'))-Number(keys.has('KeyQ'));
    const fast=(keys.has('ShiftLeft')||keys.has('ShiftRight'))?8.5:3.8;
    const yawStep=(Number(keys.has('ArrowRight'))-Number(keys.has('ArrowLeft')))*dt*1.6;
    const pitchStep=(Number(keys.has('ArrowUp'))-Number(keys.has('ArrowDown')))*dt*1.3;
    if(yawStep||pitchStep) {
      state.yaw+=yawStep;
      state.pitch=T.MathUtils.clamp(state.pitch+pitchStep,-1.45,1.45);
    }

    if(fKey||rKey||uKey) {
      const sy=Math.sin(state.yaw), cy=Math.cos(state.yaw);
      const cp=Math.cos(state.pitch), sp=Math.sin(state.pitch);
      const move=new T.Vector3(
        (sy*cp*fKey + cy*rKey),
        (sp*fKey + uKey),
        (-cy*cp*fKey + sy*rKey)
      );
      if(move.lengthSq()>1e-6) {
        move.normalize().multiplyScalar(fast*dt);
        const want=state.pos.clone().add(move);
        // 限制自由拍照镜头在主角周围 22m 内，便于构图且不飞出场景
        const maxDist=ctx.tour.flying?120:22;
        if(want.distanceTo(state.anchor)>maxDist) {
          want.sub(state.anchor).setLength(maxDist).add(state.anchor);
        }
        state.pos.copy(ctx.tour.ground.slideCamera(state.pos,want));
      }
    }

    applyCamera(cam,state);
  }

  function applyCamera(cam,view) {
    cam.position.copy(view.pos);
    cam.rotation.set(view.pitch,-view.yaw,T.MathUtils.degToRad(view.roll),'YXZ');
    if(cam.fov!==view.fov) {
      cam.fov=view.fov;
      cam.updateProjectionMatrix();
    }
    cam.updateMatrixWorld();
    ctx.tour.avatar.model.visible=!state.hideAvatar && cam.position.distanceTo(state.anchor)>.68;
  }

  function composeFrame(g) {
    const {width:w,height:h}=g.canvas;
    const {camera,hour}=ctx.tour;
    const f=getFilter();
    g.filter=filterCSS(f);
    g.drawImage(sceneCanvas,0,0,w,h);
    g.filter='none';

    if(f.tint) {
      g.fillStyle=f.tint;
      g.fillRect(0,0,w,h);
    }
    if(state.vignette>0) {
      const grad=g.createRadialGradient(w*.5,h*.5,Math.min(w,h)*.30,w*.5,h*.5,Math.hypot(w,h)*.56);
      grad.addColorStop(0,'rgba(0,0,0,0)');
      grad.addColorStop(1,`rgba(4,8,14,${(.76*state.vignette).toFixed(3)})`);
      g.fillStyle=grad;
      g.fillRect(0,0,w,h);
    }

    const now=Date.now();
    const location=$('#area')?.textContent||'南门广场';
    if(state.showStamp) {
      const pad=Math.round(Math.max(22,w*.022));
      const titleSize=Math.round(Math.max(18,w*.018));
      const subSize=Math.round(Math.max(12,w*.011));
      g.save();
      g.textAlign='right';
      g.textBaseline='bottom';
      g.shadowColor='rgba(0,0,0,0.68)';
      g.shadowBlur=10;
      g.fillStyle='rgba(255,255,255,0.94)';
      g.font=`700 ${titleSize}px "STZhongsong","Songti SC","Microsoft YaHei UI",serif`;
      g.fillText(`贵港市高级中学 · ${location}`,w-pad,h-pad-subSize-6);
      g.fillStyle='rgba(225,243,168,0.92)';
      g.font=`600 ${subSize}px "Microsoft YaHei UI","Segoe UI",sans-serif`;
      g.fillText(`${formatDate(now)}  ·  校园 ${formatClock(hour+1e-10)}  ·  ${Math.round(camera.fov)}°  ·  ${f.name}`,w-pad,h-pad);
      g.restore();
    }
    return {now,location,f,hour};
  }

  function capturePhoto() {
    if(!state.active || cinema.busy || shutter) return;
    playShutterSound();
    if(!state.immersive) {
      flashEl.classList.remove('pop');
      void flashEl.offsetWidth;
      flashEl.classList.add('pop');
    }
    // 等待主循环提交隐藏轨迹后的完整帧，湖面反射与镜头也同步更新。
    return new Promise(resolve=>{shutter=resolve;});
  }

  function afterFrame() {
    if(shutter) {
      shutter(savePhoto());
      shutter=null;
    }
    cinema.afterFrame();
  }

  async function savePhoto() {
    const w=sceneCanvas.width, h=sceneCanvas.height;
    const out=document.createElement('canvas');
    out.width=w; out.height=h;
    const {now,location,f,hour}=composeFrame(out.getContext('2d'));
    const dataUrl=out.toDataURL('image/jpeg',0.92);
    // 生成轻量缩略图用于相册列表极速渲染
    const tw=420, th=Math.max(200,Math.round(tw*h/w));
    const tc=document.createElement('canvas');
    tc.width=tw; tc.height=th;
    tc.getContext('2d').drawImage(out,0,0,tw,th);
    const thumbUrl=tc.toDataURL('image/jpeg',0.82);

    const item={
      id:'p_'+now+'_'+Math.random().toString(36).slice(2,7),
      createdAt:now,
      location,
      filterName:f.name,
      fov:Math.round(state.fov),
      hour,
      caption:'',
      favorite:false,
      width:w,
      height:h,
      dataUrl,
      thumbUrl
    };
    state.photos.unshift(item);
    await dbPut(item);
    updateCountBadges();

    if(state.active && !state.immersive && !cinema.busy) {
      const img=toastEl.querySelector('img');
      if(img) img.src=thumbUrl;
      const meta=toastEl.querySelector('.shotToastSub');
      if(meta) meta.textContent=`${location} · 点击打开相册`;
      toastEl.hidden=false;
      toastEl.classList.add('show');
      clearTimeout(capturePhoto.timer);
      capturePhoto.timer=setTimeout(()=>toastEl.classList.remove('show'),3600);
    }
    return item;
  }

  function downloadPhoto(item) {
    if(!item) return;
    const a=document.createElement('a');
    a.href=item.dataUrl;
    a.download=`贵高校园_${item.location}_${formatDate(item.createdAt,true)}.jpg`;
    document.body.appendChild(a);
    a.click();
    a.remove();
  }

  function renderAlbumGrid() {
    const grid=$('#albumGrid');
    const empty=$('#albumEmpty');
    const summary=$('#albumSummary');
    if(!grid) return;
    const list=state.filterOnlyFav?state.photos.filter(p=>p.favorite):state.photos;
    if(summary) summary.textContent=`共 ${state.photos.length} 张贵高记忆`+(state.filterOnlyFav?` · 收藏 ${list.length} 张`:'');
    $('#albumTabAll')?.classList.toggle('active',!state.filterOnlyFav);
    $('#albumTabFav')?.classList.toggle('active',state.filterOnlyFav);

    if(!list.length) {
      grid.innerHTML='';
      if(empty) {
        empty.hidden=false;
        const msg=empty.querySelector('p');
        if(msg) msg.textContent=state.filterOnlyFav?'还没有收藏的照片，在相册中点击星标即可收藏':'还没有定格任何校园瞬间，快去拍照模式记录贵高的美好生活吧！';
      }
      return;
    }
    if(empty) empty.hidden=true;
    grid.innerHTML='';
    for(const item of list) {
      const card=document.createElement('article');
      card.className='albumCard';
      card.innerHTML=`
        <button type="button" class="albumThumbBtn" aria-label="查看照片 ${item.location}">
          <img src="${item.thumbUrl||item.dataUrl}" alt="${item.location}" loading="lazy">
          <span class="albumFilterTag">${item.filterName||'原片'}</span>
        </button>
        <div class="albumCardMeta">
          <div class="albumCardInfo">
            <strong>${item.location}</strong>
            <span>${formatDate(item.createdAt)} · ${photoTime(item)}</span>
            ${item.caption?`<em>${item.caption.replace(/</g,'&lt;')}</em>`:''}
          </div>
          <div class="albumCardActions">
            <button type="button" class="albumIconBtn favBtn ${item.favorite?'active':''}" title="收藏"><span data-icon="star"></span></button>
            <button type="button" class="albumIconBtn dlBtn" title="保存到本地"><span data-icon="download"></span></button>
            <button type="button" class="albumIconBtn delBtn" title="删除"><span data-icon="trash"></span></button>
          </div>
        </div>`;
      for(const sp of card.querySelectorAll('[data-icon]')) sp.innerHTML=ctx.icon(sp.dataset.icon);
      card.querySelector('.albumThumbBtn').onclick=()=>openLightbox(item.id);
      card.querySelector('.favBtn').onclick=async e=>{
        e.stopPropagation();
        item.favorite=!item.favorite;
        await dbPut(item);
        renderAlbumGrid();
      };
      card.querySelector('.dlBtn').onclick=e=>{e.stopPropagation();downloadPhoto(item);};
      card.querySelector('.delBtn').onclick=async e=>{
        e.stopPropagation();
        state.photos=state.photos.filter(p=>p.id!==item.id);
        await dbDelete(item.id);
        updateCountBadges();
        renderAlbumGrid();
      };
      grid.appendChild(card);
    }
  }

  function openLightbox(id) {
    const item=state.photos.find(p=>p.id===id);
    if(!item || !lightbox) return;
    state.lightboxId=id;
    lightbox.hidden=false;
    $('#lightboxImg').src=item.dataUrl;
    $('#lightboxLoc').textContent=item.location;
    $('#lightboxMeta').textContent=`${formatDate(item.createdAt)} · ${item.filterName} · ${item.fov}° · ${photoTime(item)}`;
    const cap=$('#lightboxCaption');
    if(cap) cap.value=item.caption||'';
    $('#lightboxFavBtn')?.classList.toggle('active',!!item.favorite);
  }

  function closeLightbox() {
    if(!lightbox) return;
    lightbox.hidden=true;
    state.lightboxId=null;
  }

  function stepLightbox(delta) {
    if(!state.lightboxId) return;
    const list=state.filterOnlyFav?state.photos.filter(p=>p.favorite):state.photos;
    const i=list.findIndex(p=>p.id===state.lightboxId);
    if(i<0 || !list.length) return;
    openLightbox(list[(i+delta+list.length)%list.length].id);
  }

  function openAlbum({fromMenu=false,fromPhoto=false}={}) {
    if(ctx.tour.wardrobeOpen) ctx.tour.closeWardrobe?.(true);
    ctx.closeWheel?.();
    ctx.unlock();
    state.albumFromMenu=fromMenu;
    state.albumFromPhoto=fromPhoto;
    state.albumOpen=true;
    if(albumScreen) albumScreen.hidden=false;
    $('#albumBackText').textContent=fromMenu?'返回主菜单':(fromPhoto?'返回拍照模式':'返回校园');
    const goPhotoBtn=$('#albumStartPhoto');
    if(goPhotoBtn) goPhotoBtn.hidden=fromMenu;
    renderAlbumGrid();
  }

  function closeAlbum() {
    if(!state.albumOpen) return;
    closeLightbox();
    state.albumOpen=false;
    if(albumScreen) albumScreen.hidden=true;
    if(!state.albumFromMenu && !state.active) {
      sceneCanvas.focus({preventScroll:true});
    }
  }

  function initUI() {
    $('#photoTab').onclick=()=>setTab(false);
    $('#cinemaTab').onclick=()=>setTab(true);
    settings.onclick=()=>setPanel(panel.hidden);
    $('#photoImmerse').onclick=restore.onclick=toggleImmersion;
    $('#photoWeather').onclick=toggleSky;
    addEventListener('pointermove',revealButton);
    // 填充滤镜芯片
    const filterWrap=$('#photoFilters');
    if(filterWrap) {
      filterWrap.innerHTML='';
      for(const f of PHOTO_FILTERS) {
        const btn=document.createElement('button');
        btn.type='button';
        btn.className='photoFilterBtn';
        btn.dataset.filter=f.id;
        btn.textContent=f.name;
        btn.onclick=()=>{state.filterId=f.id;syncControlsUI();};
        filterWrap.appendChild(btn);
      }
    }

    // 拍照模式参数滑块
    $('#photoFov')?.addEventListener('input',e=>{state.fov=Number(e.target.value);syncControlsUI();});
    $('#photoRoll')?.addEventListener('input',e=>{state.roll=Number(e.target.value);syncControlsUI();});
    $('#photoVignette')?.addEventListener('input',e=>{state.vignette=Number(e.target.value)/100;syncControlsUI();});
    $('#photoExposure')?.addEventListener('input',e=>{state.exposure=Number(e.target.value)/100;syncControlsUI();});

    $('#photoGridBtn')?.addEventListener('click',()=>{state.showGrid=!state.showGrid;syncControlsUI();});
    $('#photoStampBtn')?.addEventListener('click',()=>{state.showStamp=!state.showStamp;syncControlsUI();});
    $('#photoHideCharBtn')?.addEventListener('click',()=>{state.hideAvatar=!state.hideAvatar;syncControlsUI();});
    $('#photoLightBtn')?.addEventListener('click',ctx.openClock);
    $('#photoResetBtn')?.addEventListener('click',()=>{
      state.roll=0;state.fov=48;state.filterId='none';state.vignette=.22;state.exposure=0;
      syncControlsUI();
    });
    $('#photoShutterBtn')?.addEventListener('click',()=>capturePhoto());
    $('#photoExitBtn')?.addEventListener('click',()=>exitPhotoMode());
    $('#photoOpenAlbumBtn')?.addEventListener('click',()=>openAlbum({fromPhoto:true}));
    toastEl?.addEventListener('click',()=>{toastEl.classList.remove('show');openAlbum({fromPhoto:true});});

    // 拍照画面拖动旋转与滚轮变焦
    sceneCanvas.addEventListener('pointerdown',e=>{
      if(!state.active || cinema.busy || e.button!==0) return;
      state.dragging=true;state.lastX=e.clientX;state.lastY=e.clientY;
      sceneCanvas.setPointerCapture(e.pointerId);
    });
    sceneCanvas.addEventListener('pointermove',e=>{
      if(!state.active || cinema.busy || !state.dragging) return;
      const dx=e.clientX-state.lastX, dy=e.clientY-state.lastY;
      state.lastX=e.clientX; state.lastY=e.clientY;
      state.yaw+=dx*.0028;
      state.pitch=T.MathUtils.clamp(state.pitch-dy*.0028,-1.45,1.45);
    });
    const endDrag=()=>{state.dragging=false;};
    sceneCanvas.addEventListener('pointerup',endDrag);
    sceneCanvas.addEventListener('pointercancel',endDrag);
    sceneCanvas.addEventListener('wheel',e=>{
      if(!state.active || cinema.busy) return;
      e.preventDefault();
      state.fov=T.MathUtils.clamp(state.fov+Math.sign(e.deltaY)*2.5,24,85);
      syncControlsUI();
    },{passive:false});

    // 相册事件
    $('#albumBackBtn')?.addEventListener('click',()=>closeAlbum());
    $('#albumTabAll')?.addEventListener('click',()=>{state.filterOnlyFav=false;renderAlbumGrid();});
    $('#albumTabFav')?.addEventListener('click',()=>{state.filterOnlyFav=true;renderAlbumGrid();});
    $('#albumStartPhoto')?.addEventListener('click',()=>{closeAlbum();enterPhotoMode();});
    $('#albumEmptyPhotoBtn')?.addEventListener('click',()=>{
      const wasMenu=state.albumFromMenu;
      closeAlbum();
      if(wasMenu) ctx.tour.enterSolo?.();
      else enterPhotoMode();
    });

    // 灯箱事件
    $('#lightboxClose')?.addEventListener('click',()=>closeLightbox());
    $('#lightboxPrev')?.addEventListener('click',()=>stepLightbox(-1));
    $('#lightboxNext')?.addEventListener('click',()=>stepLightbox(1));
    $('#lightboxDownload')?.addEventListener('click',()=>{
      const item=state.photos.find(p=>p.id===state.lightboxId);
      downloadPhoto(item);
    });
    $('#lightboxFavBtn')?.addEventListener('click',async()=>{
      const item=state.photos.find(p=>p.id===state.lightboxId);
      if(!item) return;
      item.favorite=!item.favorite;
      await dbPut(item);
      $('#lightboxFavBtn')?.classList.toggle('active',item.favorite);
      renderAlbumGrid();
    });
    $('#lightboxDelete')?.addEventListener('click',async()=>{
      const id=state.lightboxId;
      if(!id) return;
      state.photos=state.photos.filter(p=>p.id!==id);
      await dbDelete(id);
      closeLightbox();
      updateCountBadges();
      renderAlbumGrid();
    });
    $('#lightboxCaption')?.addEventListener('change',async e=>{
      const item=state.photos.find(p=>p.id===state.lightboxId);
      if(!item) return;
      item.caption=e.target.value.trim().slice(0,80);
      await dbPut(item);
      renderAlbumGrid();
    });
    lightbox?.addEventListener('click',e=>{if(e.target===lightbox) closeLightbox();});

    // 键盘事件处理（拍照快门 / 退出 / 灯箱翻页）
    addEventListener('keydown',e=>{
      if(e.isComposing || e.metaKey || document.querySelector('dialog[open]')) return;
      if(state.albumOpen) {
        if(e.target.tagName==='INPUT' && e.code!=='Escape') return;
        if(e.code==='Escape') {
          e.preventDefault();
          if(state.lightboxId) closeLightbox();
          else closeAlbum();
        } else if(state.lightboxId && e.code==='ArrowLeft') {e.preventDefault();stepLightbox(-1);}
        else if(state.lightboxId && e.code==='ArrowRight') {e.preventDefault();stepLightbox(1);}
        else if(e.code==='KeyK' && !e.repeat && !state.lightboxId) {e.preventDefault();closeAlbum();}
        return;
      }
      if(state.active) {
        if(cinema.busy) {
          e.preventDefault();
          if(e.code==='Escape' && !e.repeat) cinema.stop();
          return;
        }
        const action=photoKeys[e.code];
        if(action) {
          e.preventDefault();
          if(!e.repeat) action();
        }
      }
    });

    // 加载本地持久化相册
    dbGetAll().then(list=>{
      state.photos=list;
      updateCountBadges();
    });
  }

  function setTab(film) {
    panel.scrollTop=0;
    $('#photoTools').hidden=film;
    $('#cinemaTools').hidden=!film;
    for(const [tab,on] of [[$('#photoTab'),!film],[$('#cinemaTab'),film]]) {
      tab.classList.toggle('active',on);
      tab.setAttribute('aria-pressed',on);
    }
  }

  const cinema=createCinema(ctx,state,composeFrame,syncControlsUI,updateViewfinder);
  const photoKeys={
    Escape:exitPhotoMode,KeyP:exitPhotoMode,Space:capturePhoto,
    KeyK:()=>openAlbum({fromPhoto:true}),KeyT:ctx.openClock,
    KeyH:toggleImmersion,KeyN:toggleSky,
    KeyM:()=>{setTab(true);cinema.addPoint();}
  };
  initUI();
  return {
    get active(){return state.active;},
    get albumOpen(){return state.albumOpen;},
    get photos(){return state.photos;},
    enter:enterPhotoMode,
    exit:exitPhotoMode,
    capture:capturePhoto,
    openAlbum,
    closeAlbum,
    afterFrame,
    tickCamera:tickPhotoCamera
  };
}
