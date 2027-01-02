import * as T from 'three';

// 3-090 / 091 的长蕊红花、3-028 至 036 的紫叶与苏铁。各组共用几何，按坡面分片显示。
const up=new T.Vector3(0,1,0),tau=2*Math.PI;
const v=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
const polar=(a,r=1,y=0)=>v(r*Math.cos(a),y,r*Math.sin(a));
const move=(p,u,f)=>p.clone().addScaledVector(u,f);
function brush(draw){
  const pos=[],rgb=[],ix=[];
  const put=(p,c,k=1)=>{pos.push(p.x,p.y,p.z);rgb.push(c.r*k,c.g*k,c.b*k);return pos.length/3-1};
  const quad=(a,b,c,d)=>ix.push(a,b,c,c,b,d);
  function stem(p,q,r,b,col,sides=5){
    const n=q.clone().sub(p).normalize(),u=n.clone().cross(Math.abs(n.y)<.95?up:v(1)).normalize(),w=n.clone().cross(u);
    let j;
    for(let k=0;k<=sides;k++){
      const ang=k*tau/sides,t=u.clone().multiplyScalar(Math.cos(ang)).addScaledVector(w,Math.sin(ang));
      const i=put(move(p,t,r),col,.68);put(move(q,t,b),col);
      if(k)quad(j,j+1,i,i+1);j=i;
    }
  }
  function blade(p,q,side,w,h,c){
    const m=p.clone().lerp(q,.49);m.y+=h;
    let j=put(p,c,.46);put(move(m,side,w),c,.92);put(move(m,up,w*.28),c,1.19);put(move(m,side,-w),c,.8);put(q,c,1.07);
    ix.push(j,j+1,j+2,j,j+2,j+3,j+1,j+4,j+2,j+2,j+4,j+3);
  }
  draw({put,quad,stem,blade});
  const g=new T.BufferGeometry();
  g.setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setAttribute('color',new T.Float32BufferAttribute(rgb,3));
  g.setIndex(ix);g.computeVertexNormals();g.computeBoundingSphere();return g;
}
export function garden(site,ground){
  const root=new T.Group();root.name='龙湖花径 · 实拍参考';
  const material=new T.MeshStandardMaterial({vertexColors:true,side:T.DoubleSide,roughness:.73});
  let seed=34991;
  const rnd=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
  const range=(a,b)=>a+rnd()*(b-a),tone=(a,b)=>new T.Color(a).lerp(new T.Color(b),rnd());
  function scarlet(){return brush(({put,quad,stem,blade})=>{
    for(let j=0;j<11;j++){
      const a=j*2.4+range(-.17,.17),r=range(.37,.72);
      const p=polar(a,r,1.18-.38*r+range(-.07,.15)),n=polar(a,1,range(.12,1.5)).normalize();
      const u=n.clone().cross(up).normalize(),w=u.clone().cross(n),s=range(.067,.108);
      const base=p.clone().addScaledVector(n,-.15).addScaledVector(up,-.24);
      stem(base,p,.009,.004,tone(0x456526,0x708c43));
      for(let l=0;l<5;l++){
        const a0=a+2.4*l,pt=base.clone().lerp(p,.28+l*.134);
        blade(pt,pt.clone().add(polar(a0,range(.083,.168),range(-.018,.064))),polar(a0+1.57),range(.027,.052),.017,tone(0x25572d,0x5e8938));
      }
      // 五片略有重叠的弧面花瓣。花心深、外缘亮，卷边错开。
      const red=tone(0xe81332,0xff422b),dark=new T.Color(0x930c2b);
      for(let k=0;k<5;k++){
        const ang=k*tau/5+a,sz=s*range(.93,1.11);
        for(let row=0;row<=5;row++)for(let col=0;col<=6;col++){
          const t=row/5,h=col/3-1,theta=ang+.82*h+.26*t;
          const radius=sz*(.04+.96*t)*(1.-.28*h*h*t*t);
          const z=sz*(.52*Math.sin(t*2.6)+.17*h+.048*Math.cos(9*h+k)*t*t);
          const lobe=move(p,n,z).addScaledVector(u,Math.cos(theta)*radius).addScaledVector(w,Math.sin(theta)*radius);
          const i=put(lobe,dark.clone().lerp(red,Math.min(1,t*1.78)),.73+.49*t);
          if(row&&col)quad(i-8,i-7,i-1,i);
        }
      }
      const tip=move(p,n,s*1.28);stem(p,tip,.0035,.0018,new T.Color(0xff6e52),6);
      for(let i=0;i<14;i++){
        const q=p.clone().lerp(tip,.61+i*.03),end=move(q,n,.006).addScaledVector(u,.011*Math.cos(i*2.4)).addScaledVector(w,.011*Math.sin(i*2.4));
        stem(q,end,.0012,.0029,i>10?new T.Color(0xfa332b):new T.Color(0xffc343),3);
      }
    }
  })}
  function fern(){return brush(({stem,blade})=>{
    let prev=v(0,-.14,0);
    for(let k=0;k<10;k++){
      const next=v(0,.068*k,0);stem(prev,next,.154,.13,tone(0x463629,0x846142),11);prev=next;
    }
    for(let j=0;j<24;j++){
      const a=j*2.4+range(-.09,.09),t=j/24,side=polar(a+1.5708),L=range(.86,1.19)*(1-.67*t*t),lift=.27+1.09*t;
      const sample=f=>polar(a,L*f,.57+lift*f+.35*Math.sin(Math.PI*f));
      const c=tone(0x174d2d,t>.7?0x74993d:0x426d37);
      for(let i=1;i<=7;i++)stem(sample((i-1)/7),sample(i/7),.014-i*.0014,.012-i*.00135,c,4);
      for(let i=0;i<26;i++)for(const sign of [-1,1]){
        const h=.12+i*.033+(sign==1?.01:0),w=.14*Math.pow(Math.sin(Math.PI*h),.65);
        const q=sample(h+.107).addScaledVector(side,w*sign);q.y+=.032;
        blade(sample(h),q,polar(a),.010,.012,c);
      }
    }
  })}
  function purple(){return brush(({stem,blade})=>{
    for(let j=0;j<14;j++){
      const a=j*2.4,h=range(.14,.37),p=polar(a,range(.03,.198),h),foot=polar(a,.048,-.084);
      stem(foot,p,.005,.002,tone(0x542a4b,0x8d416b),3);
      for(let k=0;k<7;k++){
        const f=foot.clone().lerp(p,.5+k*.081),angle=a+k*2.4;
        const tip=f.clone().add(polar(angle,range(.078,.166),range(-.025,.054)+k*.012));
        blade(f,tip,polar(angle+1.57),range(.012,.026),.021,tone(0x41254e,k>4?0xb75e97:0x803e76));
      }
    }
  })}
  const plots=[];
  function spread(name,regions,maker,variants,far,cast=false){
    const g=Array.from({length:variants},maker),batches=new Map();
    for(const mat of regions){
      const pos=mat.elements,i=Math.floor(rnd()*variants),key=[Math.floor(pos[12]/22),Math.floor(pos[14]/22),i].join('/');
      if(!batches.has(key))batches.set(key,{shape:g[i],list:[]});batches.get(key).list.push(mat);
    }
    for(const {shape,list} of batches.values()){
      const m=new T.InstancedMesh(shape,material,list.length);list.forEach((mat,i)=>m.setMatrixAt(i,mat));
      m.name=name;m.castShadow=cast;m.receiveShadow=true;m.computeBoundingSphere();root.add(m);plots.push({m,far});
    }
  }
  function at([x,y,z],s=1){return new T.Matrix4().makeRotationY(tau*rnd()).scale(v(s,s,s)).setPosition(x,y,z)}
  spread('亭边 · 五瓣长蕊红花',site.red.map(row=>new T.Matrix4().set(...row,0,0,0,1)),scarlet,3,51,true);
  spread('苏铁 · 羽状复叶',site.fern.map(p=>at(p,range(.85,1.22))),fern,2,72,true);
  spread('湖畔紫叶带',site.purple.map(p=>at(p,range(.81,1.24))),purple,3,62);
  // 按原有紫荆树下方可见表面高度铺落英，略高于路面避免闪烁。
  const petals=[];
  for(const [x,y,z] of site.spring)for(let i=0;i<98;i++){
    const p=polar(tau*rnd(),range(.53,3.25));p.x+=x;p.z+=z;
    let floor=ground.castSolid3D(p.x,p.z,y-.18,y+.24);
    if(!Number.isFinite(floor))continue;
    petals.push(at([p.x,floor+.008,p.z],range(.57,1.42)));
  }
  spread('紫荆 · 路缘落英',petals,()=>brush(({blade})=>blade(v(-.025),v(.026,.006),v(0,0,1),.019,.004,tone(0xe18ac9,0xffedef))),3,24);
  return {root,update(eye,fine){
    for(const {m,far} of plots)m.visible=m.boundingSphere.distanceToPoint(eye)<far*(fine?1:.59);
  }};
}
