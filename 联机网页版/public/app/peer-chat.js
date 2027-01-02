import * as T from 'three';
const DIST=25, HEIGHT=3.2, LIFE=6200, MAX=80;
const valid=s=>typeof s==='string'&&s.trim()&&Array.from(s.trim()).length<=MAX&&!/[\u0000-\u001f\u007f-\u009f]/u.test(s);
function bubble(text){
  const canvas=document.createElement('canvas'),c=canvas.getContext('2d');
  canvas.width=640;canvas.height=256;
  const pad=27,inside=canvas.width-pad*2-24,lines=[];
  c.font='600 38px "Microsoft YaHei UI",sans-serif';
  let line='';
  for(const char of Array.from(text)){
    if(line&&c.measureText(line+char).width>inside){lines.push(line);line=char}else line+=char;
  }
  if(line)lines.push(line);
  const n=lines.length,font=38,step=font+8; canvas.height=n*step+54;
  c.font='600 '+font+'px "Microsoft YaHei UI",sans-serif';
  const h=n*step+34,top=Math.max(8,canvas.height-20-h),w=Math.min(620,Math.max(130,...lines.map(v=>c.measureText(v).width+pad*2))),left=(640-w)/2;
  c.fillStyle='rgba(255,254,245,.97)';c.strokeStyle='rgba(32,55,55,.65)';c.lineWidth=3.2;
  c.beginPath();c.roundRect(left,top,w,h,24);c.fill();c.stroke();
  c.beginPath();c.moveTo(306,top+h-1);c.lineTo(320,top+h+14);c.lineTo(334,top+h-1);c.closePath();c.fill();
  c.fillStyle='#1c393b';c.textAlign='center';c.textBaseline='middle';
  lines.forEach((v,i)=>c.fillText(v,320,top+17+step*(i+.5),w-pad*2));
  const tex=new T.CanvasTexture(canvas);tex.colorSpace=T.SRGBColorSpace;
  const mat=new T.SpriteMaterial({map:tex,transparent:true,depthWrite:false,depthTest:true,toneMapped:false});
  const sprite=new T.Sprite(mat);sprite.name='peer-chat-bubble';sprite.center.set(.5,0);sprite.scale.set(1.72,1.72*canvas.height/canvas.width,1);sprite.position.y=2.25;sprite.renderOrder=40;
  return {sprite,tex,mat};
}
const GLOBAL_LIFE=30000,MAX_GLOBAL=8;
export function createPeerChat({tour,notify,unlockInput,remotes,getId,isConnected,send}){
  const bubbles=new Map(),hud=document.querySelector('#hud');
  const composer=document.createElement('section');composer.className='peerComposer';composer.hidden=true;
  composer.setAttribute('aria-label','联机聊天');
  composer.innerHTML='<button type="button" class="peerIdle" aria-keyshortcuts="Enter"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4.5 5h15A2.5 2.5 0 0 1 22 7.5v8A2.5 2.5 0 0 1 19.5 18H10l-4 3v-3H4.5A2.5 2.5 0 0 1 2 15.5v-8A2.5 2.5 0 0 1 4.5 5Z" fill="none" stroke="currentColor" stroke-width="1.55"/><path d="M7 11h10M7 14h6" stroke="currentColor" stroke-width="1.55" stroke-linecap="round"/></svg><span>按 Enter 进行聊天</span><kbd>↵</kbd></button><form class="peerActive" hidden><div class="peerInputRow"><button type="button" class="peerChannel" aria-label="切换聊天频道">附近</button><input type="text" name="message" placeholder="说点什么吧…" maxlength="80" autocomplete="off" aria-label="聊天内容"><button type="submit" class="peerSend" aria-label="发送消息" title="Enter 发送"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m4 11 16-7-7 16-2.9-6.1L4 11Z M10.1 13.9l5.9-5.9" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linejoin="round" stroke-linecap="round"/></svg></button></div><div class="peerComposerHint"><span><kbd>Tab</kbd> 切换公屏 / 附近</span><span class="peerScope">25 米范围</span><span><kbd>Esc</kbd> 取消</span></div></form>';
  hud.append(composer);
  const feed=document.createElement('aside');feed.className='peerGlobalFeed';feed.hidden=true;feed.setAttribute('aria-label','全图公屏聊天');
  feed.innerHTML='<header><span class="peerFeedDot"></span>公屏</header><div class="peerFeedList" role="log" aria-live="polite"></div>';
  (hud.querySelector("#radarWrap")||hud).append(feed);const feedList=feed.querySelector('.peerFeedList'),idle=composer.querySelector('.peerIdle'),form=composer.querySelector('form'),input=form.elements.message,channelButton=composer.querySelector('.peerChannel'),scope=composer.querySelector('.peerScope');
  let active=false,online=false,lastSent=-1e6,channel='nearby';
  const messages=[];
  function updateChannel(){
    const global=channel==='global';channelButton.textContent=global?'公屏':'附近';channelButton.dataset.channel=channel;scope.textContent=global?'全图可见':'25 米范围';input.placeholder=global?'向所有在线玩家发言…':'对附近的玩家说…';
  }
  updateChannel();
  function switchChannel(){channel=channel==='global'?'nearby':'global';updateChannel();input.focus();}
  function open(){
    if(!isConnected()||tour.inMenu||tour.wardrobeOpen||tour.wheelOpen||tour.photo?.active||tour.photo?.albumOpen||document.querySelector('dialog[open]'))return;
    channel='nearby';updateChannel();unlockInput?.();active=true;tour.chatTyping=true;idle.hidden=true;form.hidden=false;composer.classList.add('active');input.focus({preventScroll:true});
  }
  function close({clear=false}={}){if(clear)input.value='';active=false;tour.chatTyping=false;form.hidden=true;idle.hidden=false;composer.classList.remove('active');if(document.activeElement===input)input.blur();}
  idle.onclick=open;channelButton.onclick=switchChannel;
  form.addEventListener('submit',e=>{
    e.preventDefault();if(!isConnected())return close({clear:true});if(!valid(input.value)){input.focus();return;}
    if(performance.now()-lastSent<1200){notify('请稍等再发言');return;}
    lastSent=performance.now();send(input.value.trim(),channel);close({clear:true});
  });
  window.addEventListener('keydown',e=>{
    if(active){
      if(e.isComposing)return;
      if(e.key==='Tab'){e.preventDefault();e.stopImmediatePropagation();switchChannel();return;}
      if(e.key==='Escape'){e.preventDefault();e.stopImmediatePropagation();close();return;}
      if(e.target===input){
        if(e.key==='Enter'){e.preventDefault();e.stopImmediatePropagation();form.requestSubmit();return;}
        // Keep input editing keys from reaching game shortcuts; do not prevent browser editing.
        e.stopPropagation();return;
      }
      if(e.key==='Enter'){e.preventDefault();e.stopImmediatePropagation();input.focus();return;}
      return;
    }
    if(e.key==='Enter'&&!e.repeat&&!e.isComposing&&!e.ctrlKey&&!e.altKey&&!e.metaKey&&!e.target?.matches?.('input,textarea,select,[contenteditable]')&&isConnected()&&!document.querySelector('dialog[open]')&&!tour.inMenu&&!tour.wardrobeOpen&&!tour.wheelOpen&&!tour.photo?.active&&!tour.photo?.albumOpen){e.preventDefault();e.stopImmediatePropagation();open();}
  },true);
  function remove(id){const b=bubbles.get(id);if(!b)return;b.sprite.removeFromParent();b.tex.dispose();b.mat.dispose();bubbles.delete(id)}
  function addGlobal(m){
    const row=document.createElement('div');row.className='peerFeedRow';
    const name=document.createElement('b'),txt=document.createElement('span');
    name.textContent=m.id===getId()?'我':String(m.name||remotes.get(m.id)?.state?.name||'玩家').slice(0,16);
    txt.textContent=m.text.trim();row.append(name,txt);feedList.append(row);messages.push({row,until:performance.now()+GLOBAL_LIFE});
    while(messages.length>MAX_GLOBAL)messages.shift().row.remove();
    feed.hidden=!online;
  }
  function receive(m){
    if(!valid(m.text)||typeof m.id!=='string')return;
    if(m.channel==='global'){addGlobal(m);return;}
    const self=m.id===getId(),remote=remotes.get(m.id);if(!self&&!remote)return;
    remove(m.id);const b=bubble(m.text.trim());b.until=performance.now()+LIFE;b.self=self;bubbles.set(m.id,b);
    if(self){tour.scene.add(b.sprite);notify('已发言',1000);}else remote.g.add(b.sprite);
    tick(performance.now());
  }
  function tick(t){
    if(active&&(!online||tour.inMenu||tour.wardrobeOpen||tour.wheelOpen||tour.photo?.active||tour.photo?.albumOpen||document.querySelector('dialog[open]')))close();
    while(messages.length&&messages[0].until<=t)messages.shift().row.remove();
    if(!messages.length)feed.hidden=true;
    const p=tour.player;if(!p)return;const x=p.x,y=p.viewY??p.y,z=p.z;
    for(const [id,b] of bubbles){
      if(t>=b.until){remove(id);continue;}
      if(b.self){b.sprite.position.set(x,y+2.25,z);b.sprite.visible=!!tour.avatar?.model?.visible&&!tour.first;}
      else{const r=remotes.get(id);if(!r){remove(id);continue;}b.sprite.visible=r.g.visible&&Math.abs(r.pos.y-y)<=HEIGHT&&Math.hypot(r.pos.x-x,r.pos.y-y,r.pos.z-z)<=DIST;}
      b.mat.opacity=Math.min(1,Math.max(0,(b.until-t)/450));
    }
  }
  function setConnected(flag){online=!!flag;composer.hidden=!online;if(!online){close({clear:true});feed.hidden=true;}}
  function clear(){for(const id of [...bubbles.keys()])remove(id);for(const m of messages)m.row.remove();messages.length=0;setConnected(false);}
  return {open,receive,tick,remove,clear,setConnected};
}
