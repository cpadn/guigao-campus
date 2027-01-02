import * as T from 'three';
import {mergeGeometries} from '../vendor/utils/BufferGeometryUtils.js';

export const SNOWMAN_OPTIONS={
  body:['双层','三层','胖萌'],hat:['红毛线帽','黑礼帽','虎头帽','无'],
  scarf:['大红','贵高蓝白','暖金','无'],nose:['胡萝卜','红圆鼻','树枝'],
  face:['煤球笑脸','弯弯眼','酷墨镜'],arms:['树枝','扫帚','小红灯笼','福字牌'],
  buttons:['煤球','金扣','无']
};

const V=T.Vector3, up=new V(0,1,0), rand=Math.random;
const {smoothstep,clamp}=T.MathUtils;
const ballGeo=new T.SphereGeometry(1,20,14);
const snowWhite=new T.MeshStandardMaterial({color:0xf2fbff,roughness:.93,emissive:0x19212b});

// 时间单位为秒。主控在移动和相机更新之后、灯光和烟花之前调用 update。
export function createSnow({scene,ground:g,model,player:p,camera}) {
  const group=new T.Group(), placed=[], balls=[];
  group.name='雪地互动';scene.add(group);
  const style=Object.fromEntries(Object.entries(SNOWMAN_OPTIONS).map(([k,v])=>[k,v[0]]));
  const api={group,placed,balls,style,enabled:false,amount:0,current:null,preview:null,
    charging:false,charge:0,throwTime:-1,hand:new V(),inHand:false,lastHit:null,
    setWeather,select,configure,hold,place,undo,clear,update,addShared,removeShared,spawnSharedBall,clearShared};
  const effects=snowEffects(group,g,camera,p),sound=snowAudio();
  api.unlockAudio=()=>sound.unlock();
  // 校园装配时跳过树木实体，直接测实际渲染的树干和分枝三角形。
  const trees=model.campus.children.filter(o=>/^(行道树|紫荆|垂柳|环湖垂柳|球形桂树)/.test(o.name));
  const ray=new T.Raycaster(), step=new V(), dir=new V();
  const onIce=v=>g.isOnFrozenLake(v.x,v.z) && Math.abs(v.y-g.waterHeight)<.06;
  function setWeather(on) {
    api.enabled=!!on;
    if(!on) select(null);
  }
  function weather(dt) {
    const previous=api.amount;
    api.amount=clamp(api.amount+(api.enabled?dt:-dt)*.55,0,1);
    // 刚起跳时保留冰的支撑直到落脚，飞行模式不参与回岸。
    if(!api.enabled && g.frozenLake && !p.flying && !p.grounded &&
       g.isOnFrozenLake(p.x,p.z) && Math.abs(p.support-g.waterHeight)<.06) {
      api.amount=Math.max(.53,api.amount);
    }
    // 按剩余积雪比例缩放，积雪未满时转晴也从当前高度开始融化。
    if(!api.enabled && api.amount<=.02 && placed.length) clear();
    if(api.amount!==previous) for(const man of placed) {
      const old=man.scale.y;
      const height=api.enabled?Math.min(1,old+(api.amount-previous)):old*api.amount/previous;
      const width=1+.22*(1-height);
      man.scale.set(width,height,width);
      if(Math.floor(old*8)>Math.floor(height*8)) effects.mist(man);
    }
    const freeze=g.frozenLake?api.amount>.52:api.amount>=.72;
    if(freeze===g.frozenLake) return;
    const rescue=!freeze && p.grounded && !p.flying && onIce(p) && Math.abs(p.support-g.waterHeight)<.06;
    g.frozenLake=freeze;
    if(!freeze) {
      p.onIce=false;
      effects.thaw();
      for(let i=placed.length-1;i>=0;i--) if(placed[i].userData.ice) remove(i);
      if(rescue) {
        const spot=g.findLandingSpot(p.x,p.y,p.z);
        p.x=spot.x;p.z=spot.z;p.y=p.viewY=p.support=p.fallPeakY=spot.y;
        p.vx=p.vz=p.vy=p.skateSpeed=0;
        return spot;
      }
    }
  }
  function select(id) {
    if(api.preview) discard(api.preview);
    api.current=api.enabled?id:null;
    api.preview=null;
    api.charging=api.inHand=false;api.charge=0;api.throwTime=-1;
    if(api.current==='snowman') {
      api.preview=makeSnowman(style,true);
      api.preview.visible=false;
      group.add(api.preview);
    }
  }
  function configure(changes) {
    Object.assign(style,changes);
    if(api.preview) select('snowman');
  }
  function preview(yaw) {
    const obj=api.preview;
    const dx=Math.sin(yaw),dz=-Math.cos(yaw),d=3.05;
    const x=p.x+dx*d,z=p.z+dz*d,y=g.height(x,z,p.y,.4,true);
    obj.position.set(x,y,z);obj.rotation.y=-yaw;
    obj.visible=p.grounded && Math.abs(y-p.y)<.46 && !g.solid(x,z,y+.06,1.9,true) &&
      g.raycastSolid3D(p.x,p.y+.65,p.z,dx,0,dz,d+.45)>=d+.45 &&
      g.raycastSolid3D(x,y+.05,z,0,1,0,2)>=2 &&
      !placed.some(m=>m.position.distanceTo(obj.position)<1.55) &&
      [[.38,0],[-.38,0],[0,.38],[0,-.38]].every(([u,v])=>Math.abs(g.height(x+u,z+v,y,.35,true)-y)<.085);
  }
  function place() {
    if(!api.preview?.visible) return null;
    if(api.network?.active()){api.network.placeSnowman(api.preview.position.toArray(),api.preview.quaternion.toArray(),{...style});api.preview.visible=false;return {pending:true};}
    const obj=makeSnowman(style,false);
    obj.position.copy(api.preview.position);obj.rotation.copy(api.preview.rotation);
    obj.updateMatrixWorld();
    obj.userData.ice=onIce(obj.position);
    group.add(obj);placed.push(obj);api.preview.visible=false;
    return obj;
  }
  function addShared(data){if(placed.some(o=>o.userData.netId===data.netId))return;const obj=makeSnowman(data.style,false);obj.position.fromArray(data.p);obj.quaternion.fromArray(data.q);obj.userData.netId=data.netId;obj.userData.owner=data.owner;obj.userData.ice=onIce(obj.position);obj.updateMatrixWorld();group.add(obj);placed.push(obj);}
  function removeShared(id){const i=placed.findIndex(o=>o.userData.netId===id);if(i>=0)remove(i);}
  function clearShared(){for(let i=placed.length-1;i>=0;i--)if(placed[i].userData.netId)remove(i);}
  function spawnSharedBall(p,v,owner){const mesh=new T.Mesh(ballGeo,snowWhite);mesh.scale.setScalar(.078);mesh.position.fromArray(p);group.add(mesh);balls.push({mesh,velocity:new V().fromArray(v),origin:mesh.position.clone(),owner});}
  function discard(obj) {group.remove(obj);obj.geometry.dispose();}
  function remove(i) {
    effects.detach(placed[i]);discard(placed[i]);placed.splice(i,1);
  }
  function undo() {if(api.network?.active()){const own=[...placed].reverse().find(o=>o.userData.owner===api.network.id());if(own)api.network.removeSnowman(own.userData.netId);return;}if(placed.length) remove(placed.length-1);}
  function clear() {while(placed.length) remove(placed.length-1);}
  api.clearOwned=()=>{if(api.network?.active()){for(const o of placed)if(o.userData.owner===api.network.id())api.network.removeSnowman(o.userData.netId);}else clear();};
  function hold(down) {
    if(api.current!=='snowball' || api.throwTime>=0 || api.charging===down) return;
    api.charging=down;
    if(down) sound.unlock();
    else api.throwTime=0;
  }
  function throwPose(dt,yaw,pitch,first) {
    if(api.charging) api.charge=Math.min(1,api.charge+dt/.92);
    const old=api.throwTime;
    if(old>=0) api.throwTime+=dt;
    const release=.16,t=api.throwTime;
    const swing=smoothstep(t,0,release),back=smoothstep(t,.25,.55);
    const q=api.charge*(1-swing), reach=swing*(1-back);
    const v=api.hand;
    if(first) {
      const h=Math.tan(camera.fov*Math.PI/360),d=.49-.09*q+.23*reach;
      v.set(d*h*Math.min(camera.aspect,1.64)*(.49+.15*q-.36*reach),
        d*h*(-.52+.23*q+.39*reach),-d).applyQuaternion(camera.quaternion).add(camera.position);
    } else {
      v.set(.34,1.25+.16*q,.18*q-.42-.28*reach).applyAxisAngle(up,-yaw).add(p);
    }
    const eye=first?camera.position:new V(p.x,p.y+p.eyeHeight,p.z);
    dir.subVectors(v,eye);
    const distance=dir.length();
    dir.normalize();
    const limit=g.raycastSolid3D(eye.x,eye.y,eye.z,dir.x,dir.y,dir.z,distance+.09);
    if(limit<distance+.09) v.copy(eye).addScaledVector(dir,Math.max(.16,limit-.09));
    api.inHand=t<release || t>=.55;
    if(old>=0 && old<release && t>=release) {
      const mesh=new T.Mesh(ballGeo,snowWhite);
      mesh.scale.setScalar(.078);mesh.position.copy(v);group.add(mesh);
      const speed=10+api.charge*17;
      const velocity=new V(Math.sin(yaw)*Math.cos(pitch),Math.sin(pitch),-Math.cos(yaw)*Math.cos(pitch));
      // 第三人称出手点偏右 34 cm，让近距离投掷同样穿过玩家正前方。
      velocity.multiplyScalar(first?9:6.5).add(eye).sub(v).normalize();
      velocity.multiplyScalar(speed);velocity.y+=1.8;
      balls.push({mesh,velocity,origin:eye.clone(),owner:api.network?.id()});if(api.network?.active())api.network.snowball(mesh.position.toArray(),velocity.toArray());api.charge=0;
      sound.play(.15,1450,410,.16);
    }
    if(t>=.55) api.throwTime=-1;
  }
  function fly(dt) {
    for(let i=balls.length-1;i>=0;i--) {
      const {mesh,velocity,origin}=balls[i],v=mesh.position;
      step.copy(velocity).multiplyScalar(dt);step.y-=4.905*dt*dt;velocity.y-=9.81*dt;
      // 首帧也扫过眼前到出手点这一段，避免贴近树干或墙面时穿过目标。
      if(origin) {
        step.add(v).sub(origin);v.copy(origin);balls[i].origin=null;
      }
      const len=step.length();
      if(!len) continue;
      dir.copy(step).normalize();
      let dist=g.raycastSolid3D(v.x,v.y,v.z,dir.x,dir.y,dir.z,len+.078);
      let kind=dist<len+.078?'solid':null;
      ray.set(v,dir);ray.far=dist;
      let hit=ray.intersectObjects(placed,true)[0];
      if(hit) {kind='snowman';dist=hit.distance;ray.far=dist;}
      const tree=ray.intersectObjects(trees,false)[0];
      if(tree) {hit=tree;kind='tree';dist=tree.distance;}
      let playerHit=null,hitCenter=null;
      if(api.network?.active()){for(const target of api.network.playerTargets()){if(target.id===balls[i].owner)continue;const center=new V(target.p[0],target.p[1]+(target.crouching?.65:.9),target.p[2]);const point=ray.ray.intersectSphere(new T.Sphere(center,.53),new V());if(point){const d=point.distanceTo(v);if(d<=len+.078&&d<dist){dist=d;kind='player';playerHit=target;hitCenter=center;}}}}
      // 由低冰面飞向高岸时，终点的地面可能已高于起点。沿本段找第一次穿过地形的位置。
      const floorAt=d=>g.height(v.x+d*dir.x,v.z+d*dir.z,v.y,0);
      if(v.y+step.y<=floorAt(len)) {
        let lo=0,hi=len;
        for(let j=0;j<10;j++) {
          const mid=(lo+hi)*.5;
          if(v.y+mid*dir.y>floorAt(mid)) lo=mid;else hi=mid;
        }
        if(hi<dist) {kind='ground';dist=hi;}
      }
      if(kind || v.y<-12) {
        v.addScaledVector(dir,dist);
        if(kind) {
          const normal=up.clone();
          if(kind==='solid') {
            // 对同一面做两个相邻采样，不改公共 BVH 的返回类型。
            const u=new V().crossVectors(dir,Math.abs(dir.y)>.9?new V(1,0,0):up).normalize();
            const w=new V().crossVectors(dir,u);
            for(const tangent of [u,w]) {
              tangent.multiplyScalar(.012);
              const o=v.clone().add(tangent).addScaledVector(dir,-.12);
              const d=g.raycastSolid3D(o.x,o.y,o.z,dir.x,dir.y,dir.z,.24);
              tangent.addScaledVector(dir,d-.12);
            }
            normal.crossVectors(w,u).normalize();
          } else if(kind==='ground') {
            const y=g.height(v.x,v.z,v.y+.02,0);
            if(y>v.y+.05) normal.set(-dir.x,0,-dir.z).normalize();
            else normal.set(y-g.height(v.x+.05,v.z,v.y+.02,0),.05,y-g.height(v.x,v.z+.05,v.y+.02,0)).normalize();
          } else if(kind==='player'){normal.copy(v).sub(hitCenter).normalize();api.network?.onSnowHit(playerHit);
          } else {
            const m=hit.object.matrixWorld.clone();
            if(hit.instanceId!==undefined) {
              const inst=new T.Matrix4();hit.object.getMatrixAt(hit.instanceId,inst);m.multiply(inst);
            }
            normal.copy(hit.face.normal).transformDirection(m);
          }
          if(normal.dot(dir)>0) normal.negate();
          effects.burst(v,normal,onIce(v),kind==='snowman'?placed.find(m=>m===hit.object||m===hit.object.parent):null);
          sound.play(.31,3700,160,.42/(1+.13*v.distanceTo(camera.position)));
          api.lastHit={kind,point:v.clone(),normal,target:hit?.object.name};
        }
        group.remove(mesh);balls.splice(i,1);
      } else v.add(step);
    }
  }
  function update(dt,{yaw,pitch=0,first=false,active=true}) {
    const shore=weather(dt);
    if(api.preview) {
      if(active) preview(yaw);
      else api.preview.visible=false;
    }
    if(active && api.current==='snowball') throwPose(dt,yaw,pitch,first);
    else {api.charging=api.inHand=false;api.charge=0;api.throwTime=-1;}
    fly(dt);
    effects.update(dt,api.amount,yaw);
    return shore;
  }
  return api;
}

