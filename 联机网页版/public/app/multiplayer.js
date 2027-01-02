import * as T from 'three';
import {visitor,OUTFITS} from './visitor.js';
import {createPeerChat} from './peer-chat.js';
const cap=30;
export function createMultiplayer(tour,enter,notify,unlockInput,returnHome) {
  const remotes=new Map();let socket=null,id=null,token=null,seq=0,lastSend=0,lastPing=0,lastPos=null,desired=false,connected=false,retry=null,name='',tries=0,lastSignature='';
  tour.avatar.observeCamera(tour.camera);
  const button=document.querySelector('#startMulti');
  const panel=document.createElement('dialog');panel.className='multiDialog';
  panel.innerHTML='<form method="dialog" class="multiForm"><h2>贵高 · 联机内测</h2><p>最多 30 人同一房间。昵称仅用于当次在线显示。</p><label>昵称<input name="nickname" maxlength="16" required placeholder="输入昵称"></label><p class="multiError" aria-live="polite"></p><div><button value="cancel" type="button" class="multiCancel">返回</button><button type="submit" class="multiJoin">加入房间</button></div></form>';
  document.body.append(panel);
  const form=panel.querySelector('form'),err=panel.querySelector('.multiError'),join=panel.querySelector('.multiJoin');
  const status=document.createElement('aside');status.className='multiStatus';status.hidden=true;
  status.innerHTML='<i class="multiSignal" aria-hidden="true"></i><span class="multiInfo">正在连接</span>';document.querySelector('#hud').append(status);
  const exitButton=document.createElement('button');exitButton.type='button';exitButton.id='multiExit';exitButton.className='multiExit';exitButton.hidden=true;exitButton.title='退出联机并返回首页';exitButton.setAttribute('aria-label','退出联机并返回首页');exitButton.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 4H5v16h5M8 12h13m-5-5 5 5-5 5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg><span>退出联机</span>';document.querySelector('.topRight .tools').append(exitButton);
  const info=status.querySelector('span');
  const chat=createPeerChat({tour,notify,unlockInput,remotes,getId:()=>id,isConnected:()=>connected,send:(body,channel)=>{publishState(performance.now(),true);send({type:'chat',channel,text:body})}});
  button?.addEventListener('click',()=>{if(!tour.ready){notify('校园仍在加载，请稍后再进入');return;}err.textContent='';join.disabled=false;panel.showModal();form.nickname.focus()});
  function cancelJoin(){
    desired=false;
    clearTimeout(retry);
    const old=socket;
    socket=null;
    old?.close();
    join.disabled=false;
  }
  panel.querySelector('.multiCancel').onclick=()=>{cancelJoin();panel.close()};
  panel.addEventListener('cancel',cancelJoin);
  form.addEventListener('submit',e=>{e.preventDefault();name=form.nickname.value.trim();if(!name)return;try{tour.fw?.unlockAudio();tour.snow?.unlockAudio()}catch{}desired=true;tries=0;token=null;err.textContent='连接房间…';join.disabled=true;connect()});
  function setInfo(t){info.textContent=t;}
  function lockFlight(locked){for(const key of ['fly','panorama','twilight','districtBtn']){const b=document.getElementById(key);if(!b)continue;if(locked){if(!b.classList.contains('multiFlightLocked'))b.dataset.multiOldTitle=b.title||'';b.title='联机模式禁止飞行与鸟瞰';b.disabled=true;b.classList.add('multiFlightLocked');}else{b.title=b.dataset.multiOldTitle||'';delete b.dataset.multiOldTitle;b.disabled=false;b.classList.remove('multiFlightLocked')}}}
  function send(m){if(socket?.readyState===WebSocket.OPEN)socket.send(JSON.stringify(m))}
  function clear(){for(const key of remotes.keys())remove(key);chat.clear();tour.guide?.setPlayers([],null);tour.fw?.clearShared();tour.snow?.clearShared();tour.bball?.resetLocal()}
  function exit(){desired=false;connected=false;clearTimeout(retry);const old=socket;send({type:'leave'});if(old)setTimeout(()=>{if(old.readyState===WebSocket.OPEN)old.close()},1000);socket=null;id=null;token=null;clear();status.hidden=true;exitButton.hidden=true;document.querySelector('#hud').classList.remove('multiplayer-ui');lockFlight(false);returnHome?.();}
  exitButton.onclick=exit;
  setInterval(()=>{if(connected)send({type:'ping',t:Date.now()})},3000);
  window.addEventListener('pagehide',()=>{connected=false;send({type:'leave'});cancelJoin();clear()});
  function connect(){
    if(!desired)return;clearTimeout(retry);let ws;
    try{const u=new URL('/room',location.href);u.protocol=location.protocol==='https:'?'wss:':'ws:';ws=new WebSocket(u)}catch{failure('无法建立连接');return}
    socket=ws;
    ws.onopen=()=>{
      if(socket!==ws||!desired)return;
      send({type:'join',v:2,name,resume:token,outfit:tour.avatar.currentOutfit||undefined});
    };
    ws.onmessage=e=>{
      if(socket!==ws||!desired)return;let m;try{m=JSON.parse(e.data)}catch{return}
      if(m.type==='welcome'){id=m.id;token=m.resume;seq=0;lastPos=null;connected=true;tries=0;lastSignature='';if(panel.open)panel.close();status.hidden=false;exitButton.hidden=false;document.querySelector('#hud').classList.add('multiplayer-ui');chat.setConnected(true);lockFlight(true);sync(m.players);tour.setWeatherMode?.(m.weather||0,true);if(Array.isArray(m.balls))tour.bball?.syncFromNetwork(m.balls);for(const item of m.objects||[]){if(!item.litAt||m.t-item.litAt<2500)addObject(item);}if(tour.inMenu)enter();notify('已加入贵高联机房间');return}
      if(m.type==='snapshot'&&connected)sync(m.players);
      if(m.type==='left'){remove(m.id);refreshPeers();}
      if(m.type==='chat'&&connected)chat.receive(m);
      if(m.type==='world'&&connected)world(m);
      if(m.type==='error'){if(!connected){desired=false;failure(m.message);ws.close()}else if(m.message!=='移动过快')notify(m.message,1200)}
    };
    ws.onclose=()=>{if(socket!==ws)return;socket=null;connected=false;clear();if(desired&&token&&tries<6){setInfo('连接中断 · 正在重连');retry=setTimeout(connect,Math.min(4000,300*(++tries)));}else if(desired){failure('无法连接房间，请确认服务已启动');desired=false;}};
    ws.onerror=()=>{if(socket===ws&&!token)err.textContent='连接失败，请检查服务';};
  }
  function failure(message){connected=false;join.disabled=false;err.textContent=message;status.hidden=true;exitButton.hidden=true;document.querySelector('#hud').classList.remove('multiplayer-ui');chat.setConnected(false);lockFlight(false);if(!panel.open&&tour.inMenu)panel.showModal();else if(!tour.inMenu)notify(message)}
  function remote(p){
    const avatar=visitor({remote:true,outfit:p.outfit}),g=avatar.model;
    avatar.connectLight(tour.lights.uniforms);
    avatar.observeCamera(tour.camera);
    const c=document.createElement('canvas');c.width=256;c.height=72;const ctx=c.getContext('2d');ctx.fillStyle='rgba(8,20,34,.78)';ctx.roundRect(2,8,252,56,12);ctx.fill();ctx.fillStyle='#fff';ctx.font='bold 28px sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(p.name,128,36,232);
    const texture=new T.CanvasTexture(c),sprite=new T.Sprite(new T.SpriteMaterial({map:texture,transparent:true,depthWrite:false}));sprite.position.y=2.07;sprite.scale.set(.82,.23,1);g.add(sprite);
    const ball=new T.Mesh(new T.SphereGeometry(.078,12,8),new T.MeshStandardMaterial({color:0xf4fbff}));ball.position.set(.34,1.22,-.35);ball.visible=false;g.add(ball);
    g.position.fromArray(p.p);
    tour.scene.add(g);
    const item={g,avatar,sprite,texture,ball,target:new T.Vector3().fromArray(p.p),pos:new T.Vector3().fromArray(p.p),
      yaw:p.yaw,speed:p.speed,anim:p.anim,state:p,first:true,wanted:null,change:0,retryAt:0,failures:0};
    remotes.set(p.id,item);
    requestOutfit(item,avatar.initialOutfit.id,avatar.initialReady);
    return item;
  }
  function remove(key) {
    const x=remotes.get(key);
    if(!x) return;
    chat.remove(key);
    remotes.delete(key);
    x.change++;
    x.avatar.disposeRemote();
    x.texture.dispose();
    x.sprite.material.dispose();
    x.ball.geometry.dispose();
    x.ball.material.dispose();
  }
  function requestOutfit(x,id,initial=null) {
    if(!OUTFITS.some(o=>o.id===id)) return;
    const changed=id!==x.wanted;
    if(!changed && (x.avatar.pendingOutfit || x.avatar.currentOutfit===id || performance.now()<x.retryAt)) return;
    if(changed) {
      x.wanted=id;
      x.retryAt=0;
      x.failures=0;
    }
    // 即使目标变回当前造型，也要取消旧目标。旧连接、旧请求的回调一律失效。
    const change=++x.change;
    const task=initial||x.avatar.setOutfit(id);
    task.then(()=>{
      if(x.change!==change) return;
      x.retryAt=0;
      x.failures=0;
      x.first=true;
      x.gesture='';
    },()=>{
      if(x.change!==change) return;
      // 传输层重试耗尽后保留旧本体。通过后续快照限频恢复，无逐帧请求和离线定时器。
      x.retryAt=performance.now()+Math.min(60000,3000*2**Math.min(x.failures++,5));
    });
  }
  function refreshPeers(){tour.guide?.setPlayers(Array.from(remotes.entries(),([id,x])=>({id,name:x.state.name,p:x.state.p.slice(0,3)})),id);}
  function sync(list) {
    if(!Array.isArray(list))return;
    const seen=new Set();
    for(const p of list) {
      if(p.id===id) continue;
      seen.add(p.id);
      const x=remotes.get(p.id)||remote(p);
      x.target.fromArray(p.p);
      x.yaw=p.yaw;
      x.speed=p.speed;
      x.anim=p.anim;
      x.state=p;
      if(p.outfit) requestOutfit(x,p.outfit);
    }
    for(const key of remotes.keys()) if(!seen.has(key)) remove(key);
    setInfo('联机内测 '+list.length+'/'+cap+' 人在线');refreshPeers();
  }
  function addObject(item){if(item.kind==='snowman')tour.snow.addShared(item);else{tour.fw.addShared(item);if(item.litAt)tour.fw.igniteShared(item.netId,0,false)}}
  function world(m){if(m.event?.startsWith('ball_'))tour.bball?.onNetworkEvent(m);else if(m.event==='placed')addObject(m.item);else if(m.event==='ignited')tour.fw.igniteShared(m.netId,0,m.by===id);else if(m.event==='remove'){tour.fw.removeShared(m.netId);tour.snow.removeShared(m.netId);}else if(m.event==='weather')tour.setWeatherMode?.(m.mode,true);else if(m.event==='snowball'&&m.by!==id)tour.snow.spawnSharedBall(m.p,m.vel,m.by)}
  function publishState(t,immediate=false){
    if(!connected)return;
    const p=tour.player;
    if(p&&tour.avatar.currentOutfit&&(immediate||t-lastSend>=100)){const pos=[p.x,p.viewY,p.z],d=lastPos?Math.hypot(...pos.map((v,i)=>v-lastPos[i])):0,speed=lastPos?Math.min(65,d/Math.max(.1,(t-lastSend)/1000)):0;
      const yaw=Math.atan2(Math.sin(tour.heading||tour.yaw||0),Math.cos(tour.heading||tour.yaw||0));
      const anim=p.skating?'skate':!p.grounded?'jump':p.crouching?'crouch':speed>4?'run':speed>.15?'walk':'idle',outfit=tour.avatar.currentOutfit,gear=tour.bball?.holding?'basketball':tour.snow.current||tour.fw.current||'hand',holding=!!(tour.bball?.charging||tour.fw.holding||tour.snow.charging),defending=!!tour.bball?.defending;
      const gesture=outfit==='xiaonaiwa'?tour.avatar.frogAction||'':'';
      const signature=[yaw.toFixed(2),anim,outfit,gear,holding,defending,p.grounded,gesture].join('|');
      if(d>.015||t-lastSend>=1000||!lastPos||signature!==lastSignature){send({type:'state',seq:++seq,p:pos.map(n=>Math.round(n*1000)/1000),yaw,speed,anim,outfit,gear,holding,defending,gesture,grounded:!!p.grounded,crouching:!!p.crouching,vy:p.vy||0,teleport:d>45});lastSend=t;lastPos=pos;lastSignature=signature}
    }
  }
  function tick(dt,t){
    if(!connected)return;
    publishState(t);
    const active=[];
    for(const x of remotes.values()){const amount=1-Math.exp(-dt*12),s=x.state;if(x.pos.distanceTo(x.target)>35)x.pos.copy(x.target);else x.pos.lerp(x.target,amount);const speed=x.speed||0,angle=x.yaw||0;
      const fake={x:x.pos.x,y:x.pos.y,viewY:x.pos.y,z:x.pos.z,ground:tour.ground,interactive:true,grounded:s.grounded!==false,crouching:!!s.crouching,skating:s.anim==='skate',skateHeading:angle,skateSteer:0,sprinting:s.anim==='run',flying:false,vx:Math.sin(angle)*speed,vz:-Math.cos(angle)*speed,vy:s.vy||0,landImpact:0,pushPhase:0,bball:s.gear==='basketball'?{holding:true,charging:!!s.holding,chargeVal:s.holding?.75:0,handSide:1,dribbleU:(t*.0018)%1}:s.defending?{defending:true}:null};
      x.g.visible=x.pos.distanceTo(tour.camera.position)<180;
      if(x.g.visible) {
        if(x.avatar.isFrog&&s.gesture&&s.gesture!==x.gesture) {
          x.avatar.playFrogAction(s.gesture);
          x.gesture=s.gesture;
        } else if(!s.gesture||!x.avatar.isFrog) x.gesture='';
        x.avatar.pose(fake,angle,speed,t*.001,dt,x.first);
        x.avatar.updateLight(tour.renderer,fake);
        x.first=false;
      }
      x.ball.visible=s.gear==='snowball';active.push({...s,p:x.pos.toArray(),yaw:angle});
    }
    tour.fw.updateRemoteHeld(active,dt);
    chat.tick(t);
  }
  function profiles() {
    return Array.from(remotes.values(),x=>({
      ...x.avatar.diagnostics(),wanted:x.wanted,hiddenReason:x.g.visible?null:'distance',gear:x.state.gear,holding:x.state.holding,
      distance:Math.round(x.pos.distanceTo(tour.camera.position)*10)/10,
      retryInMs:Math.max(0,Math.ceil(x.retryAt-performance.now()))
    }));
  }
  // 只供开发者主动调用，不采集昵称、位置、连接标识或口令。
  // gl.getError 会消费当前上下文中的一条错误，默认不读取。
  function diagnostics({readGL=false}={}) {
    const local=tour.avatar.diagnostics();
    local.arm=tour.arm;
    local.hiddenReason=local.visible?null:tour.photo?.active?'photo':
      tour.flying?'flight':tour.first?'first-person':
      tour.arm<=(tour.camMode===1 ? .72 : .92)+.28?'camera-near':'unknown';
    const gl=tour.renderer.getContext();
    return {connected,local,remoteCount:remotes.size,remotes:profiles(),
      contextLost:gl.isContextLost(),glError:readGL?gl.getError():null};
  }
  const emit=(event,fields)=>send({type:'world',event,...fields});
  return {tick,exit,publishOutfit:()=>publishState(performance.now(),true),active:()=>connected,id:()=>id,setWeather:mode=>emit('weather',{mode}),placeFirework:(kind,p,q,yaw)=>emit('place',{kind,p,q,yaw:Math.atan2(Math.sin(yaw),Math.cos(yaw))}),igniteFirework:netId=>emit('ignite',{netId}),placeSnowman:(p,q,style)=>emit('place',{kind:'snowman',p,q,yaw:0,style}),removeSnowman:netId=>emit('remove',{netId}),snowball:(p,vel)=>emit('snowball',{p,vel}),ballPickup:(ballId,p)=>emit('ball_pickup',{ballId,p}),ballDrop:(ballId,p,v)=>emit('ball_drop',{ballId,p,v}),ballLaunch:payload=>emit('ball_launch',payload),ballSteal:(ballId,targetId)=>emit('ball_steal',{ballId,targetId}),ballBlock:(ballId,p,v)=>emit('ball_block',{ballId,p,v}),ballScore:payload=>emit('ball_score',payload),ballRest:(ballId,p)=>emit('ball_rest',{ballId,p}),basketballPeers:()=>Array.from(remotes.entries(),([pid,x])=>({id:pid,name:x.state.name,avatar:x.avatar,p:x.pos.toArray(),yaw:x.yaw||0,speed:x.speed||0,outfit:x.state.outfit,holding:!!x.state.holding,defending:!!x.state.defending,grounded:x.state.grounded!==false})),playerTargets:()=>[{id,p:[tour.player.x,tour.player.viewY,tour.player.z],self:true,crouching:tour.player.crouching},...Array.from(remotes.entries(),([id,x])=>({id,p:x.pos.toArray(),self:false,crouching:x.state.crouching}))],onSnowHit:target=>{if(target.self)notify('被雪球打中啦！',1200)},get inRoom(){return desired&&!!token},get connected(){return connected},get remoteCount(){return remotes.size},get remoteProfiles(){return profiles()},diagnostics};
}
