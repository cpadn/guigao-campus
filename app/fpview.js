import * as T from 'three';
import {RoundedBoxGeometry} from '../vendor/geometries/RoundedBoxGeometry.js';

const V=T.Vector3,up=new V(0,1,0),{smoothstep,clamp,lerp}=T.MathUtils;
const cloth=(color,metalness=0)=>new T.MeshStandardMaterial({
  color,roughness:metalness?.29:.78,metalness,emissive:color,emissiveIntensity:.095
});
const white=cloth(0xfaf7ef),skin=cloth(0xe9a582),nail=cloth(0xffd4bc);
skin.emissiveIntensity=.145;nail.emissiveIntensity=.17;
const shaded=skin.clone();shaded.vertexColors=true;
nail.roughness=.38;
const navy=cloth(0x192d4e),denim=cloth(0x25395a),black=cloth(0x192033);
const steel=cloth(0xb0c5d5,.82),brass=cloth(0xffbe55,.75);
const sphere=new T.SphereGeometry(1,18,12);
function group(parent,x=0,y=0,z=0) {
  const g=new T.Group();parent.add(g);g.position.set(x,y,z);return g;
}
function mesh(parent,geo,mat,x,y,z) {
  const m=new T.Mesh(geo,mat);parent.add(m);m.position.set(x,y,z);return m;
}
function box(parent,mat,x,y,z,w,h,d,r=.005) {
  return mesh(parent,new RoundedBoxGeometry(w,h,d,2,r),mat,x,y,z);
}
function oval(parent,mat,x,y,z,w,h,d) {
  const m=mesh(parent,sphere,mat,x,y,z);m.scale.set(w,h,d);return m;
}
function rod(parent,mat,top,base=top) {
  return mesh(parent,new T.CylinderGeometry(top,base,1,16),mat,0,0,0);
}
function join(m,a,b) {
  m.position.lerpVectors(a,b,.5);
  m.scale.y=a.distanceTo(b);
  m.quaternion.setFromUnitVectors(up,delta.subVectors(b,a).normalize());
}
const delta=new V();
function link(parent,mat,r,a,b) {
  join(rod(parent,mat,r),new V(...a),new V(...b));
}

// 由连续的椭圆截面塑形。轴向为 -Z，第四列控制指节与指腹的暖色。
function contours(rows,fold=0) {
  const geo=new T.BufferGeometry(),positions=[],rgb=[],index=[],n=24;
  for(const [z,w,h,flush=0] of rows) {
    const base=positions.length/3;
    for(let j=0;j<n;j++) {
      const a=j*Math.PI*2/n,k=1+fold*Math.sin(a*8+z*4);
      positions.push(w*k*Math.cos(a),h*k*Math.sin(a),-z);
      rgb.push(1,1-.28*flush,1-.31*flush);
      const i=base+j,b=base+(j+1)%n;
      if(base) index.push(i-n,i,b-n,b-n,i,b);
    }
  }
  geo.setAttribute('position',new T.Float32BufferAttribute(positions,3));
  geo.setAttribute('color',new T.Float32BufferAttribute(rgb,3));
  geo.setIndex(index);geo.computeVertexNormals();
  return geo;
}
const palmGeo=contours([
  [-.073,0,0],[-.063,.022,.015],[-.055,.031,.02],[-.03,.037,.022],[-.008,.042,.021],
  [.017,.043,.017,.14],[.031,.04,.014,.37],[.039,.031,.009,.45],[.043,0,0]
]);
const boneGeo=contours([
  [-.32,0,0,.62],[-.24,.78,.79,.58],[-.08,1,1,.43],[.09,1,1.02,.31],
  [.35,.93,.96,.08],[.64,.89,.91,.19],[.89,.94,.96,.51],[1,.94,.94,.59],
  [1.18,.63,.62,.53],[1.25,0,0,.48]
]);
const tipGeo=contours([
  [-.34,0,0,.41],[-.21,.91,.92,.48],[0,1,1,.34],[.39,.97,.96,.18],
  [.74,.89,.91,.51],[.94,.72,.76,.72],[1.08,.49,.54,.81],[1.15,0,0,.8]
]);
const forearmGeo=contours([[-.055,0,0],[0,.027,.019],[.1,.029,.022],[.39,.031,.024],[.8,.034,.027],[1,.035,.028]]);
const fabricGeo=contours([[0,.036,.028],[0,.046,.04],[.05,.053,.045],[.09,.05,.043],[.14,.057,.047],
  [.22,.053,.046],[.33,.058,.051],[.54,.062,.054],[1,.075,.067]],.04);
