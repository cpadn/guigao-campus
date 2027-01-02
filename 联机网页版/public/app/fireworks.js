import * as T from 'three';

export const FIREWORKS=[
  {id:'crackers',name:'开门红长串鞭炮'},
  {id:'fountain',name:'金色喷泉盆花'},
  {id:'shell',name:'高空礼花弹'},
  {id:'butterfly',name:'彩蝶旋转花'},
  {id:'sparkler',name:'仙女棒',held:true},
  {id:'gatling',name:'加特林',held:true}
];
const V=T.Vector3, TAU=Math.PI*2, random=Math.random;
const gold=0xffbd40, white=0xfff6cb, red=0xe71924, black=0x321826;
const palette=[0xff284c,0x23eaff,0xffbf28,0x60ff91,0xc565ff,0xff60b5];
const pick=()=>palette[Math.floor(random()*palette.length)];

// 仅由用户按键路径唤醒。一次生成噪声，包络、滤波与扫频在音频线程执行。
function soundBank() {
  let ctx,noise,out;
  function unlock() {
    if(!ctx) {
      ctx=new AudioContext();
      out=ctx.createDynamicsCompressor();
      // 连发和高空爆鸣叠加时为输出预留余量。
      const volume=ctx.createGain();
      volume.gain.value=.62;
      out.connect(volume).connect(ctx.destination);
      noise=ctx.createBuffer(1,ctx.sampleRate*2,ctx.sampleRate);
      const data=noise.getChannelData(0);
      for(let i=0;i<data.length;i++) data[i]=random()*2-1;
    }
    if(ctx.state==='suspended') ctx.resume();
  }
  function play(duration,level,hz,end=hz,noisy=true,delay=0) {
    if(!ctx) return;
    const start=ctx.currentTime+delay, gain=ctx.createGain();
    let source,pitch;
    if(noisy) {
      source=ctx.createBufferSource();
      source.buffer=noise;
      const filter=ctx.createBiquadFilter();
      filter.type='bandpass'; filter.Q.value=.78;
      pitch=filter.frequency;
      source.connect(filter).connect(gain);
      source.start(start,random()*(2-duration));
    } else {
      source=ctx.createOscillator();
      pitch=source.frequency;
      source.connect(gain);
      source.start(start);
    }
    pitch.setValueAtTime(hz,start);
    pitch.exponentialRampToValueAtTime(end,start+duration);
    gain.gain.setValueAtTime(.0001,start);
    gain.gain.linearRampToValueAtTime(level,start+.003);
    if(!noisy && duration>1.5) gain.gain.exponentialRampToValueAtTime(level*.39,start+duration*.78);
    gain.gain.exponentialRampToValueAtTime(.0001,start+duration);
    gain.connect(out);
    source.stop(start+duration);
  }
  return {unlock,play};
}