// 雪人主体合批，每次更换配件只重建当前预览，已经落地的造型保持独立。
const snowBody=new T.MeshStandardMaterial({vertexColors:true,roughness:.84,emissive:0x0b0e12});
const ghost=snowBody.clone();
ghost.transparent=true;ghost.opacity=.56;ghost.depthWrite=false;
let fortune,contact;
function makeSnowman(s,preview) {
  const parts=[], white=0xf2fbff, ink=0x161e34, red=0xe11a35, wood=0x743c24, gold=0xffbd32;
  const fat=s.body==='胖萌',three=s.body==='三层';
  const base=fat?.595:three?.465:.51, belly=three?.365:base, by=three?1.015:base*.9;
  const r=fat?.39:three?.29:.334, y=by+belly+r*.69;
  function add(g,c,x,h,z) {
    g.translate(x,h,z);
    const tint=new T.Color(c),colors=new Float32Array(g.attributes.position.count*3);
    for(let i=0;i<colors.length;i+=3) tint.toArray(colors,i);
    g.setAttribute('color',new T.BufferAttribute(colors,3));parts.push(g);
  }
  const ball=(c,x,h,z,a,b=a,d=a)=>add(new T.SphereGeometry(1,a>.23?24:12,a>.23?16:8).scale(a,b,d),c,x,h,z);
  const tube=(c,x,h,z,a,b,t=a)=>add(new T.CylinderGeometry(t,a,b,24),c,x,h,z);
  function stick(c,start,end,width,tip=width) {
    const a=new V(...start),b=new V(...end),d=b.clone().sub(a);
    const g=new T.CylinderGeometry(tip,width,d.length(),10);
    g.applyQuaternion(new T.Quaternion().setFromUnitVectors(up,d.normalize()));
    add(g,c,...a.lerp(b,.5).toArray());
  }
  ball(white,0,base*.9,0,base);
  if(three) ball(white,0,by,0,belly);
  ball(white,0,y,0,r);
  const face=(x,h)=>Math.sqrt(Math.max(0,r*r-x*x-h*h));
  for(const side of [-1,1]) {
    const x=r*.38*side,h=.18*r,z=face(x,h);
    if(s.face==='酷墨镜') {
      ball(ink,x,y+h,z,.132,.086,.045);
      ball(0x658fb5,x-.038,y+h+.028,z+.038,.043,.009,.008);
      stick(ink,[0,y+h,z+.015],[x,y+h,z+.015],.018);
    } else if(s.face==='弯弯眼') {
      for(const k of [-1,1]) stick(ink,[x,y+h+.03,z+.006],[x+k*.044,y+h-.012,face(x+k*.044,h)],.013);
      ball(0xff8f86,x*1.38,y-.024,face(x*1.38,-.024),.045,.021,.019);
    } else {
      ball(ink,x,y+h,z,.034);
      ball(white,x-.01,y+h+.012,z+.031,.007);
    }
  }
  for(let i=-3;i<=3;i++) {
    const x=i*r*.138,h=r*(-.44+i*i*.019);
    ball(ink,x,y+h,face(x,h),.015);
  }
  if(s.nose==='红圆鼻') ball(red,0,y-.014,r,.061);
  else if(s.nose==='树枝') {
    stick(wood,[0,y-.02,r-.03],[.04,y+.018,r+.16],.024,.014);
    stick(wood,[.02,y,r+.09],[.07,y+.05,r+.12],.012,.006);
  } else stick(0xff7119,[0,y-.015,r-.012],[.035,y+.005,r+.21],.057,.006);
  const top=y+r*.65;
  if(s.hat==='黑礼帽') {
    tube(ink,0,top,0,r*1.19,.042);tube(ink,0,top+.14,0,r*.73,.275,r*.8);
    tube(red,0,top+.071,0,r*.763,.074);
    ball(gold,.096,top+.07,r*.714,.034);
  } else if(s.hat!=='无') {
    const tiger=s.hat==='虎头帽',c=tiger?0xff9422:red;
    ball(c,0,top+.016,0,r*.91,r*.69,r*.91);
    tube(tiger?gold:white,0,top,0,r*.954,.086);
    if(tiger) {
      for(const k of [-1,1]) {
        ball(c,r*.67*k,top+r*.47,0,.094);
        ball(ink,r*.67*k,top+r*.47,.06,.05);
        ball(white,r*.37*k,top+.102,r*.75,.052);
        ball(ink,r*.37*k,top+.102,r*.75+.039,.029);
      }
      for(let j=0;j<3;j++) stick(ink,[-.049,top+.066+j*.04,r*(.89-j*.052)],[.049,top+.066+j*.04,r*(.89-j*.052)],.009);
      stick(ink,[0,top+.059,r*.91],[0,top+.162,r*.78],.011);
    } else {
      ball(white,0,top+r*.69,0,.085);
      for(let i=0;i<24;i++) ball(0xffebe3,Math.sin(i*Math.PI/12)*r*.94,top,Math.cos(i*Math.PI/12)*r*.94,.015,.043,.015);
    }
  }
  if(s.scarf!=='无') {
    const c=s.scarf==='大红'?red:s.scarf==='暖金'?gold:0x1364be;
    const neck=y-r*.77;
    tube(c,0,neck,0,r*1.06,.14,r*.95);
    if(s.scarf==='贵高蓝白') tube(white,0,neck,0,r*1.026,.028);
    const x=-.14;
    stick(c,[x,neck,r*.92],[x,by+.12,belly-.01],.067);
    stick(c,[x,by+.12,belly-.01],[x-.025,by-.035,belly],.067);
    stick(white,[x-.015,by+.039,belly],[x-.02,by+.007,belly],.069);
  }
  if(s.buttons!=='无') for(const k of [-.42,-.095,.23]) {
    ball(s.buttons==='金扣'?gold:ink,0,by+k*belly,Math.sqrt(1-k*k)*belly,.036);
  }
  const reach=belly+.35, hand=by+.35;
  for(const k of [-1,1]) {
    stick(wood,[k*belly*.78,by+.05,0],[k*reach,hand,0],.035,.021);
    stick(wood,[k*(reach-.114),hand-.067,0],[k*(reach-.107),hand+.07,0],.019,.012);
    stick(wood,[k*(reach-.08),hand-.047,0],[k*(reach+.046),hand-.069,0],.016,.011);
  }
  if(s.arms==='扫帚') {
    tube(wood,reach,hand*.5+.12,0,.021,hand+.24);
    tube(0xd89341,reach,.161,0,.148,.32,.042);
    tube(red,reach,.262,0,.077,.042);
  } else if(s.arms==='小红灯笼') {
    tube(gold,reach,hand-.094,0,.012,.19);
    ball(red,reach,hand-.275,0,.155,.174,.155);
    for(const h of [.14,-.14]) tube(gold,reach,hand-.275+h,0,.096,.04);
    tube(gold,reach,hand-.53,0,.04,.17,.016);
  } else if(s.arms==='福字牌') {
    tube(wood,reach,hand-.022,0,.017,.276);
    add(new T.BoxGeometry(.292,.292,.036).rotateZ(Math.PI/4),gold,reach,hand+.295,0);
  }
  const obj=new T.Mesh(mergeGeometries(parts),preview?ghost:snowBody);
  obj.name=preview?'雪人预览':'雪人';
  obj.receiveShadow=true;
  if(!preview) {
    if(!contact) {
      const cv=document.createElement('canvas');cv.width=cv.height=64;
      const ctx=cv.getContext('2d'),gradient=ctx.createRadialGradient(32,32,0,32,32,32);
      gradient.addColorStop(0,'#1e3658');gradient.addColorStop(1,'transparent');
      ctx.fillStyle=gradient;ctx.fillRect(0,0,64,64);
      contact=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshBasicMaterial({
        map:new T.CanvasTexture(cv),transparent:true,opacity:.51,depthWrite:false
      }));
      contact.rotation.x=-Math.PI/2;contact.position.y=.006;
    }
    const shade=contact.clone();shade.scale.setScalar(base*2.9);shade.raycast=()=>{};
    obj.add(shade);
  }
  if(s.arms==='福字牌') {
    if(!fortune) {
      const cv=document.createElement('canvas');cv.width=cv.height=256;
      const ctx=cv.getContext('2d');
      ctx.fillStyle='#cc1021';ctx.fillRect(0,0,256,256);ctx.fillStyle='#ffdc76';
      ctx.translate(128,128);ctx.rotate(Math.PI/4);
      ctx.font='bold 166px KaiTi,serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText('福',0,7);
      const map=new T.CanvasTexture(cv);map.colorSpace=T.SRGBColorSpace;
      fortune=new T.Mesh(new T.PlaneGeometry(.27,.27),new T.MeshBasicMaterial({map}));
    }
    const sign=fortune.clone();
    sign.position.set(reach,hand+.295,.021);sign.rotation.z=Math.PI/4;
    obj.add(sign);
  }
  return obj;
}