const ribGeo=contours([[0,.023,.017],[0,.038,.031],[.07,.043,.035],[.17,.042,.035],
  [.81,.046,.039],[.9,.049,.04],[1,.048,.04],[1,.032,.025]],.025);
const accentGeo=contours([[0,.046,.039],[.17,.047,.04],[.9,.047,.04],[1,.046,.039]],.025);
const forward=new V(0,0,-1);
const schoolPolo=id=>id==='girl_1'||id==='man_1';
function arm(parent,side,sleeve,trim) {
  const mirror=group(parent);mirror.scale.x=side;
  const palm=group(mirror),fingers=[];
  palm.name=side<0?'左手':'右手';
  mesh(palm,palmGeo,shaded,0,0,0);
  oval(palm,skin,-.019,-.011,.012,.022,.017,.04).rotation.y=-.36;
  oval(palm,skin,.024,-.009,.005,.018,.011,.034).rotation.y=.22;
  function phalanx(parent,r,l,tip=false) {
    const bone=mesh(parent,tip?tipGeo:boneGeo,shaded,0,0,0);
    bone.scale.set(r,r,l);
    if(tip) {
      const plate=oval(parent,nail,0,.91*r,-l*.59,r*.67,r*.117,l*.36);
      plate.rotation.x=-.13;
    }
    return bone;
  }
  for(let i=0;i<4;i++) {
    const x=(i-1.5)*.0205,z=[-.029,-.034,-.031,-.022][i],r=[.0105,.0106,.0099,.0091][i];
    const l=[.039,.042,.039,.032][i];
    const a=group(palm,x,0,z),b=group(a,0,0,-l),c=group(b,0,0,-l*.63);
    oval(palm,skin,x,.007,z+.004,r*1.04,.009,.014);
    phalanx(a,r,l);phalanx(b,r*.94,l*.63);phalanx(c,r*.87,l*.47,true);
    fingers.push({a,b,c});
  }
  const thumb=[group(palm),group(palm),group(palm)];
  thumb[2].name='拇指末节';
  const thumbBones=thumb.map((g,i)=>phalanx(g,.015-i*.0017,.03,i===2));
  const base=new V(-.016,-.002,.032),joint=new V(),hinge=new V(),pad=new V();
  const basis=new T.Matrix4(),X=new V(),Y=new V(),Z=new V();
  function thumbBone(i,a,b) {
    const bone=thumb[i];
    bone.position.copy(a);
    Z.subVectors(a,b);thumbBones[i].scale.z=Z.length();Z.normalize();
    X.crossVectors(Y,Z).normalize();Y.crossVectors(Z,X);
    bone.quaternion.setFromRotationMatrix(basis.makeBasis(X,Y,Z));
  }
  const forearm=mesh(mirror,forearmGeo,skin,0,0,0),coat=mesh(mirror,fabricGeo,sleeve,0,0,0);
  const cuff=mesh(mirror,ribGeo,trim,0,0,0),stripe=mesh(mirror,accentGeo,white,0,0,0);
  const watch=group(mirror);watch.name='腕表';
  mesh(watch,new T.CylinderGeometry(.035,.035,.021,32),navy,0,0,0).scale.z=.83;
  for(const [r,h,z,m] of [[.021,.008,.028,steel],[.018,.002,.033,black]]) {
    mesh(watch,new T.CylinderGeometry(r,r,h,32),m,0,0,z).rotation.x=Math.PI/2;
  }
  for(let i=0;i<12;i++) {
    const a=i*Math.PI/6;
    box(watch,i%3?white:brass,.015*Math.sin(a),.015*Math.cos(a),.034,.001,.003,.0008).rotation.z=-a;
  }
  link(watch,white,.0009,[0,0,.035],[.01,.008,.035]);
  link(watch,brass,.001,[0,0,.035],[-.007,.004,.035]);
  const carpus=oval(mirror,skin,0,0,0,.029,.023,.026);
  const wrist=new V(),elbow=new V(),path=new V();
  function dress(part,from,len) {
    part.position.copy(wrist).addScaledVector(path,from);
    part.quaternion.copy(forearm.quaternion);part.scale.z=len;
  }
  return function pose(pos,rotation,bend,outfit,spread,grip=0,strike=0,scale=1) {
    palm.position.set(side*pos.x,pos.y,pos.z);
    palm.quaternion.copy(rotation);palm.scale.setScalar(scale);
    for(let i=0;i<4;i++) {
      const {a,b,c}=fingers[i],curl=bend*(.93+i*.046);
      a.rotation.set(-curl*.69,(1.5-i)*(.116-.093*Math.min(1,curl)),(1.5-i)*.027,'YXZ');
      b.rotation.x=-curl*1.04;c.rotation.x=-curl*.79;
    }
    // 拇指单独对掌，末节可以沿轮缘向下擦动。
    if(grip) {
      joint.set(-.029,-.019,.028);
      hinge.set(-.031-.02*strike,-.039+.008*strike,.022);
      pad.set(-.024-.052*strike,-grip,.009-.018*strike);
      Y.set(-.3,0,1);
    } else {
      joint.set(-.036,-.011,.012);
      hinge.set(-.054,-.017-bend*.022,-.008);
      pad.set(-.064+bend*.024,-.021-bend*.034,-.034);
      Y.set(-.85,.5,.18);
    }
    thumbBone(0,base,joint);thumbBone(1,joint,hinge);thumbBone(2,hinge,pad);
    const nail=thumb[2].children[1],length=thumbBones[2].scale.z;
    nail.position.z=-.6*length;nail.scale.z=Math.min(.009,length*.34);
    wrist.set(0,0,.047*scale).applyQuaternion(rotation).add(palm.position);
    carpus.position.copy(wrist);carpus.quaternion.copy(rotation);
    elbow.set(spread,-.316,-.159);
    path.subVectors(elbow,wrist);
    const len=path.length(),daily=outfit==='daily';
    path.normalize();
    const shortSleeve=outfit==='summer'||schoolPolo(outfit);
    const edge=Math.min(len*.72,shortSleeve?.112:daily?.078:.038);
    const hem=Math.min((len-edge)*.46,shortSleeve?.019:.043);
    forearm.quaternion.setFromUnitVectors(forward,path);
    dress(forearm,0,edge+.007);dress(cuff,edge,hem);
    dress(stripe,edge+hem*.54,hem*.17);dress(coat,edge+hem,len-edge-hem);
    watch.visible=daily && side<0;
    if(watch.visible) {
      // 表盘沿腕带法线朝外，随前臂俯仰。
      X.set(path.y,-path.x,0).normalize();Z.crossVectors(X,path);
      watch.position.copy(wrist).addScaledVector(path,.044).addScaledVector(Z,.007);
      watch.quaternion.setFromRotationMatrix(basis.makeBasis(X,path,Z));
    }
  };
}