// 火星沿瞬时速度拉长，烟、纸屑用普通混合。每种混合方式一次提交。
function particles(group,additive,capacity,ground) {
  const geo=new T.InstancedBufferGeometry().copy(new T.PlaneGeometry());
  const attr=(name,n)=>{
    const a=new T.InstancedBufferAttribute(new Float32Array(n*capacity),n);
    geo.setAttribute(name,a.setUsage(T.DynamicDrawUsage));
    return a;
  };
  const pos=attr('center',3),trail=attr('trail',3),color=attr('tint',3),shape=attr('shape',4);
  const mat=new T.ShaderMaterial({
    transparent:true,depthWrite:false,blending:additive?T.AdditiveBlending:T.NormalBlending,
    vertexShader:`
      attribute vec3 center,trail,tint; attribute vec4 shape;
      varying vec2 v; varying vec3 c; varying float opacity,kind,streak,age;
      void main(){
        v=uv*2.-1.; c=tint; opacity=shape.y; kind=shape.z;
        vec4 p=modelViewMatrix*vec4(center,1.);
        vec2 d=(modelViewMatrix*vec4(trail,0.)).xy;
        float len=length(d);
        vec2 axis=len>.00001?d/len:vec2(0.,1.);
        float w=max(shape.x,-p.z*.0038);
        streak=len/w; age=shape.w;
        if(kind>1.5 && kind<2.5) {
          float a=age*19.+shape.x*950.;
          vec2 paper=position.xy*vec2(.62,1.32)*w;
          paper.x*=.28+.72*abs(cos(a*1.7));
          p.xy+=mat2(cos(a),sin(a),-sin(a),cos(a))*paper;
        } else if(kind>2.5 && kind<3.5) {
          float a=shape.x*360.;
          vec2 paper=mat2(cos(a),sin(a),-sin(a),cos(a))*(position.xy*vec2(.62,1.4)*w);
          p=modelViewMatrix*vec4(center+vec3(paper.x,0.,-paper.y),1.);
        } else p.xy+=axis*(position.y*(w+len)-len*.5)+vec2(axis.y,-axis.x)*position.x*w;
        gl_Position=projectionMatrix*p;
      }`,
    fragmentShader:`
      varying vec2 v; varying vec3 c; varying float opacity,kind,streak,age;
      void main(){
        float f=max(0.,1.-length(v));
        if(kind<.5) {
          // 粒头始终近圆，拖尾沿速度方向收细并衰减，避免把高温芯一起拉成长条。
          float y=(v.y-1.)*(1.+streak)+1.;
          float trailFade=clamp(1.+min(0.,y)/(1.+2.*streak),0.,1.);
          float d=length(vec2(v.x/max(.2,sqrt(trailFade)),max(y,0.)));
          float halo=max(0.,1.-d);
          float core=max(0.,1.-length(vec2(v.x,y))*4.6);
          float line=max(0.,1.-d*5.);
          vec3 hue=mix(c*c,c,.22);
          vec3 rgb=hue*(.69*halo*halo+.95*line)+vec3(1.,.97,.88)*core*1.52;
          gl_FragColor=vec4(rgb,opacity*trailFade*trailFade);
        } else if(kind>3.5) gl_FragColor=vec4(c,opacity*f*f*f);
        else if(kind<1.5) gl_FragColor=vec4(c,opacity*f*f*(3.-2.*f));
        else gl_FragColor=vec4(c,opacity);
      }`
  });
  const mesh=new T.Mesh(geo,mat);
  mesh.name=additive?'焰火星芒':'硝烟与红纸';
  mesh.frustumCulled=false;
  mesh.visible=false;
  mesh.renderOrder=additive?4:3;
  group.add(mesh);
  const pool=[];
  let count=0;
  function emit(p,x,y,z,tint,size,life,gravity=7,drag=1,tail=.028,kind=0,floor=-Infinity,end=0) {
    if(count>=capacity) return;
    const o=pool[count]??={p:new V(),v:new V(),c:new T.Color(),end:new T.Color()};
    count++;
    o.p.copy(p);o.v.set(x,y,z);o.c.set(tint).convertLinearToSRGB();
    o.age=0;o.life=life;o.gravity=gravity;o.drag=drag;
    o.size=size;o.tail=tail;o.kind=kind;o.floor=floor;
    o.change=end!==0;
    if(end) o.end.set(end).convertLinearToSRGB();
  }
  const tint=new T.Color(),silver=new T.Color(.86,.95,1);
  function update(dt) {
    for(let i=0;i<count;) {
      const o=pool[i], t=(o.age+=dt)/o.life;
      if(t>=1) {pool[i]=pool[--count];pool[count]=o;continue;}
      const {p,v,c,kind}=o;
      if(o.gravity!==0) {
        v.multiplyScalar(Math.exp(-dt*o.drag));
        v.y-=o.gravity*dt;
        p.addScaledVector(v,dt);
      }
      if(kind===2 && p.y<o.floor) {
        o.floor=ground.height(p.x,p.z,o.floor,.3,true)+.007;
        if(p.y<=o.floor) {p.y=o.floor;v.set(0,0,0);o.gravity=0;}
      }
      pos.setXYZ(i,p.x,p.y,p.z);
      let size=o.size,alpha=1,type=kind,tail=o.tail;
      tint.copy(c);
      if(kind===0) {
        if(o.change) tint.lerp(o.end,T.MathUtils.smoothstep(t,.21,.48));
        const late=T.MathUtils.smoothstep(t,.57,.88);
        const blink=late*Math.max(0,Math.sin(o.age*39+o.life*147))**6;
        tint.lerp(silver,.44*late+.55*blink);
        size*=1-.38*t+.78*blink;
        alpha=Math.min(1,(1-t)*2.7)*(.94-.63*late+1.8*blink);
        tail*=1-.81*late;
      } else if(kind===1) {size*=.3+1.6*t;alpha=.23*(1-t);}
      else if(kind===2) {alpha=Math.min(1,(1-t)*6);if(!o.gravity) type=3;}
      else {size*=.7+.72*t;alpha=.6*(1-t)**2;}
      color.setXYZ(i,tint.r,tint.g,tint.b);
      trail.setXYZ(i,v.x*tail,v.y*tail,v.z*tail);
      shape.setXYZW(i,size,alpha,type,o.age);
      i++;
    }
    mesh.visible=count>0;
    geo.instanceCount=count;
    if(count) for(const a of [pos,trail,color,shape]) {
      a.clearUpdateRanges();a.addUpdateRange(0,count*a.itemSize);a.needsUpdate=true;
    }
  }
  return {emit,update};
}