// 三个随视点平移的雪区，用世界坐标回卷，转头时雪花不跟着屏幕转。
function snowfall(parent) {
  const points=[];
  for(const [width,count] of [[12,1100],[34,3700],[90,9400]]) {
    for(let i=0;i<count;i++) points.push(rand(),rand(),rand(),width);
  }
  const data=new T.InterleavedBuffer(new Float32Array(points),4),g=new T.BufferGeometry();
  g.setAttribute('position',new T.InterleavedBufferAttribute(data,3,0));
  g.setAttribute('width',new T.InterleavedBufferAttribute(data,1,3));
  const uniforms={time:{value:0},amount:{value:0}};
  const snow=new T.Points(g,new T.ShaderMaterial({
    uniforms,transparent:true,depthWrite:false,
    vertexShader:`
      attribute float width;
      uniform float time,amount;
      varying float alpha;
      void main(){
        float n=fract(position.x*374.7+position.z*50.);
        vec3 span=vec3(width,width*.62,width);
        float t=time*(.63+n*.6);
        vec3 p=position*span+vec3(.48*t+.38*sin(t*1.5+position.y*36.),-1.47*t,.21*sin(t*2.+n*30.));
        p=mod(p-cameraPosition+span*.5,span)-span*.5;
        vec4 view=viewMatrix*vec4(cameraPosition+p,1.);
        gl_Position=projectionMatrix*view;
        float d=length(p/span);
        alpha=amount*(.46+.52*n)*smoothstep(.36,1.5,-view.z)*(1.-smoothstep(.38,.56,d));
        gl_PointSize=clamp((8.+19.*n)/max(.3,-view.z),1.65,12.);
      }`,
    fragmentShader:`
      varying float alpha;
      void main() {
        vec2 d=gl_PointCoord-.5;
        gl_FragColor=vec4(.94,.98,1.,alpha*(1.-smoothstep(.14,.50,length(d))));
      }`
  }));
  snow.frustumCulled=false;snow.name='飘雪';parent.add(snow);
  return (dt,amount)=>{
    uniforms.time.value+=dt;uniforms.amount.value=amount;snow.visible=amount>.002;
  };
}
function snowEffects(parent,g,camera,p) {
  const fall=snowfall(parent),marks=[],chips=[],plane=new T.PlaneGeometry(),axis=new V(0,0,1);
  const chunk=new T.DodecahedronGeometry(1);
  const last=new V(),side=new V(),mid=new V();
  let foot=1,tracking=false,skating=false;
  function texture(paint) {
    const cv=document.createElement('canvas');cv.width=cv.height=128;
    const ctx=cv.getContext('2d');ctx.fillStyle='white';paint(ctx);
    return new T.CanvasTexture(cv);
  }
  const print=texture(c=>{
    for(const [y,h] of [[42,38],[99,21]]) {
      c.beginPath();c.ellipse(64,y,46,h,0,0,Math.PI*2);c.fill();
    }
    for(let j=18;j<120;j+=11) c.clearRect(24,j,80,3);
  });
  const splat=texture(c=>{
    for(let i=0;i<54;i++) {
      const a=rand()*Math.PI*2,d=rand()*55;
      c.beginPath();c.arc(64+d*Math.cos(a),64+d*Math.sin(a),1+(57-d)*rand()*.47,0,Math.PI*2);c.fill();
    }
  });
  const mist=texture(c=>{
    const r=c.createRadialGradient(64,64,0,64,64,64);r.addColorStop(0,'white');r.addColorStop(1,'transparent');
    c.fillStyle=r;c.fillRect(0,0,128,128);
  });
  function mark(at,n,w,h,angle,map,ice,owner) {
    const hit=map===splat;
    const mat=new T.MeshBasicMaterial({map,color:hit?0xffffff:0x395379,transparent:true,
      depthWrite:false,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2});
    const m=new T.Mesh(plane,mat);
    m.name=hit?'雪溅':map?'脚印':'轮辙';
    m.position.copy(at).addScaledVector(n,.009);m.scale.set(w,h,1);
    m.quaternion.setFromUnitVectors(axis,n);m.rotateZ(angle);
    if(owner) {owner.attach(m);m.raycast=()=>{};}
    else parent.add(m);
    marks.push({m,ice,owner,age:0,life:hit?15:map?9:5,opacity:hit?.95:.51});
  }
  function puff(at,hit,owner) {
    const m=hit?new T.Mesh(chunk,snowWhite):new T.Sprite(new T.SpriteMaterial({map:mist,depthWrite:false}));
    m.position.copy(at);
    const v=new V(rand()-.5,rand()*.86+.18,rand()-.5).multiplyScalar(hit?3.4:1.35);
    const life=hit?.29+rand()*.29:.31+rand()*.23;
    chips.push({m,v,hit,owner,age:0,life,r:hit?.022+rand()*.048:.19+rand()*.33});
    parent.add(m);
  }
  function burst(at,n,ice,owner) {
    mark(at,n,.49,.49,rand()*6,splat,ice,owner);
    for(let i=0;i<33;i++) puff(at,i<22);
  }
  function meltMist(man) {
    mid.copy(man.position);
    mid.x+=rand()-.5;mid.z+=rand()-.5;
    mid.y+=man.scale.y*(.25+rand());
    puff(mid,false,man);
  }
  function clean(thaw=false,owner=null) {
    for(let i=marks.length-1;i>=0;i--) {
      const {m,age,life,ice}=marks[i];
      if(age>=life || (thaw && ice) || (owner && marks[i].owner===owner)) {
        m.removeFromParent();m.material.dispose();marks.splice(i,1);
      }
    }
  }
  function track(yaw) {
    const dx=p.x-last.x,dz=p.z-last.z,d=Math.hypot(dx,dz);
    if(tracking && skating===p.skating && d<2.1) {
      if(d<(p.skating?.32:p.sprinting?.99:.67)) return;
      const angle=p.skating?p.skateHeading+p.driftAngle:yaw;
      side.set(Math.cos(angle),0,Math.sin(angle));
      foot=-foot;
      for(const k of (p.skating?[-1,1]:[foot])) {
        mid.copy(p);
        if(p.skating) mid.lerp(last,.5);
        mid.addScaledVector(side,k*(p.skating?.084:.104));
        const y=g.height(mid.x,mid.z,mid.y,.22,true);
        if(Math.abs(y-mid.y)>.18) continue;
        mid.y=y;
        const sample=(x,z)=>clamp(y-g.height(mid.x+x,mid.z+z,y,.23,true),-.1,.1);
        const normal=new V(sample(.1,0),.1,sample(0,.1)).normalize();
        const ice=g.isOnFrozenLake(mid.x,mid.z) && Math.abs(y-g.waterHeight)<.06;
        if(p.skating) mark(mid,normal,.028,d+.024,-Math.atan2(-dx,-dz),null,ice);
        else mark(mid,normal,.134,.277,-angle-.1*k,print,ice);
        puff(mid,false);
      }
    }
    tracking=true;skating=p.skating;last.copy(p);
  }
  function update(dt,amount,yaw) {
    if(!amount && !marks.length && !chips.length) {fall(dt,0);tracking=false;return;}
    const c=camera.position,open=(x,y,z)=>g.raycastSolid3D(x,y,z,0,1,0,45)>=45;
    fall(dt,open(c.x,c.y,c.z)?amount:0);
    if(amount>.24 && p.grounded && !p.flying && open(p.x,p.y+.15,p.z)) track(yaw);
    else tracking=false;
    for(const q of marks) {
      q.age+=dt;
      q.m.material.opacity=q.opacity*amount*(1-smoothstep(q.age,q.life*.38,q.life));
      if(!amount) q.age=q.life;
    }
    clean();
    for(let i=chips.length-1;i>=0;i--) {
      const q=chips[i],{m,v,hit}=q;
      q.age+=dt;
      if(q.age>=q.life || (q.owner && !q.owner.parent)) {
        parent.remove(m);if(!hit)m.material.dispose();chips.splice(i,1);continue;
      }
      const t=q.age/q.life;
      v.y-=dt*(hit?10:1.35);m.position.addScaledVector(v,dt);
      m.scale.setScalar(q.r*(hit?1-t:.5+t));
      if(!hit) m.material.opacity=.81*(1-t);
    }
  }
  return {burst,update,mist:meltMist,thaw:()=>clean(true),detach:owner=>clean(false,owner)};
}
function snowAudio() {
  let ctx,noise;
  return {
    unlock() {
      if(!ctx) {
        ctx=new AudioContext();
        noise=ctx.createBuffer(1,ctx.sampleRate*.4,ctx.sampleRate);
        const a=noise.getChannelData(0);
        for(let i=0;i<a.length;i++) a[i]=rand()*2-1;
      }
      if(ctx.state==='suspended') ctx.resume();
    },
    play(duration,hz,end,level) {
      if(!ctx||ctx.state!=='running')return;
      const t=ctx.currentTime,b=ctx.createBufferSource(),f=ctx.createBiquadFilter(),amp=ctx.createGain();
      b.buffer=noise;f.type='lowpass';f.frequency.setValueAtTime(hz,t);
      f.frequency.exponentialRampToValueAtTime(end,t+duration);
      amp.gain.setValueAtTime(0,t);amp.gain.linearRampToValueAtTime(level,t+.012);
      amp.gain.exponentialRampToValueAtTime(.0001,t+duration);
      b.connect(f).connect(amp).connect(ctx.destination);b.start(t,0,duration);
    }
  };
}