function lighter(parent) {
  const body=group(parent),lid=group(body,-.036,.047,0);
  body.name='打火机';lid.name='机盖';
  box(body,steel,0,-.005,0,.071,.106,.039,.008);
  box(body,brass,0,-.009,.02,.047,.049,.002);
  box(body,navy,0,-.009,.022,.04,.042,.002);
  // 盖子绕侧铰链打开。
  box(lid,steel,.036,.022,0,.072,.046,.04,.007);
  box(lid,black,.036,0,0,.059,.004,.031);
  mesh(body,new T.CylinderGeometry(.007,.007,.047,12),brass,-.035,.046,0).rotation.x=Math.PI/2;
  box(body,steel,-.009,.066,0,.036,.043,.028,.003);
  for(let i=0;i<3;i++) for(let j=0;j<2;j++) {
    oval(body,black,-.02+i*.011,.061+j*.014,.014,.0037,.0037,.001);
  }
  const wheel=group(body,.021,.067,0);wheel.name='打火轮';
  mesh(wheel,new T.CylinderGeometry(.011,.011,.024,24),black,0,0,0).rotation.x=Math.PI/2;
  for(let i=0;i<12;i++) {
    const a=i*Math.PI/6;
    box(wheel,steel,.0107*Math.cos(a),.0107*Math.sin(a),0,.002,.002,.024,.0006).rotation.z=a;
  }
  mesh(wheel,new T.CylinderGeometry(.004,.004,.026,12),brass,0,0,0).rotation.x=Math.PI/2;
  const flint=group(body,.014,.074,.01);flint.name='打火石火花';
  const hot=new T.MeshBasicMaterial({color:0xffed97,toneMapped:false});
  for(let i=0;i<13;i++) oval(flint,hot,0,0,0,.001,.007,.001);
  const flame=group(body,-.009,.087,0);
  flame.name='火焰';
  for(const [color,r,h,z] of [[0xff6a0b,.016,.068,0],[0xffea70,.011,.047,.008],[0x358aff,.008,.025,.016],[0xbcefff,.004,.014,.021]]) {
    const mat=new T.MeshBasicMaterial({color,toneMapped:false});
    const profile=[[0,-.06],[.8,0],[1,.2],[.86,.36],[.47,.58],[.24,.77],[0,1]];
    const fire=new T.LatheGeometry(profile.map(([w,v])=>new T.Vector2(w*r,v*h)),20);
    const pos=fire.attributes.position;
    for(let i=0;i<pos.count;i++) {
      const u=pos.getY(i)/h;
      pos.setX(i,pos.getX(i)+r*.21*Math.sin(u*6)*Math.sin(u*Math.PI));
    }
    mesh(flame,fire,mat,0,0,z);
  }
  const light=new T.PointLight(0xff892b,0,.53,2);
  light.position.set(0,.124,.04);body.add(light);
  return {body,lid,flame,light,wheel,flint};
}