function models() {
  const items={}, mats=new Map();
  const ghost=new T.MeshBasicMaterial({color:0xffd15e,transparent:true,opacity:.43,depthWrite:false});
  function tube(parent,x,y,z,r,h,color,top=r) {
    if(!mats.has(color)) mats.set(color,new T.MeshStandardMaterial({
      color,roughness:.57,metalness:color===gold?.38:.08,emissive:color,emissiveIntensity:.11
    }));
    const m=new T.Mesh(new T.CylinderGeometry(top,r,h,24),mats.get(color));
    m.position.set(x,y,z);parent.add(m);
    return m;
  }
  for(const {id,held} of FIREWORKS) {
    const model=new T.Group();
    model.name=id;
    let y=.38, z=0;
    if(id==='sparkler') {
      tube(model,0,0,0,.012,.15,red);
      tube(model,0,.155,0,.003,.16,gold);
      tube(model,0,.317,0,.008,.17,0x907861);
      y=.402;
    } else if(id==='gatling') {
      // 局部 +Y 沿枪管，+Z 指向上方。原点为后握柄，护木位于前方 22 cm。
      tube(model,0,0,-.021,.023,.118,black).rotation.x=TAU/4;
      for(const h of [-.076,.032]) tube(model,0,0,h,.025,.01,gold).rotation.x=TAU/4;
      tube(model,0,.024,.026,.019,.052,black);
      const body=new T.Group();model.add(body);body.position.z=.086;
      tube(body,0,.087,0,.059,.149,red);
      tube(body,0,.01,0,.056,.009,black);
      tube(body,0,.004,0,.033,.006,0xba1724);
      for(const r of [.032,.048]) {
        const ring=new T.Mesh(new T.TorusGeometry(r,.003,6,32),mats.get(gold));
        ring.rotation.x=TAU/4;ring.position.y=.001;body.add(ring);
      }
      for(const h of [.014,.088,.153]) tube(body,0,h,0,.064,.011,gold);
      for(let i=0;i<8;i++) {
        const a=i*TAU/8;
        tube(body,.04*Math.cos(a),.004,.04*Math.sin(a),.0026,.008,gold);
      }
      tube(model,0,.22,.007,.041,.117,black);
      for(const h of [.166,.272]) tube(model,0,h,.007,.043,.01,gold);
      for(let i=0;i<6;i++) {
        const a=i*TAU/6,x=.046*Math.sin(a),z=.046*Math.cos(a);
        tube(body,x,.307,z,.022,.296,i%2?red:0xa51820);
        tube(body,x,.455,z,.023,.009,gold);
        tube(body,x,.46,z,.018,.002,black);
      }
      for(const h of [.2,.37,.405]) tube(body,0,h,0,.073,.014,gold);
      y=.461;
    } else if(id==='crackers') {
      y=.041;z=.84;
      tube(model,0,.032,0,.009,1.69,red).rotation.x=TAU/4;
      // 从串尾向引信排列，逐对减小 count 即可烧短长串。
      const tubeGeo=new T.CylinderGeometry(.022,.022,.132,10,14);
      const rgb=[];
      for(let i=0;i<tubeGeo.attributes.position.count;i++) {
        const d=Math.abs(tubeGeo.attributes.position.getY(i));
        new T.Color(d>.042 && d<.054?gold:red).toArray(rgb,i*3);
      }
      tubeGeo.setAttribute('color',new T.Float32BufferAttribute(rgb,3));
      const rolls=new T.InstancedMesh(tubeGeo,new T.MeshStandardMaterial({vertexColors:true,emissive:0x390400}),72);
      const roll=new T.Object3D();
      for(let i=0;i<72;i++) {
        const side=i%2?1:-1;
        roll.position.set(side*.074,.022,-.8225+Math.floor(i/2)*.047);
        roll.rotation.set(0,side*.34,TAU/4,'YXZ');
        roll.updateMatrix();
        rolls.setMatrixAt(i,roll.matrix);
      }
      model.add(rolls);
    } else if(id==='shell') {
      tube(model,0,.25,0,.244,.5,0xc20c22);
      for(const h of [.024,.15,.44]) tube(model,0,h,0,.247,.037,gold);
      for(let i=0;i<5;i++) {
        const a=i*TAU/5;
        tube(model,.142*Math.sin(a),.508,.142*Math.cos(a),.071,.023,black);
      }
      y=.5;
    } else if(id==='butterfly') {
      tube(model,0,.048,0,.12,.096,0x781abb);
      tube(model,0,.09,0,.163,.032,gold);
      for(let i=0;i<4;i++) {
        const a=i*TAU/4;
        tube(model,.126*Math.sin(a),.133,.126*Math.cos(a),.029,.16,palette[i])
          .rotation.set(0,a,TAU/4,'YXZ');
      }
      y=.109;
    } else if(id==='fountain') {
      tube(model,0,.17,0,.19,.34,red,.114);
      tube(model,0,.025,0,.2,.05,gold);
      tube(model,0,.23,0,.147,.054,gold,.136);
      tube(model,0,.346,0,.116,.034,gold);
      tube(model,0,.365,0,.08,.02,black);
    }
    const fuse=new V(0,y+.11,z+.12);
    if(!held) {
      const cord=tube(model,0,y+.055,z+.06,.011,Math.hypot(.11,.12),0xd7b575);
      cord.name='引信';cord.rotation.x=Math.atan2(.12,.11);
    }
    const preview=held?null:model.clone();
    preview?.traverse(o=>{if(o.isMesh) o.material=ghost;});
    items[id]={model,preview,fuse,held,y};
  }
  return items;
}