function leg(parent,side) {
  const foot=group(parent),upper=rod(parent,denim,.094,.073),lower=rod(parent,denim,.072,.043);
  foot.name=side<0?'左脚':'右脚';
  const kneecap=oval(parent,denim,0,0,0,.082,.085,.082);
  box(foot,black,0,.012,-.028,.109,.024,.25,.011);
  box(foot,white,0,.029,-.028,.112,.026,.252,.012);
  box(foot,white,0,.061,-.02,.105,.069,.225,.029);
  oval(foot,white,0,.053,-.104,.053,.034,.052);
  box(foot,navy,0,.079,.049,.106,.052,.075,.02);
  for(let i=0;i<4;i++) box(foot,navy,0,.096,-.045-i*.014,.063,.005,.006,.002);
  for(const k of [-1,1]) box(foot,navy,k*.052,.064,-.025,.006,.014,.081).rotation.x=.29;
  const hip=new V(),ankle=new V(),knee=new V();
  return {foot,pose(yaw,bend,skate) {
    ankle.set(0,.074,0).applyQuaternion(foot.quaternion).add(foot.position);
    const x=ankle.x*Math.cos(yaw)+ankle.z*Math.sin(yaw);
    const outside=skate?clamp(14*x+side,-1,1):side;
    hip.set(outside*(skate?.25:.16),.83-bend,.57).applyAxisAngle(up,-yaw);
    knee.set(outside*(skate?.157:.112),.458-bend*.57,skate?.233:.14-bend*.32).applyAxisAngle(up,-yaw);
    knee.x+=ankle.x*.79;knee.z+=ankle.z*.79;knee.y+=ankle.y*.5;
    kneecap.position.copy(knee);join(upper,knee,hip);join(lower,ankle,knee);
  }};
}

// 原角色仍由 followCamera 控制显隐，第一人称只借用滑板层级与脚位，不复制头颈或手持烟花。
export function createFPView({scene,camera,player:p,avatar,ground},snow,fw) {
  const root=group(scene),hands=group(root),legs=group(root);
  root.name='第一人称';root.visible=false;
  const sleeve=cloth(0x3469be),trim=cloth(0x153b78);
  const left=arm(hands,-1,sleeve,trim),right=arm(hands,1,sleeve,trim);
  const snowGeo=new T.IcosahedronGeometry(.078,16);
  const points=snowGeo.attributes.position;
  for(let i=0;i<points.count;i++) {
    const x=points.getX(i),y=points.getY(i),z=points.getZ(i);
    const k=1+.016*Math.cos(x*210+y*57)*Math.sin(z*164-x*82);
    points.setXYZ(i,x*k,y*k,z*k);
  }

  const ball=mesh(hands,snowGeo,cloth(0xeaf6ff),0,0,0);
  const bballC=document.createElement('canvas');bballC.width=256;bballC.height=128;
  const bctx=bballC.getContext('2d');bctx.fillStyle='#d45a1e';bctx.fillRect(0,0,256,128);
  bctx.strokeStyle='#191513';bctx.lineWidth=4;bctx.beginPath();bctx.moveTo(0,64);bctx.lineTo(256,64);
  bctx.moveTo(64,0);bctx.lineTo(64,128);bctx.moveTo(192,0);bctx.lineTo(192,128);bctx.stroke();
  const bballTex=new T.CanvasTexture(bballC);bballTex.colorSpace=T.SRGBColorSpace;
  const fpBall=mesh(hands,new T.SphereGeometry(.112,24,18),new T.MeshStandardMaterial({map:bballTex,roughness:.62,metalness:.04}),0,0,0);
  fpBall.name='第一人称篮球';fpBall.visible=false;
  const zip=lighter(hands),flash=group(hands);
  ball.name='掌中雪球';flash.name='枪口火光';
  for(const [c,r,h] of [[0xff8b24,.034,.146],[0xfff9bc,.028,.083]]) {
    mesh(flash,new T.ConeGeometry(r,h,9),new T.MeshBasicMaterial({color:c,toneMapped:false}),0,h*.5,0);
  }
  const feet=[leg(legs,-1),leg(legs,1)];
  const boardSource=avatar.model.children.find(o=>o.children[0]?.children[0]?.type==='Object3D' &&
    o.children[0].children[1]?.type==='Object3D');
  const board=boardSource.clone(),deck=board.children[0],boardYaw=group(legs);
  deck.name='第一人称滑板';
  boardYaw.add(board);
  board.visible=true;
  const boardMatrix=new T.Matrix4();
  for(const x of [-.054,.054]) for(const z of [-.235,-.185,.185,.235]) {
    oval(deck,steel,x,.081,z,.006,.002,.006);
  }
  // 反射相机使用 0、1 层，单独的手脚层只对玩家相机可见。
  root.traverse(o=>o.layers.set(2));camera.layers.enable(2);
  const tools={grip:new V(),aim:new V(),orientation:new T.Quaternion()};
  const L=new V(),R=new V(),target=new V(),local=new T.Quaternion(),rot=new T.Euler();
  const lq=new T.Quaternion(),rq=new T.Quaternion(),tip=new V();
  const localGrip=new T.Quaternion().setFromAxisAngle(forward,Math.PI/2);
  const rearGrip=new T.Quaternion().setFromEuler(new T.Euler(Math.PI/2,0,-Math.PI/2,'XYZ'));
  let time=0,gait=0,placing=0,lastPlaced=0;
  const setVisible=visible=>{root.visible=visible;};
  function clearance(v,d) {
    const c=camera.position;
    target.copy(v).applyQuaternion(camera.quaternion).normalize();
    return ground.raycastSolid3D(c.x,c.y,c.z,target.x,target.y,target.z,d);
  }
  function prepare(frame) {
    if(!frame.first || frame.active===false || !['sparkler','gatling'].includes(fw.current)) return frame;
    const wand=fw.current==='sparkler',h=Math.tan(camera.fov*Math.PI/360);
    const a=time*2.5,sweep=Math.sin(a),lift=Math.sin(2*a);
    const x=Math.min(.194,h*camera.aspect*.25);
    if(wand) {
      tools.grip.set(x+.046*sweep,(-.3+.044*lift)*h,-.493+.02*Math.cos(a));
      tools.aim.set(-.43+.36*sweep,.89+.26*lift,-1).normalize();
    } else {
      tools.grip.set(x*.86,-.283*h,-.537);
      tools.aim.set(-.265,.163,-1).normalize();
    }
    tip.copy(tools.grip).addScaledVector(tools.aim,.46);
    const gap=Math.min(clearance(tip,1.08),clearance(tools.grip,1.08));
    if(gap<1.08) {
      const tuck=1-smoothstep(gap,.43,1.08);
      tools.grip.lerp(tip.set(.126,wand?-.145:-.216,-.247),tuck);
      tools.aim.lerp(tip.set(-.9,wand?.65:.15,-.045),tuck).normalize();
    }
    if(wand) local.setFromUnitVectors(up,tools.aim);
    else local.setFromEuler(rot.set(-Math.acos(tools.aim.y),Math.atan2(-tools.aim.x,-tools.aim.z),0,'YXZ'));
    tools.orientation.multiplyQuaternions(camera.quaternion,local);
    tools.grip.applyQuaternion(camera.quaternion).add(camera.position);
    tools.aim.applyQuaternion(camera.quaternion);
    return {...frame,...tools};
  }
  function stance(yaw,phase,speed) {
    legs.position.copy(p);
    legs.visible=!p.flying;
    boardYaw.visible=p.skating;
    if(p.skating) {
      boardYaw.rotation.y=avatar.model.rotation.y;
      board.position.copy(boardSource.position);
      board.quaternion.copy(boardSource.quaternion);
      deck.position.copy(boardSource.children[0].position);
      // 与 visitor 的后桥、抬板、转体和侧倾共用同一次 pose 计算。
      boardYaw.updateMatrix();board.updateMatrix();deck.updateMatrix();
      boardMatrix.multiplyMatrices(boardYaw.matrix,board.matrix).multiply(deck.matrix);
    }
    for(const [i,leg] of feet.entries()) {
      const f=leg.foot,k=i*2-1;
      if(p.skating) {
        f.position.copy(deck.children[i].position).applyMatrix4(boardMatrix);
        f.quaternion.setFromRotationMatrix(boardMatrix);
        f.rotateY(i?-1.77:-.88);
      } else {
        const stride=k*Math.sin(phase)*gait;
        const lift=Math.max(0,k*Math.cos(phase))*gait;
        f.position.set(k*.118,.003+lift*(p.sprinting?.155:.083),-.105-stride*(p.sprinting?.34:.235));
        f.position.applyAxisAngle(up,-yaw);
        if(p.grounded) {
          const floor=ground.height(p.x+f.position.x,p.z+f.position.z,p.y,.24,true);
          f.position.y+=clamp(floor-p.y,-.21,.24);
        }
        f.rotation.set(lift*-.18,-yaw-k*.09,0,'YXZ');
      }
      leg.pose(yaw,p.crouching?.27:p.skating?.11+speed*.003:0,p.skating);
    }
  }
  function update(dt,{first,yaw,pitch=0,active=true}) {
    root.visible=!!first;
    if(!first) return;
    time+=dt;
    const outfit=avatar.currentOutfit;
    const summer=outfit==='summer',daily=outfit==='daily';
    const polo=schoolPolo(outfit);
    sleeve.color.set(polo?0xb3d2f6:summer?0xf1542d:daily?0x86badd:0x2c64b2);
    trim.color.set(polo?0x101e39:summer?0xe63f24:daily?0xadd9ee:0x193f7a);
    sleeve.emissive.copy(sleeve.color);trim.emissive.copy(trim.color);
    const speed=Math.hypot(p.vx,p.vz),phase=p.stride*(p.sprinting?2.47:4.18);
    gait=T.MathUtils.damp(gait,p.grounded && !p.skating?smoothstep(speed,.05,1.8):0,16,dt);
    stance(yaw,phase,speed);
    const act=fw.ignition;
    const count=fw.placed.length+snow.placed.length;
    if(count>lastPlaced) placing=.53;
    lastPlaced=count;placing=Math.max(0,placing-dt);
    let reach=0,open=0;
    if(act) {
      const {elapsed:t,contact,duration}=act;
      reach=smoothstep(t,.39,contact)*(1-smoothstep(t,contact+.065,duration));
      open=smoothstep(t,.065,.215)*(1-smoothstep(t,.85,1.02));
      target.copy(act.fuse).sub(camera.position);
      const focus=rq.setFromEuler(rot.set(
        Math.atan2(target.y,Math.hypot(target.x,target.z))+.052,
        Math.atan2(-target.x,-target.z)-.032,0,'YXZ'));
      camera.rotation.set(pitch,-yaw,0,'YXZ');
      camera.quaternion.slerp(focus,smoothstep(t,0,.59)*(1-smoothstep(t,.76,duration)));
      // 倾身靠近，避免手臂拉长。视点只在眼睛到引信的通畅区间内移动。
      const d=target.length(),lean=Math.max(0,d-.76)*reach;
      if(lean>0) {
        const c=camera.position;
        target.normalize();
        const gap=ground.raycastSolid3D(c.x,c.y,c.z,target.x,target.y,target.z,lean+.21);
        c.addScaledVector(target,Math.max(0,gap-.21));
      }
      camera.updateMatrixWorld();
    }
    hands.position.copy(camera.position);hands.quaternion.copy(camera.quaternion);
    const h=Math.tan(camera.fov*Math.PI/360),w=h*Math.min(1.78,camera.aspect);
    const sway=Math.sin(phase)*gait,bob=.005*Math.sin(time*2.6)+.012*Math.abs(sway);
    const spread=Math.min(.33,.165+w*.24),push=Math.sin(Math.PI*placing/.53);
    const swing=sway*(p.sprinting?.092:.046),raise=gait*(p.sprinting?.048:.019);
    const low=-.528*h+bob+raise+push*.066;
    L.set(-.315*w+push*.094,low+swing*.53,-.49-swing-.098*push);
    R.set(.315*w-push*.094,low-swing*.53,-.49+swing-.107*push);
    lq.setFromEuler(rot.set(.2+push*.22,.32,-1.22+push*.68,'YXZ'));
    rq.copy(lq);
    let lc=.53+gait*.36-push*.37,rc=lc,grip=0,strike=0,scale=1;
    ball.visible=fpBall.visible=flash.visible=zip.body.visible=false;
    zip.light.intensity=0;
    if(act) {
      const t=act.elapsed;
      zip.body.visible=true;zip.lid.rotation.z=open*2.27;
      const roll=smoothstep(t,.27,.39);
      strike=smoothstep(t,.085,.246)-roll;
      zip.wheel.rotation.z=-roll*4.3;
      zip.flint.visible=t>=.285 && t<.411;
      if(zip.flint.visible) zip.flint.children.forEach((m,i)=>{
        const u=(t-.285)/.126,a=.5+i*.186,r=u*(.053+i%4*.014);
        m.position.set(r*Math.cos(a),r*Math.sin(a)-u*u*.02,.012*u);
        m.rotation.z=a-Math.PI/2;m.scale.y=.009*(1-u);
      });
      zip.flame.visible=t>.323 && t<.837;
      const pulse=(.94+.107*Math.sin(49*time)+.04*Math.sin(83*time))*smoothstep(t,.32,.397);
      zip.flame.scale.y=pulse;zip.flame.rotation.z=.098*Math.sin(33*time);
      zip.light.intensity=zip.flame.visible?.063*pulse:zip.flint.visible?.035:0;
      target.copy(act.fuse).applyMatrix4(camera.matrixWorldInverse);
      scale=lerp(.94,1.04,reach);
      zip.body.rotation.set(-.53*reach,-.18,.24*reach);
      tip.set(0,.068*pulse,0).applyQuaternion(zip.flame.quaternion);
      tip.add(zip.flame.position).applyQuaternion(zip.body.quaternion);
      target.addScaledVector(tip,-scale);
      R.set(.199*w-.055*open,-h*(.51-.35*open),-.48).lerp(target,reach);
      zip.body.scale.setScalar(scale);
      zip.body.position.copy(R);
      rq.copy(zip.body.quaternion).multiply(local.setFromAxisAngle(forward,Math.PI/2));
      R.add(tip.set(.047,-.003,.029).multiplyScalar(scale).applyQuaternion(zip.body.quaternion));
      rc=1.14;grip=.059-.033*strike;
      // 护风掌从下方沿弧线升到机盖外缘，和火焰一起前探。
      const shield=smoothstep(t,.04,.33)*(1-smoothstep(t,.77,act.duration));
      L.lerp(tip.set(-.158,.054,.043).multiplyScalar(scale).add(zip.body.position),shield);
      L.x-=.054*Math.sin(Math.PI*shield);
      lq.setFromEuler(rot.set(.28+.93*shield,.14+shield*.36,-1.35,'YXZ'));
      lc=.51-.24*shield;
    } else if(active && (fw.current==='gatling' || fw.current==='sparkler')) {
      R.copy(fw.grip).applyMatrix4(camera.matrixWorldInverse);
      if(fw.current==='gatling') {
        // 两手与枪口共用已施加后坐的局部坐标系。
        L.set(-.045,.217,-.031).applyQuaternion(local).add(R);
        lq.setFromEuler(rot.set(.18,1.13,-2.75,'YXZ'));
        lc=.91;
        R.add(tip.set(.036,-.034,-.017).applyQuaternion(local));
        rq.copy(local).multiply(rearGrip);rc=1.13;grip=.051;
        if(fw.recoil>.12) {
          flash.visible=true;
          flash.position.copy(fw.muzzle).applyMatrix4(camera.matrixWorldInverse);
          flash.quaternion.copy(local);flash.scale.setScalar(Math.sqrt(fw.recoil));
        }
      } else {
        R.add(tip.set(.028,0,.031).applyQuaternion(local));
        rq.copy(local).multiply(localGrip);rc=1.37;grip=.043;
      }
    } else if(active && snow.current==='snowball') {
      const t=snow.throwTime,q=snow.charge;
      const pack=smoothstep(q,0,.17)*(1-smoothstep(q,.41,.77))*(1-smoothstep(t,0,.1));
      const toss=smoothstep(t,.066,.18)*(1-smoothstep(t,.3,.55));
      const squeeze=pack*Math.sin(31*q);
      R.copy(snow.hand).applyMatrix4(camera.matrixWorldInverse);
      R.x*=1-.95*pack;R.y+=.04*pack;
      ball.visible=snow.inHand;ball.position.copy(R);
      ball.scale.set(1-.044*squeeze,1+.032*squeeze,1);
      const pull=smoothstep(q,.4,.9)*(1-smoothstep(t,0,.16));
      L.lerp(tip.set(-.154,-.117,-.67),pull+toss);
      L.lerp(tip.set(R.x-.084+.005*squeeze,R.y-.019,R.z+.012),pack);
      R.add(tip.set(.045+.037*pack-.005*squeeze,-.071+.052*pack,.013+.021*pull));
      lq.setFromEuler(rot.set(.38+.17*pack,.35-.22*pack,-1.52-.32*pack+1.3*(pull+toss),'YXZ'));
      rq.setFromEuler(rot.set(.37+.17*pack+.51*pull+.42*toss,.34-.21*pack,-2.51+.67*pack+2.29*toss,'YXZ'));
      lc=.38+.094*squeeze-.31*(pull+toss);rc=.36+.095*squeeze+.15*pull-.39*toss;
    } else if(active && p.bball) {
      const bb=p.bball;
      if(bb.charging || bb.pump) {
        const u=bb.pump?.75:clamp(bb.chargeVal*1.2,.2,1);
        fpBall.visible=true;
        fpBall.position.set(0,-.12+u*.26,-.44-.04*u);
        fpBall.rotation.x-=dt*2.4;
        L.set(-.135,fpBall.position.y-.02,fpBall.position.z+.02);
        R.set(.135,fpBall.position.y-.04,fpBall.position.z+.04);
        lq.setFromEuler(rot.set(.52+.35*u,.24,-1.35,'YXZ'));
        rq.setFromEuler(rot.set(.64+.42*u,-.24,1.35,'YXZ'));
        lc=.32;rc=.32;
      } else if(bb.followThrough) {
        L.set(-.16,.08,-.56);R.set(.14,.14,-.62);
        lq.setFromEuler(rot.set(.45,.15,-1.1,'YXZ'));
        rq.setFromEuler(rot.set(-.25,-.1,1.4,'YXZ'));
        lc=.15;rc=.18;
      } else if(bb.holding) {
        const w=((bb.dribbleU||0)%1+1)%1;
        const drop=w<=.24||w>=.76?0:w<.5?Math.pow((w-.24)/.26,2):Math.pow(1-(w-.5)/.26,2);
        const side=bb.handSide||1;
        fpBall.visible=true;
        fpBall.position.set(side*.22,-.22-drop*.30,-.52);
        fpBall.rotation.x+=dt*5.5;
        const handY=fpBall.position.y+.112+drop*.04;
        if(side>0) {
          R.set(.22,handY,-.48);
          L.set(-.25,-.24,-.46);
        } else {
          L.set(-.22,handY,-.48);
          R.set(.25,-.24,-.46);
        }
        lq.setFromEuler(rot.set(.15,.22,-1.1,'YXZ'));
        rq.setFromEuler(rot.set(.15,-.22,1.1,'YXZ'));
        lc=.34;rc=.34;
      } else if(bb.defending) {
        L.set(-.34,-.08,-.46);R.set(.34,-.08,-.46);
        lq.setFromEuler(rot.set(.5,.32,-1.25,'YXZ'));
        rq.setFromEuler(rot.set(.5,-.32,1.25,'YXZ'));
        lc=.22;rc=.22;
      } else if(bb.block) {
        L.set(-.22,.22,-.45);R.set(.22,.24,-.45);
        lq.setFromEuler(rot.set(.85,.15,-1.35,'YXZ'));
        rq.setFromEuler(rot.set(.85,-.15,1.35,'YXZ'));
        lc=.12;rc=.12;
      } else if(bb.steal) {
        R.set(.08,-.06,-.66);L.set(-.26,-.18,-.42);
        rq.setFromEuler(rot.set(.4,-.2,1.1,'YXZ'));
        lc=.3;rc=.42;
      }
    }
    // 自由手在贴墙时收回，握持道具与掌中雪球沿用各自的碰撞锚点。
    for(const v of [L,R]) {
      if(act || active && (p.bball || fw.current==='gatling' || v===R && (fw.current==='sparkler' || snow.current==='snowball'))) continue;
      const d=v.length()+.122,gap=clearance(v,d);
      if(gap<d) v.multiplyScalar(Math.max(.38,(gap-.115)/v.length()));
    }
    left(L,lq,lc,outfit,spread);
    right(R,rq,rc,outfit,spread,grip,strike,scale);
  }
  return {group:root,prepare,update,setVisible};
}