// 输入交给主控。select(id|null) 切换道具，每帧更新后读 preview.visible 与 nearby。
// 放置键调用 place()，点火键调用 ignite()，同一次左键只调一个。手持按下/抬起用 hold(true/false)。
// update(dt,{player,yaw,pitch,active,grip,aim,camera}) 使用秒和世界坐标。player 为脚底，
// grip、aim 可传右手握点与射向。未传时用第一人称 camera 或第三人称角色相对位置。
// ignition.fuse 是世界点，elapsed 从举手起算，contact 点燃，duration 收手。空闲时 ignition=null。
export function createFireworks({scene,ground}) {
  const group=new T.Group(), items=models(),placed=[];
  group.name='新春焰火';scene.add(group);
  const audio=soundBank(), play=audio.play;
  const stars=particles(group,true,9000), dust=particles(group,false,1500,ground);
  const spark=stars.emit;
  const glow=(p,c,size,life)=>spark(p,0,0,0,c,size,life,0,0,0,4);
  const light=new T.PointLight(gold,0,10,2);
  group.add(light);
  const api={group,placed,current:null,preview:null,nearby:null,ignition:null,
    grip:new V(),muzzle:new V(),direction:new V(),recoil:0,holding:false,
    select,update,place,ignite,hold,addShared,igniteShared,removeShared,updateRemoteHeld,clearShared};
  const remoteHeld=new Map();
  api.unlockAudio=()=>audio.unlock();
  const shots=[],stepDir=new V(),trailPoint=new V();
  let player,yaw,time=0,nextShot=0,barrel=0,lastTip=null;
  const up=new V(0,1,0);
  function flash(p,color,power,range=10) {
    if(power<light.intensity) return;
    light.position.copy(p);light.position.y+=.22;
    light.color.set(color);light.intensity=power;light.distance=range;
  }
  function select(id) {
    hold(false);
    if(api.preview) group.remove(api.preview);
    if(items[api.current]?.held) group.remove(items[api.current].model);
    api.nearby=null;
    const item=items[id];
    api.current=item?id:null;
    api.preview=item?.preview??null;
    if(item) {
      const obj=item.held?item.model:item.preview;
      obj.visible=false;group.add(obj);
    }
  }
  function hold(down) {
    if(!down) {lastTip=null;nextShot=0;api.recoil=0;}
    api.holding=!!(down && items[api.current]?.held);
    if(api.holding) audio.unlock();
  }
  function place() {
    const {preview,current:id}=api;
    if(!preview?.visible) return null;
    if(api.network?.active()){api.network.placeFirework(id,preview.position.toArray(),preview.quaternion.toArray(),yaw);preview.visible=false;return {pending:true};}
    return addShared({kind:id,p:preview.position.toArray(),q:preview.quaternion.toArray(),yaw});
  }
  function addShared(data) {
    const id=data.kind;if(!items[id]||items[id].held||placed.some(x=>data.netId&&x.netId===data.netId))return null;
    const obj=items[id].model.clone();
    obj.position.fromArray(data.p);obj.quaternion.fromArray(data.q);
    group.add(obj);
    const fuse=obj.localToWorld(items[id].fuse.clone());
    const item={id,obj,fuse,age:null,next:0,index:0,yaw:data.yaw,netId:data.netId,owner:data.owner};
    item.ice=ground.isOnFrozenLake(obj.position.x,obj.position.z) &&
      Math.abs(obj.position.y-ground.waterHeight)<.1;
    placed.push(item);
    if(api.preview)api.preview.visible=false;
    return item;
  }
  function ignite() {
    const item=api.nearby;
    if(!item || api.ignition) return null;
    if(api.network?.active() && item.netId){api.network.igniteFirework(item.netId);return {pending:true};}
    if(api.network?.active())return null;
    audio.unlock();
    item.delay=1.5+random();
    api.nearby=null;
    return api.ignition={item,fuse:item.fuse,elapsed:0,contact:.67,duration:1.08};
  }
  function igniteShared(netId,elapsed=0,local=false) {
    const item=placed.find(q=>q.netId===netId);if(!item||item.age!==null||api.ignition?.item===item)return;
    item.delay=1.8;
    if(local&&!api.ignition&&elapsed<.67){audio.unlock();api.ignition={item,fuse:item.fuse,elapsed,contact:.67,duration:1.08};}
    else {item.age=Math.max(-2.47,Math.min(-.03,elapsed-2.47));if(api.nearby===item)api.nearby=null;}
  }
  function removeShared(netId){const i=placed.findIndex(q=>q.netId===netId);if(i>=0){if(api.ignition?.item===placed[i])api.ignition=null;remove(i)}}
  function clearShared(){for(let i=placed.length-1;i>=0;i--)if(placed[i].netId)remove(i);for(const q of remoteHeld.values())group.remove(q.obj);remoteHeld.clear();}
  function updateRemoteHeld(states,dt){const seen=new Set();for(const s of states){if(!items[s.gear]?.held)continue;seen.add(s.id);let r=remoteHeld.get(s.id);if(!r||r.kind!==s.gear){if(r)group.remove(r.obj);r={kind:s.gear,obj:items[s.gear].model.clone(),acc:0};group.add(r.obj);remoteHeld.set(s.id,r)}r.obj.visible=true;const d=new V(Math.sin(s.yaw),.42,-Math.cos(s.yaw)).normalize();r.obj.position.set(s.p[0]+.28*Math.cos(s.yaw)+.36*Math.sin(s.yaw),s.p[1]+1.18,s.p[2]+.28*Math.sin(s.yaw)-.36*Math.cos(s.yaw));r.obj.quaternion.setFromUnitVectors(up,d);if(s.holding){r.acc+=dt;if(r.acc>.08){r.acc=0;const tip=new V(0,items[s.gear].y,0).applyQuaternion(r.obj.quaternion).add(r.obj.position);glow(tip,gold,.32,.17);spraySphere(tip,s.gear==='sparkler'?9:19,2.2,pick(),.065,.38);flash(tip,gold,1.4,4);}}else r.acc=0;}for(const [key,r] of remoteHeld)if(!seen.has(key)){group.remove(r.obj);remoteHeld.delete(key)}}
  function remove(i) {
    const q=placed[i];
    if(q.id==='crackers') q.obj.children[1].dispose();
    group.remove(q.obj);placed.splice(i,1);
  }
  function aimPlacement(active) {
    const ghost=api.preview;
    if(!ghost) return;
    ghost.visible=false;
    if(!active || api.ignition || api.nearby) return;
    const dx=Math.sin(yaw),dz=-Math.cos(yaw);
    const id=api.current, span=id==='crackers'?.9:.2;
    const dist=id==='crackers'?2.94:2.25;
    const x=player.x+dx*dist,z=player.z+dz*dist;
    const y=ground.height(x,z,player.y,.4,true);
    if(Math.abs(y-player.y)>.45 || ground.solid(x,z,y+.04,.52,true) ||
       ground.raycastSolid3D(player.x,player.y+.57,player.z,dx,0,dz,dist+span)<dist+span ||
       placed.some(q=>q.obj.position.distanceTo({x,y,z})<span+(q.id==='crackers'?1:.41))) return;
    const sample=(u,v)=>ground.height(x+dx*u-dz*v,z+dz*u+dx*v,y,.36,true);
    const slope=(sample(span,0)-sample(-span,0))/(2*span);
    const tilt=(sample(0,.18)-sample(0,-.18))/.36;
    if(Math.hypot(slope,tilt)>.18) return;
    for(const u of [-span,0,span]) for(const v of [-.18,.18]) {
      if(Math.abs(sample(u,v)-y-u*slope-v*tilt)>.018) return;
    }
    if(id==='crackers' && ground.raycastSolid3D(x,y+.08,z,dx,0,dz,1)<1) return;
    const headroom=id==='shell'?56:id==='butterfly'?18:id==='fountain'?6:.65;
    if(ground.raycastSolid3D(x,y+.05,z,0,1,0,headroom)<headroom) return;
    ghost.rotation.set(Math.atan(slope),-yaw,Math.atan(tilt),'YXZ');
    ghost.position.set(x,y,z);
    ghost.visible=true;
  }
  function smoke(p,size) {
    dust.emit(p,random()-.33,1+random(),random()-.5,0xbec3ce,size,1.8+random(),-.32,1,0,1);
  }
  function spray(p,n,speed,width,color,size,life) {
    for(let i=0;i<n;i++) {
      const a=random()*TAU, r=random()*width;
      spark(p,r*Math.sin(a),speed*(.35+random()*.65),r*Math.cos(a),i%4?color:white,size,life*(.6+random()*.4));
    }
  }
  // 平面花型朝向观赏者。近距离仰拍时心形和双环也有完整的轮廓。
  function burst(p,k,yaw,color) {
    const ca=Math.cos(yaw),sa=Math.sin(yaw);
    const elev=Math.atan2(p.y-player.y-1.5,Math.hypot(p.x-player.x,p.z-player.z));
    const ce=Math.cos(elev),se=Math.sin(elev);
    const willow=k===2, count=[310,94,154,168,252][k],layers=[3,12,8,2,2][k];
    for(let i=0;i<count;i++) {
      const a=TAU*i/count;
      const h=1-2*(i+.5)/count,r=Math.sqrt(1-h*h),phi=i*2.399963;
      let x=r*Math.cos(phi),y=h,z=r*Math.sin(phi);
      if(k===3) {
        x=Math.sin(a)**3;
        y=(13*Math.cos(a)-5*Math.cos(2*a)-2*Math.cos(3*a)-Math.cos(4*a))/16+.14;
        z=(random()-.5)*.025;
      } else if(k===4) {
        x=Math.cos(a);y=Math.sin(a)*(i%2?1:.47);z=i%2?0:Math.sin(a)*.88;
      }
      const speed=k===0?12+random()*4:willow?11+random()*5:14;
      const tint=willow || (k===4 && i%2)?gold:k===3?0xff144a:color;
      const end=willow?0xff972b:k===4 && i%2?0xff585c:palette[(k+2)%6];
      for(let j=0;j<layers;j++) {
        const u=speed*(1-j*(k>=3?.16:.057)), depth=z*ce+y*se;
        spark(p,(x*ca-depth*sa)*u,(y*ce-z*se)*u,(depth*ca+x*sa)*u,
          j===0?tint:j%5===0?white:j===1 && k>=3?gold:tint,
          j?.43:.96,(willow?3.4:2.1)+random()*.65,willow?9:3.4,willow?.84:.64,
          willow?.23:k>=3?.055:.13,0,-Infinity,j%3===0?end:0);
      }
    }
    spraySphere(p,130,6,white,.46,1.18);
    glow(p,color,54,.93);glow(p,white,13,.27);
    flash(p,color,10000,115);
    for(let i=0;i<10;i++) smoke(p,6);
    play(1.76,.8,154,39);play(.75,.48,1900,122);
    play(.75,.39,105,35,false);play(1.2,.22,720,82,true,.28);
  }
  function spraySphere(p,n,speed,color,size,life,tail=.028) {
    for(let i=0;i<n;i++) {
      const h=random()*2-1,a=random()*TAU,u=speed*(.36+random()*.64),r=Math.sqrt(1-h*h)*u;
      spark(p,r*Math.sin(a),h*u,r*Math.cos(a),i%5?color:white,size,life*(.52+random()*.48),5,1.3,tail);
    }
  }
  function fly(dt) {
    for(let i=shots.length-1;i>=0;i--) {
      const s=shots[i],{p,v,color}=s;
      if(s.echo) {
        s.life-=dt;
        if(s.life<=0) {
          spraySphere(p,152,8,s.echo,.55,1.34);
          glow(p,s.echo,35,.63);flash(p,s.echo,7200,110);
          play(.63,.42,750,65);shots.splice(i,1);
        }
        continue;
      }
      const step=Math.min(dt,s.life);
      const d=stepDir.copy(v).normalize(), dist=v.length()*step;
      const hit=s.bullet?ground.raycastSolid3D(p.x,p.y,p.z,d.x,d.y,d.z,dist):dist;
      const start=trailPoint.copy(p);
      p.addScaledVector(d,hit);
      if(!s.bullet) p.y-=.5*s.gravity*step*step;
      v.y-=s.gravity*step;
      s.life-=step;
      const n=Math.ceil(hit/(s.bullet?.14:.16));
      for(let j=0;j<n;j++) {
        start.lerp(p,1/(n-j));
        spark(start,random()-.5,-random(),random()-.5,color,s.bullet?.148:.4,s.bullet?.138:.57);
        if(s.bullet && random()<.27) spark(start,random()*2-1,-1,random()*2-1,gold,.105,.42,4,1,.076);
        if(!s.bullet) spark(start,0,-2,0,gold,.185,.26,6,1,.07);
      }
      spark(p,0,0,0,white,s.bullet?.235:.81,s.bullet?.033:.09);
      if(s.life<=0 || hit<dist || (s.bullet && p.y<ground.height(p.x,p.z))) {
        if(s.bullet) {
          spraySphere(p,56,7.8,color,.31,.78);
          spraySphere(p,14,3.7,gold,.19,.57);glow(p,color,5,.3);
          flash(p,color,44,13);
          play(.12,.07,1400,310);
          shots.splice(i,1);
        } else {
          burst(p,s.k,s.yaw,color);
          s.echo=s.k===2?gold:palette[(s.k+3)%6];s.life=.64;
        }
      }
    }
  }
  // 握点和射向均为世界坐标。模型局部 +Y 沿射向，枪身和枪口共用同一变换。
  function hand(frame,dt,active) {
    const id=api.current, item=items[id];
    if(!item?.held) return;
    const obj=item.model, wand=id==='sparkler';
    obj.visible=active && !api.ignition;
    if(!obj.visible) {hold(false);return;}
    api.recoil*=Math.exp(-dt*22);
    const fire=api.holding && time>=nextShot;
    if(fire && !wand) {api.recoil=1;barrel=(barrel+1)%6;}
    const dir=api.direction;
    if(frame.aim) dir.copy(frame.aim).normalize();
    else {
      dir.set(Math.sin(yaw),Math.tan(T.MathUtils.clamp(frame.pitch||0,-1.5,1.5))+(wand?.64:.17),-Math.cos(yaw)).normalize();
    }
    // 手臂已经按本帧后坐量摆好，握柄和枪口使用同一掌心锚点。
    const palm=frame.handGrip?.(frame.pitch,api.recoil,wand);
    if(palm) api.grip.copy(palm);
    else if(frame.grip) api.grip.copy(frame.grip);
    else if(frame.camera) {
      frame.camera.updateWorldMatrix(true,false);
      api.grip.set(.185,-.158,-.42).applyMatrix4(frame.camera.matrixWorld);
    } else {
      api.grip.set(player.x+.28*Math.cos(yaw)+.33*Math.sin(yaw),player.y+1.21,player.z+.28*Math.sin(yaw)-.33*Math.cos(yaw));
    }
    if(!palm) api.grip.addScaledVector(dir,-.05*api.recoil);
    obj.position.copy(api.grip);
    if(frame.orientation) obj.quaternion.copy(frame.orientation);
    else if(wand) obj.quaternion.setFromUnitVectors(up,dir);
    else obj.rotation.set(-Math.acos(dir.y),-yaw,0,'YXZ');
    const a=barrel*TAU/6, r=wand?0:.046;
    const tip=api.muzzle.set(r*Math.sin(a),item.y,wand?0:.086+r*Math.cos(a)).applyQuaternion(obj.quaternion).add(api.grip);
    if(!api.holding) return;
    if(wand) {
      const from=lastTip && lastTip.distanceTo(tip)<1.2?lastTip:tip.clone();
      const n=Math.ceil(dt*210);
      for(let j=0;j<n;j++) {
        from.lerp(tip,1/(n-j));
        const a=random()*TAU,s=Math.sin(a),c=Math.cos(a),r=.5+random()*1.6;
        spark(from,s*r,c*r,random()-.5,j%2?white:gold,.024,.24+random()*.11,4,2,.048);
        spark(from,0,.02,0,white,.021,.39,.45);
        if(random()<.19) {
          const fork=from.clone();
          fork.x+=s*.06;fork.y+=c*.06;
          for(const k of [-1,1]) spark(fork,.72*s+k*.38*c,.72*c-k*.38*s,0,white,.014,.157,4,2,.049);
        }
      }
      lastTip=from;
      if(fire) {glow(tip,gold,.32,.15);play(.29,.048,5500,8600);nextShot=time+.075;}
      flash(tip,gold,.54+random()*.29,2);
    } else if(fire) {
      const color=pick(),v=dir.clone().multiplyScalar(31);
      v.add(new V(Math.sin(a),0,Math.cos(a)).applyQuaternion(obj.quaternion).multiplyScalar(1.28));
      shots.push({p:tip.clone(),v,color,gravity:6,life:.83,bullet:true});
      spraySphere(tip,19,2.8,color,.057,.134);glow(tip,gold,.52,.09);
      flash(tip,gold,3.1,4);
      play(.13,.2,3100,490);play(.16,.13,246,58,false);
      nextShot=nextShot>time-.087?nextShot+.087:time+.087;
    }
  }
  // 起飞时延续蓄力末速度 46.5 rad/s。
  const spin=s=>s<.75?6*s+27*s*s:19.6875+(s-.75)*46.5;
  function burn(q,dt) {
    const {obj,fuse,id}=q, t=q.age+=dt;
    if(t<0) {
      spray(fuse,Math.ceil(dt*78),1.8,1.5,gold,.073,.23);
      flash(fuse,gold,.8,2);
      if(random()<dt*10) play(.13,.046,6400,3400);
      return false;
    }
    obj.getObjectByName('引信').visible=false;
    const p=obj.position.clone();
    if(id==='fountain') {
      p.y+=.38;
      const tint=[gold,0xff356f,0x29eaff,0xae64ff,gold][Math.min(4,Math.floor(t))];
      while(q.next<=t) {
        spray(p,7,10.6+1.5*Math.sin(4*t),3.2,tint,.15,1.51);
        spray(p,3,7,4.3,gold,.092,.85);
        if(q.index%13===0) {
          const bead=p.clone();
          bead.y+=.7+random()*2.8;bead.x+=random()*1.6-.8;bead.z+=random()-.5;
          spraySphere(bead,16,2.3,white,.1,.32);glow(bead,white,.88,.16);
          play(.09,.14,6700,710);
        }
        if(q.index++%6===0) {smoke(p,1.2);play(.32,.11,2400,5400);}
        q.next+=.014;
      }
      flash(p,tint,17+random()*9);
      return t>5;
    }
    if(id==='shell') {
      if(t>=q.next && q.index<5) {
        const k=q.index++,height=30+25*random(),life=1.32+height*.013;
        p.y+=.525;
        const a=k*TAU/5;
        p.x+=.142*Math.sin(a);p.z+=.142*Math.cos(a);
        // 逐步积分时补偿本帧的重力半步，弹道终点在发射面上方 30–55 m。
        const v=new V(0,height/life+9*life,0);
        shots.push({p,v,life,k,yaw:q.yaw,gravity:18,color:palette[k]});
        flash(p,gold,36);smoke(p,2.5);
        play(.24,.54,410,65);play(life,.108,620,2120,false);
        q.next+=1.65;
      }
      return q.index===5 && t>7.1;
    }
    if(id==='crackers') {
      while(q.next<=t && q.index<36) {
        obj.children[1].count-=2;
        obj.localToWorld(p.set(0,.05,.8225-q.index++*.047));
        spray(p,32,6,5,gold,.118,.39);glow(p,0xff7622,2.4,.145);spark(p,0,1.6,0,white,.62,.095);
        for(let j=0;j<21;j++) {
          const a=random()*TAU,u=random()*3.8;
          dust.emit(p,u*Math.cos(a),1+random()*5,u*Math.sin(a),j%3?red:0xff5744,.028+random()*.031,7+random()*4,10,1.13,.008,2,obj.position.y+.015);
        }
        smoke(p,1.15);flash(p,gold,8+random()*13,8);
        play(.21,.52,2600+random()*2100,280);play(.18,.44,340,75);
        q.next+=.048+random()*.078;
      }
      return q.index===36;
    }
    // 彩蝶原点固定在发射处，按燃烧时间求螺旋位置，低帧率下也连续采样翼尖。
    if(!q.origin) {
      q.origin=p.clone();
      q.height=12+random()*5;
    }
    const u=T.MathUtils.clamp((t-.75)/2.15,0,1);
    if(u>0) {
      if(t-dt<=.75) {
        play(1.85,.095,510,2390,false);
        play(1.8,.22,1300,6700);
      }
      const r=.86*Math.sin(Math.PI*u);
      const angle=u*TAU*2.35-q.yaw;
      p.copy(q.origin);
      p.x+=r*Math.sin(angle);p.z+=r*Math.cos(angle);
      p.y+=q.height*u*(.49+.51*u);
      // 从旧位置扫到新位置，连同旋翼外沿和机顶一起检查，遇檐在安全侧提前开花。
      const d=p.clone().sub(obj.position),dist=d.length();
      d.normalize();
      for(const [x,z] of [[0,0],[.2,0],[-.2,0],[0,.2],[0,-.2]]) {
        const a=obj.position;
        if(ground.raycastSolid3D(a.x+x,a.y+.13,a.z+z,d.x,d.y,d.z,dist+.1)<dist+.1 ||
           ground.raycastSolid3D(p.x+x,p.y+.1,p.z+z,0,1,0,.24)<.24) {
          blossom(a);return true;
        }
      }
      q.ice=false;
    }
    const tint=palette[Math.floor(t*4)%6],wing=new V();
    while(q.next<=t) {
      const a=spin(q.next)-q.yaw,c=Math.cos(a),s=Math.sin(a);
      const speed=u?2.1+random()*2:2+q.next*7;
      wing.copy(obj.position).lerp(p,1-(t-q.next)/dt);
      wing.y+=.135;
      for(const side of [-1,1]) {
        wing.x+=.18*s*side;wing.z+=.18*c*side;
        spark(wing,side*c*speed,u?-1.8:random()*2.4,-side*s*speed,side<0?tint:palette[(Math.floor(t*4)+3)%6],u?.29:.16,.64,u?2:8,2,.055);
        spark(wing,side*c*speed*.6,random()*(u?-2:1.9),-side*s*speed*.6,gold,u?.14:.075,.47,6,2,.08);
        wing.x-=.18*s*side;wing.z-=.18*c*side;
      }
      if(q.index++%24===0) {play(.18,.07,3700,1100);smoke(wing,u?.38:.65);}
      q.next+=.005;
    }
    obj.rotation.y=spin(t)-q.yaw;
    obj.position.copy(p);
    flash(p,tint,u?21:5,9);
    if(u===1) {blossom(p);return true;}
    return false;
  }
  function blossom(p) {
    for(let i=0;i<6;i++) spraySphere(p,53,6+i*.45,palette[i],.39,1.55,.095);
    spraySphere(p,66,3,gold,.26,1,.062);
    glow(p,0xf785ff,18,.61);
    flash(p,0xff91ba,880,38);play(.96,.54,540,76);play(.58,.3,125,42,false);
  }
  function update(dt,frame) {
    ({player,yaw}=frame);
    const active=frame.active!==false;
    time+=dt;
    light.intensity*=Math.exp(-dt*8);
    api.nearby=null;
    let nearest=1.55;
    const action=api.ignition;
    if(action) {
      action.elapsed+=dt;
      const q=action.item;
      if(action.elapsed-dt<.31 && action.elapsed>=.31) play(.083,.22,7600,2400);
      if(action.elapsed>=action.contact && q.age===null) {
        q.age=-q.delay+action.elapsed-action.contact-dt;
        play(.16,.18,4200,1700);
      }
      if(action.elapsed>=action.duration) api.ignition=null;
    }
    for(let i=placed.length-1;i>=0;i--) {
      const q=placed[i];
      if(q.ice && !ground.frozenLake) {
        if(api.ignition?.item===q) api.ignition=null;
        remove(i);
      } else if(q.age!==null) {
        if(burn(q,dt)) remove(i);
      } else if(active && !api.ignition && !items[api.current]?.held) {
        const d=q.fuse.distanceTo(player);
        if(d<nearest) {
          const dir=q.fuse.clone().sub(player);
          dir.y-=.85;
          const dist=dir.length();
          dir.normalize();
          if(ground.raycastSolid3D(player.x,player.y+.85,player.z,dir.x,dir.y,dir.z,dist)>=dist-.04) {
            nearest=d;api.nearby=q;
          }
        }
      }
    }
    aimPlacement(active);
    hand(frame,dt,active);
    fly(dt);
    stars.update(dt);dust.update(dt);
  }
  return api;
}
