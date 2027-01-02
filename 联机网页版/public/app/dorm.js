/*!
 * 云上贵高 · Cloud GuiGao
 * 原创项目主创 / Project Leads: ZYJ & YJY
 * 项目主页: https://guigao.pages.dev/
 * 初始开发年份: 2026
 */
import {loadVerifiedGLB} from './verified-glb.js';
import * as T from 'three';
import {GLTFLoader} from '../vendor/loaders/GLTFLoader.js';
import {mergeGeometries} from '../vendor/utils/BufferGeometryUtils.js';
import {createVariantPool,createVariantController} from './dorm-variant-system.mjs';
import {VARIANTS,ROOM_VARIANTS} from './dorm-variant-data.js';
const ROOM_MESH=903,MAX_ACTIVE=3,EPS=.001;
const doorWhite=new T.MeshStandardMaterial({name:'Metal.White',color:0xf4f3ed,metalness:.12,roughness:.43});
const doorReveal=new T.MeshStandardMaterial({name:'Metal.White',color:0xe7e6df,metalness:.15,roughness:.45});
const steelPlate=new T.MeshStandardMaterial({name:'Steel.Brushed',color:0xc8ccd0,metalness:.70,roughness:.40});
const clearDormGlass=new T.MeshStandardMaterial({name:'Glass.Study',color:0xe8f5f6,transparent:true,opacity:.17,depthWrite:false,roughness:.15,metalness:0,side:T.DoubleSide});
const clamp=(a,l,h)=>Math.max(l,Math.min(h,a));
const lerp=(x,a,b,c,d)=>c+(x-a)*(d-c)/(b-a);
const left=x=>lerp(x,-1.724,-.53,-1.724,-1.022);
const right=x=>lerp(x,.53,1.724,.218,1.724);
const windowX=x=>lerp(x,.62,1.634,.52,1.634);
const doorX=x=>lerp(x,-.533,.533,-1.022,.218);
const plateX=x=>x-.47;
// Only the front opening and interior closure are changed. All other exterior
// vertices/materials, especially the original brown louvers, are untouched.
function partPolicy(name,g){
 const I=(x,y,z)=>[x,y,z],L=(x,y,z)=>[left(x),y,z],R=(x,y,z)=>[right(x),y,z],W=(x,y,z)=>[windowX(x),y,z],D=(x,y,z)=>[doorX(x),y,z],P=(x,y,z)=>[plateX(x),y,z];
 switch(name){
  case 'Wall.Ivory':return [L,(x,y,z)=>[doorX(x),lerp(y,2.606,2.99,2.80,2.99),z],R,R,(x,y,z)=>[lerp(x,.53,.62,.218,.52),y,z],I,I,I][g]||I;
  case 'Metal.Frame':return g===0?I:W;
  case 'Glass.Study':return W;
  case 'SD.Tile':case 'Stone.Basalt':return g===0?L:R;
  case 'Stone.Pearl':return g<3?L:g<6?R:g===6?W:g===7?D:I;
  case 'SD.Frame':if(g===5)return I;if(g===6)return P;if(g<2)return(x,y,z)=>[doorX(x),y*2.80/2.606,z];if(g===2)return(x,y,z)=>[doorX(x),lerp(y,2.147,2.201,2.18,2.235),z];if(g===3)return(x,y,z)=>[doorX(x),lerp(y,2.552,2.606,2.746,2.80),z];return(x,y,z)=>[doorX(x),lerp(y,2.184,2.569,2.235,2.746),z];
  case 'Glass.Window':return(x,y,z)=>[doorX(x),lerp(y,2.169,2.595,2.235,2.746),z];
  case 'SD.Petrol':case 'SD.Reveal':case 'Steel.Brushed':case 'Glass.Recess':return null;
  case 'Metal.Aluminium':return g===0?null:g===4?P:I;
  case 'Wall.Light':return g===0?null:I;
  case 'Wall.Sand':return g===0?null:I;
  default:return I;
 }
}
export function prepareRoomParts(parts){
 const result=[];
 for(const part of parts){
  const g=part.geometry,p=g.getAttribute('position'),n=g.getAttribute('normal'),idx=g.index,mat=part.material;
  const maps=Array.from({length:Math.ceil(p.count/24)},(_,i)=>partPolicy(mat.name,i));
  if(maps.every(x=>x===null))continue;
  // Preserve the louver frame color exactly. Only the door frame and plaque
  // backing receive their new stainless/white finish.
  const variants=mat.name==='SD.Frame'?
   [{mat:doorWhite,accept:i=>i<5},{mat,accept:i=>i===5},{mat:steelPlate,accept:i=>i===6}]:
   [{mat:/^Glass\.(Study|Window)$/.test(mat.name)?clearDormGlass:mat,accept:()=>true}];
  for(const variant of variants){
   const pos=[],nor=[],indices=[],lookup=new Map();
   const add=i=>{if(lookup.has(i))return lookup.get(i);let f=maps[Math.floor(i/24)],x=p.getX(i),y=p.getY(i),z=p.getZ(i);let next=pos.length/3;pos.push(...f(x,y,z));nor.push(n.getX(i),n.getY(i),n.getZ(i));lookup.set(i,next);return next;};
   for(let k=0;k<idx.count;k+=3){let a=idx.getX(k),b=idx.getX(k+1),c=idx.getX(k+2);if(![a,b,c].every(i=>maps[Math.floor(i/24)]&&variant.accept(Math.floor(i/24))))continue;indices.push(add(a),add(b),add(c));}
   if(!indices.length)continue;
   const q=new T.BufferGeometry();q.setAttribute('position',new T.Float32BufferAttribute(pos,3));q.setAttribute('normal',new T.Float32BufferAttribute(nor,3));q.setIndex(indices);q.computeBoundingSphere();result.push({geometry:q,material:variant.mat});
  }
 }
 return result;
}
const local=(r,x,z)=>[(x-r.x)*r.sign,(z-r.z)*r.sign];
const world=(r,x,z)=>[r.x+x*r.sign,r.z+z*r.sign];
const doorSpecs=[
 {name:'Entry_Main',x:.14,z:3.018,vx:-.76,vz:0,swing:-1},
 {name:'Swing_Door',x:.10176,z:-2.60452,vx:-.75,vz:0,swing:1},
 {name:'Bath1_Door',x:.29088,z:-2.846296,vx:0,vz:-.79,swing:-1},
 {name:'Bath2_Door',x:.29088,z:-4.112249,vx:0,vz:-.79,swing:-1},
];
// Local navigation derived from the verified standalone layout, not mesh-wide
// bounding boxes. Every room is mapped once and queried by Ground's spatial grid.
const bounds=[
 [-1.72,-1.72,-5.15,3.10,0,2.99,'左外墙'],
 [1.72,1.72,-5.15,3.10,0,2.99,'右外墙'],
 [-1.72,-.615,3.03,3.03,0,2.99,'入口左墙'],
 [.15,1.72,3.03,3.03,0,2.99,'入口右墙'],
 [-1.72,-.695,-2.54,-2.54,0,2.99,'阳台左隔墙'],
 [.14,1.72,-2.54,-2.54,0,2.99,'阳台右隔墙'],
 [-1.72,.20,-5.16,-5.16,0,1.12,'阳台护墙'],
 [.21,1.72,-4.935,-4.935,0,2.99,'卫生间后外墙'],
 [.245,.245,-2.78,-2.54,0,2.99,'卫生间门边墙'],
 [.245,.245,-4.048,-3.731,0,2.99,'卫生间中间门边墙'],
 [.245,.245,-5.085,-4.99,0,2.99,'卫生间后门边墙'],
 [.245,1.72,-3.78,-3.78,0,2.99,'卫生间隔墙'],
 [-1.63,-.713,-2.483,2.04,0,1.98,'床架'],
 [.713,1.63,-2.483,2.04,0,1.98,'床架'],
 [-1.70,-1.07,-5.10,-2.64,0,1.18,'洗漱台'],
];
// The original plate texture and numbers stay in the map; move position onto
// the new left-hand remaining wall by the same local offset used for the backing.
function movePlates(gltf,rooms){
 const plate=gltf.scene.children.find(n=>n.userData?.residence==='plates');if(!plate)return;
 const mesh=plate.isMesh?plate:plate.children.find(o=>o.isMesh),geom=mesh?.geometry;if(!geom)return;
 const p=geom.getAttribute('position'),uv=geom.getAttribute('uv');
 if(p.count!==rooms.length*4||!uv)throw Error('宿舍门牌数量不符');
 const C=14,R=5,W=160,H=80,canvas=document.createElement('canvas');canvas.width=C*W;canvas.height=R*H;const ctx=canvas.getContext('2d');
 for(let row=0;row<R;row++)for(let col=0;col<C;col++){
   const x=col*W,y=row*H,num=(row+2)*100+col+1;
   const grad=ctx.createLinearGradient(x,y,x,y+H);grad.addColorStop(0,'#aab0b4');grad.addColorStop(.13,'#e5e7e8');grad.addColorStop(.5,'#c8cbcd');grad.addColorStop(.85,'#e3e5e6');grad.addColorStop(1,'#9ea4a8');
   ctx.fillStyle=grad;ctx.fillRect(x,y,W,H);
   for(let k=2;k<H-2;k+=2){ctx.fillStyle=(k%6===0?'rgba(255,255,255,.13)':'rgba(30,39,45,.05)');ctx.fillRect(x+2,y+k,W-4,1);}
   ctx.strokeStyle='#879096';ctx.lineWidth=2;ctx.strokeRect(x+2,y+2,W-4,H-4);
   ctx.fillStyle='#1b2023';ctx.font='700 51px Arial, sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(String(num),x+W/2,y+H/2+1);
 }
 const texture=new T.CanvasTexture(canvas);texture.flipY=false;texture.colorSpace=T.SRGBColorSpace;texture.anisotropy=8;texture.needsUpdate=true;
 mesh.material=new T.MeshStandardMaterial({name:'拉丝不锈钢黑字门牌',map:texture,color:0xffffff,metalness:.46,roughness:.43,side:T.DoubleSide});
 for(let i=0;i<rooms.length;i++){
   const r=rooms[i],row=Math.floor(r.num/100)-2,col=r.num%100-1;
   const u0=(col+.015)/C,u1=(col+.985)/C,v0=(row+.015)/R,v1=(row+.985)/R;
   for(let k=0;k<4;k++)p.setX(i*4+k,p.getX(i*4+k)-.47*r.sign);
   uv.setXY(i*4,u0,v1);uv.setXY(i*4+1,u1,v1);uv.setXY(i*4+2,u1,v0);uv.setXY(i*4+3,u0,v0);
 }
 p.needsUpdate=true;uv.needsUpdate=true;geom.computeBoundingSphere();
}
export function prepareDormNavigation(gltf,nav){
 const rooms=gltf.parser.json.nodes.filter(n=>n.mesh===ROOM_MESH).map((n,i)=>({id:i,name:n.extras.wing,num:(2+Math.round((n.translation[1]-4.24)/3.24))*100+(n.extras.roomNumber%100),x:n.translation[0],y:n.translation[1],z:n.translation[2],sign:n.rotation? -1:1,angle:n.rotation?Math.PI:0}));
 if(rooms.length!==590)throw Error('宿舍模型数不符 '+rooms.length);
 movePlates(gltf,rooms);
 const sealed=new Set(nav.residence.wings.map(w=>w.name+'封闭宿舍'));
 nav.blockers=nav.blockers.filter(b=>!sealed.has(b.name));
 for(const r of rooms){
   const name=r.name+r.num;
   const p=(x,z)=>{let [wx,wz]=world(r,x,z);return [wx,r.y,wz];};
   const a=p(-1.8,-5.29),b=p(1.8,-5.29),c=p(1.8,3.1),d=p(-1.8,3.1);
   nav.upperSurfaces.push({name:name+' 宿舍地板',kind:'room',triangles:[[a,b,c],[a,c,d]]});
   for(const [x0,x1,z0,z1,y0,y1,label] of bounds){
     const name2=name+' '+label;
     if(x0===x1||z0===z1){
       let a=x0,b=x1,c=z0,d=z1;
       if(x0===x1){
         if(label==='左外墙'){a=-1.80;b=-1.724;}else if(label==='右外墙'){a=1.724;b=1.80;}else{a=x0-.045;b=x1+.055;}
       }else{
         if(label.startsWith('入口')){c=2.902;d=3.086;}else if(label==='卫生间后外墙'){c=-5.085;d=-4.935;}else if(label==='阳台护墙'){c=-5.205;d=-5.003;}else{c=z0-.065;d=z1+.065;}
       }
       nav.blockers.push({name:name2,kind:'polygon',polygon:[world(r,a,c),world(r,b,c),world(r,b,d),world(r,a,d)],minY:r.y+y0,maxY:r.y+y1});
     }
     else nav.blockers.push({name:name2,kind:'polygon',polygon:[world(r,x0,z0),world(r,x1,z0),world(r,x1,z1),world(r,x0,z1)],minY:r.y+y0,maxY:r.y+y1});
   }
 }
 for(const r of rooms){r.variant=ROOM_VARIANTS[r.name+'-'+r.num];if(!r.variant)throw Error('宿舍缺少变种编号 '+r.name+r.num);}
 nav.residence.openRooms=rooms.length;nav.residence.module='w3.2-astra';return rooms;
}

function doorDist(x,z,d,a=d.angle){
 const vx=d.vx*Math.cos(a)+d.vz*Math.sin(a),vz=-d.vx*Math.sin(a)+d.vz*Math.cos(a),t=clamp(((x-d.x)*vx+(z-d.z)*vz)/(vx*vx+vz*vz),0,1);
 const dx=x-d.x-vx*t,dz=z-d.z-vz*t;return {dx,dz,dist:Math.hypot(dx,dz)};
}
function doorData(spec){return {...spec,angle:0,opening:false,obj:null,cx:spec.x+spec.vx*.5,cz:spec.z+spec.vz*.5};}
const EMPTY_MATRIX=new T.Matrix4().makeScale(0,0,0);
const roomMatrix=r=>new T.Matrix4().compose(new T.Vector3(r.x,r.y,r.z),new T.Quaternion().setFromAxisAngle(new T.Vector3(0,1,0),r.angle),new T.Vector3(1,1,1));
const EXCLUDE=/^(Floor_Core|Wall_Left|Wall_Right|Balcony_Rail|Front_|Campus_|Bathroom_rear|Bathroom_louver|Entry_Transom|Entry_Grille|Verse_|Tag_)/;
const DYNAMIC=/^(Entry_Main|Swing_Door|Bath[12]_Door|Fan[12]_Rotor)$/;
const VARIANT_SOURCE=/^(Left_Entry_(Mattress|QuiltEdge)|Right_Entry_(Mattress|QuiltEdge)|Carry_(Shell|Ribs|Casters|Rucksack|Zippers)|Quilt_(Roll|Print)|Basin_Set|Pail_Enamel_Red|Cleaning_Mop|Laundry_Towels|Soap_and_Brushes|Laundry_Shirt_0[024679])$/;
function sourceMaterials(gltf){let mats=new Map();gltf.scene.traverse(o=>{if(o.isMesh)for(let m of [o.material].flat())mats.set(m.name,m);});return mats;}
function instanceBox(w,h,l,x,y,z){let q=new T.BoxGeometry(w,h,l);q.translate(x,y,z);return q;}
function materialForMapDoor(m,mats){return /钢|锁|铰链|螺钉/.test(m.name)&&!m.name.includes('钢门')?(mats.get('Steel.Brushed')||m):/压花|漆面/.test(m.name)?doorReveal:doorWhite;}
function moduleTemplate(root,mats,pack,nav,campusMat){
 // Exclude exterior elements already owned by the map: source room duplicate
 // facade, louvers, slab and door transom must never be stacked over the map.
 const template=new T.Group();template.name='w3.2 Astra 宿舍共享结构';
 const staticBuckets=new Map();
 root.updateMatrixWorld(true);
 for(const base of root.children){
   if(EXCLUDE.test(base.name)||VARIANT_SOURCE.test(base.name))continue;
   const entrance=/^Entry_(Sidelight|SlideBolt|Main|HingePlates)$/.test(base.name);
   if(DYNAMIC.test(base.name)||entrance){
     const copy=base.clone(true);
     if(entrance)copy.traverse(o=>{if(o.isMesh){
       const p=pack([{geometry:o.geometry,material:materialForMapDoor(o.material,mats)}],nav.lighting.evening,'宿舍门')[0];o.geometry=p;o.material=campusMat;o.receiveShadow=true;o.castShadow=false;
     }});
     else copy.traverse(o=>{if(o.isMesh){o.receiveShadow=true;o.castShadow=false;}});
     template.add(copy);continue;
   }
   base.traverse(o=>{
     if(!o.isMesh)return;
     const g=o.geometry.clone();g.applyMatrix4(o.matrixWorld);
     if(base.name==='Floor_dry')g.translate(0,.012,0);
     if(base.name==='Floor_wet')g.translate(0,.03,0);
     // Each source material/attribute signature is batched. Preserve original UVs
     // and maps; transparent meshes retain their own depth sorting.
     const m=o.material;
     if(m.transparent){const q=new T.Mesh(g,m);q.name=base.name;q.receiveShadow=true;q.castShadow=false;template.add(q);return;}
     const key=m.uuid+'|'+Object.keys(g.attributes).sort().join(',')+'|'+(g.index?'i':'n');
     if(!staticBuckets.has(key))staticBuckets.set(key,{material:m,parts:[]});
     staticBuckets.get(key).parts.push(g);
   });
 }
 for(const {material,parts} of staticBuckets.values()){
   let g=parts.length===1?parts[0]:mergeGeometries(parts,false);if(!g){for(const q of parts){let m=new T.Mesh(q,material);m.receiveShadow=true;template.add(m);}continue;}
   if(parts.length>1)parts.forEach(q=>q.dispose());
   g.computeBoundingSphere();let m=new T.Mesh(g,material);m.name='室内精模合批';m.receiveShadow=true;m.castShadow=false;template.add(m);
 }
 return template;
}
// Original rear divider is also the distant-room visual LOD. It remains
// map-owned and is hidden only for an activated precision room.
function farDividerParts(gltf){
 let obj=null;gltf.scene.traverse(o=>{let n=gltf.parser.associations.get(o)?.nodes;if(obj===null&&n!==undefined&&gltf.parser.json.nodes[n].mesh===ROOM_MESH)obj=o;});
 if(!obj)throw Error('找不到原始室内隔墙');
 let parts=obj.isMesh?[obj]:obj.children.filter(o=>o.isMesh),out=[];
 for(let part of parts){
   let name=part.material.name;
   if(!['Wall.Light','Wall.Sand','Glass.Recess'].includes(name))continue;
   let g=part.geometry,p=g.getAttribute('position'),n=g.getAttribute('normal'),idx=g.index,count=name==='Glass.Recess'?p.count:24;
   let pos=[],nor=[],ix=[];for(let i=0;i<count;i++){pos.push(p.getX(i),p.getY(i),p.getZ(i));nor.push(n.getX(i),n.getY(i),n.getZ(i))}
   for(let i=0;i<idx.count;i+=3){let tri=[idx.getX(i),idx.getX(i+1),idx.getX(i+2)];if(tri.every(x=>x<count))ix.push(...tri);}
   let q=new T.BufferGeometry();q.setAttribute('position',new T.Float32BufferAttribute(pos,3));q.setAttribute('normal',new T.Float32BufferAttribute(nor,3));q.setIndex(ix);out.push({geometry:q,material:part.material});
 }
 return out;
}
// Reuse all material and vertex buffers; instance identical geometry/material.
function variantLayer(raw,source){
 const dest=new T.Group();dest.name='宿舍生活用品 '+source.userData.id;
 raw.updateMatrixWorld(true);const inv=raw.matrixWorld.clone().invert(),buckets=new Map();
 let triangleCount=0,meshCount=0;
 source.traverse(o=>{
   if(!o.isMesh||!o.visible)return;
   let matrix=new T.Matrix4().multiplyMatrices(inv,o.matrixWorld);
   const m=o.material,g=o.geometry,key=g.uuid+'|'+m.uuid+'|'+o.renderOrder;
   triangleCount+=(g.index?.count||g.attributes.position.count)/3;
   if(m.transparent||Array.isArray(m)){
     const copy=new T.Mesh(g,m);copy.matrix.copy(matrix);copy.matrixAutoUpdate=false;
     copy.castShadow=false;copy.receiveShadow=o.receiveShadow;copy.renderOrder=o.renderOrder;dest.add(copy);meshCount++;return;
   }
   if(!buckets.has(key))buckets.set(key,{g,m,matrices:[],order:o.renderOrder,receive:o.receiveShadow});
   buckets.get(key).matrices.push(matrix);
 });
 for(const {g,m,matrices,order,receive} of buckets.values()){
   let o;
   if(matrices.length===1){o=new T.Mesh(g,m);o.matrix.copy(matrices[0]);o.matrixAutoUpdate=false;}
   else{o=new T.InstancedMesh(g,m,matrices.length);matrices.forEach((x,i)=>o.setMatrixAt(i,x));o.instanceMatrix.needsUpdate=true;o.computeBoundingSphere();}
   o.castShadow=false;o.receiveShadow=receive;o.renderOrder=order;dest.add(o);meshCount++;
 }
 dest.userData={id:source.userData.id,triangles:triangleCount,drawables:meshCount};
 return dest;
}
export function createDormSystem(tour,gltf,plates,nav,rooms,pack){
 const group=new T.Group();group.name='标准宿舍 · W3.2 Astra';
 if(plates){plates.receiveShadow=true;group.add(plates);}
 const mats=sourceMaterials(gltf),farMat=tour.lights.material;
 const farParts=[{geometry:instanceBox(.76,2.14,.065,-.24,1.096,3.022),material:doorWhite},{geometry:instanceBox(.34,2.14,.065,-.775,1.096,3.022),material:doorWhite},
  {geometry:instanceBox(.63,.82,.018,-.24,1.62,3.06),material:doorReveal},{geometry:instanceBox(.24,.82,.018,-.775,1.62,3.06),material:doorReveal}];
 const packed=pack(farParts,nav.lighting.evening,'宿舍门')[0],far=new T.InstancedMesh(packed,farMat,rooms.length);far.name='590间原色低模闭合宿舍门';
 for(const r of rooms){r.matrix=roomMatrix(r);far.setMatrixAt(r.id,r.matrix);}far.computeBoundingSphere();far.receiveShadow=true;far.castShadow=false;group.add(far);
 const distantInterior=new T.InstancedMesh(pack(farDividerParts(gltf),nav.lighting.evening,'宿舍远景隔墙')[0],farMat,rooms.length);distantInterior.name='590间原地图远景遮挡隔墙';for(const r of rooms)distantInterior.setMatrixAt(r.id,r.matrix);distantInterior.computeBoundingSphere();distantInterior.receiveShadow=true;distantInterior.castShadow=false;group.add(distantInterior);
 const distanceLods=[far,distantInterior];
 const active=new Map(),pool=[],frustum=new T.Frustum(),proj=new T.Matrix4(),sphere=new T.Sphere(),temp=new T.Vector3();
 let template=null,loading=null,lastScan=-10000,err=null,playerRef=null,triangles=0,drawables=0;
 const variants=new Map();let raw=null,controller=null,variantPool=null,warmQueued=false,preloadQueued=false;
 const idle=fn=>{if(window.requestIdleCallback)window.requestIdleCallback(fn,{timeout:1500});else setTimeout(fn,70);};
  const cells=new Map();for(const r of rooms){const k=Math.floor(r.x/12)+','+Math.floor(r.z/12);if(!cells.has(k))cells.set(k,[]);cells.get(k).push(r);}
 const nearRooms=(x,z,y,max=12)=>{const out=[];for(let a=Math.floor((x-max)/12);a<=Math.floor((x+max)/12);a++)for(let b=Math.floor((z-max)/12);b<=Math.floor((z+max)/12);b++)for(const r of cells.get(a+','+b)||[])if(Math.abs(y-r.y)<2.4&&Math.abs(x-r.x)<max&&Math.abs(z-r.z)<max)out.push(r);return out;};
 const insideRoom=(r,x,z,y,pad=0)=>{let [lx,lz]=local(r,x,z);return y>=r.y-.25&&y<r.y+2.99&&Math.abs(lx)<=1.8+pad&&lz>=-5.29-pad&&lz<=3.10+pad;};
 function getVariant(id){
   if(variants.has(id))return variants.get(id);
   if(!controller||!raw)throw Error('宿舍变种尚未初始化 '+id);
   controller.apply(id);
   const src=raw.children.find(o=>o.userData.id===id);
   if(!src)throw Error('缺少宿舍变种内容 '+id);
   const variant=variantLayer(raw,src);variants.set(id,variant);
   if(variants.size===VARIANTS.length){controller.dispose();controller=null;raw=null;}
   return variant;
 }
 function warmNext(){
   if(warmQueued||!controller)return;
   warmQueued=true;
   setTimeout(()=>idle(()=>{warmQueued=false;try{
     const next=VARIANTS.find(v=>!variants.has(v.id));if(next)getVariant(next.id);
     if(controller)warmNext();
   }catch(e){err=String(e);console.error('宿舍变种预热失败',e);}}),180);
 }
 function preload(){if(preloadQueued||loading||template)return;preloadQueued=true;setTimeout(()=>idle(load),600);}
 let retryAfter=0;
 function load(){if(template||loading||performance.now()<retryAfter)return;err=null;loading=loadVerifiedGLB(new GLTFLoader(),'./模型/dorm-w31.glb',undefined,{priority:2}).then(({scene})=>{
   raw=scene;variantPool=createVariantPool(T);controller=createVariantController(raw,T,VARIANTS,variantPool);
   const base=moduleTemplate(raw,mats,pack,nav,farMat);
   base.traverse(o=>{if(o.isMesh){triangles+=(o.geometry.index?.count||o.geometry.attributes.position.count)/3;drawables++;}});
   template=base;lastScan=-10000;warmNext();
 }).catch(e=>{err=String(e);retryAfter=performance.now()+30000;console.error('宿舍精模载入失败',e);loading=null;});}
function activate(r){
   if(active.has(r.id)||!template)return;
   const variant=getVariant(r.variant);
   const obj=pool.pop()||template.clone(true);obj.name=r.name+' '+r.num+' 精模';
   const detail=variant.clone(true);detail.name='生活陈设 '+r.variant;obj.add(detail);
   obj.position.set(r.x,r.y,r.z);obj.rotation.y=r.angle;obj.updateMatrixWorld(true);obj.visible=true;
   const doors=doorSpecs.map(spec=>{let d=doorData(spec);d.obj=obj.getObjectByName(spec.name);if(!d.obj)throw Error('缺少宿舍门 '+spec.name);d.obj.rotation.y=0;return d;});
   const light=new T.PointLight(0xffeee0,.45,5.0,2);light.position.set(0,2.6,.3);obj.add(light);
   group.add(obj);active.set(r.id,{r,obj,doors,light,detail});for(const mesh of distanceLods){mesh.setMatrixAt(r.id,EMPTY_MATRIX);mesh.instanceMatrix.needsUpdate=true;}
 }
 function deactivate(id){
   const a=active.get(id);if(!a)return;active.delete(id);a.obj.remove(a.light,a.detail);a.detail.traverse(o=>{if(o.isInstancedMesh)o.dispose();});group.remove(a.obj);a.obj.visible=false;pool.push(a.obj);for(const mesh of distanceLods){mesh.setMatrixAt(id,a.r.matrix);mesh.instanceMatrix.needsUpdate=true;}
 }
 function select(eye,p){
   const cam=tour.camera,cy=eye.y,px=p?.x??eye.x,pz=p?.z??eye.z,py=p?.y??eye.y;
   if(rooms.some(r=>Math.hypot(r.x-px,r.z-pz)<25||Math.hypot(r.x-eye.x,r.z-eye.z)<25))load();
   if(!template)return;
   proj.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse);frustum.setFromProjectionMatrix(proj);
   const candidates=[];
   const cameraRoom=rooms.find(r=>insideRoom(r,eye.x,eye.z,eye.y,-.04));
   const playerRoom=rooms.find(r=>insideRoom(r,px,pz,py,-.02));
   for(const r of rooms){
     const own=r===playerRoom||r===cameraRoom;
     if(cameraRoom&&!own)continue;
     const [lx,lz]=local(r,px,pz),sameFloor=Math.abs(py-r.y)<1.4;
     const entryNear=sameFloor&&Math.abs(lx)<2.0&&Math.abs(lz-3.03)<1.7;
     const dist=Math.hypot(eye.x-r.x,eye.y-(r.y+1.6),eye.z-(r.z-r.sign));
     if(!own&&!entryNear&&(dist>10||Math.abs(cy-r.y-1.6)>3.0))continue;
     sphere.center.set(r.x,r.y+1.4,r.z-r.sign);sphere.radius=5.0;
     if(!own&&!entryNear&&!frustum.intersectsSphere(sphere))continue;
     const score=own?-1000:entryNear?-500+Math.abs(lx):dist+(sameFloor?0:8);
     candidates.push({r,score});
   }
   candidates.sort((a,b)=>a.score-b.score);const wanted=new Set(candidates.slice(0,MAX_ACTIVE).map(c=>c.r.id));
   for(const id of [...active.keys()])if(!wanted.has(id))deactivate(id);
   for(const c of candidates.slice(0,MAX_ACTIVE))activate(c.r);
 }
 function update(eye,p,dt,lampGlow){
   playerRef=p;
   const now=performance.now();if(now-lastScan>100){lastScan=now;select(eye,p);}
   for(const a of active.values()){
     const r=a.r,[x,z]=local(r,p.x,p.z),same=Math.abs(p.y-r.y)<1.45;
     for(const d of a.doors){
       const near=same&&Math.hypot(x-d.cx,z-d.cz)<(d.name==='Swing_Door'?1.4:1.25),target=near?d.swing*Math.PI*.52:0;
       d.opening=near&&Math.abs(target-d.angle)>.025;
       let next=d.angle+(target-d.angle)*(1-Math.exp(-12*dt));
       if(!d.opening&&same){const orig=d.angle,total=Math.max(1,Math.ceil(Math.abs(next-orig)/.025));let accepted=orig;for(let s=1;s<=total;s++){let ang=orig+(next-orig)*s/total,old=doorDist(x,z,d,accepted).dist,val=doorDist(x,z,d,ang).dist;if(val<.26&&old>=.26||old<.26&&val<old-EPS)break;accepted=ang;}next=accepted;}
       d.angle=next;d.obj.rotation.y=next;
     }
     a.light.intensity=.28+1.25*(lampGlow||0);
   }
 }
 function coveringFloor(x,z,y){
   
   // At a bucket boundary, the containing room centre may be in the next cell.
   const all=[];for(let a=Math.floor((x-2)/12);a<=Math.floor((x+2)/12);a++)for(let b=Math.floor((z-6)/12);b<=Math.floor((z+6)/12);b++)all.push(...(cells.get(a+','+b)||[]));
   let best=null;for(const r of all){let [lx,lz]=local(r,x,z);if(Math.abs(lx)>1.82||lz<-5.30||lz>5.42||y<r.y-.08||y>=r.y+3.24-.06)continue;if(!best||r.y>best.y)best=r;}
   return best;
 }
 function protectParkour(x,z,y,fx=0,fz=0){
   if(y<-.05||y>20.55)return false;
   // Dorm room and covered corridor, never the end staircases. Preserve
   // conventional jumping and the normal stair route; suppress automated
   // through-wall climb/vault on these stacked residential floors.
   if(coveringFloor(x,z,y)||coveringFloor(x+fx*.55,z+fz*.55,y))return true;
   if(y<4.24){const lower=nearRooms(x,z,4.24,7).find(r=>r.num<300&&Math.abs(x-r.x)<1.82&&local(r,x,z)[1]>=-5.30&&local(r,x,z)[1]<=5.42);return !!lower;}
   return false;
 }
 function headBlocked(x,z,y,size){
   const r=coveringFloor(x,z,y);if(!r)return false;const [,lz]=local(r,x,z),ceiling=r.y+(lz<3.10?2.856:2.99);
   return y<ceiling+.02&&y+size>=ceiling-.025;
 }
 function slabCrossing(x,z,y,tx,tz,ty){
   if(ty<=y+.03)return false;const r=coveringFloor(x,z,y);if(!r)return false;const q=coveringFloor(tx,tz,ty);
   return !!q&&q.name===r.name&&q.y>r.y+.20;
 }
 function near(x,z,y){return nearRooms(x,z,y,7).some(r=>insideRoom(r,x,z,y,1.0));}
 function hit(x,z,y,radius,size,from){
   let out=null,deep=0;
   for(const r of nearRooms(x,z,y,7)){
     if(y+size<r.y||y>r.y+2.20)continue;
     const [lx,lz]=local(r,x,z);if(Math.abs(lx)>2.2||lz<-5.8||lz>4.7)continue;
     const a=active.get(r.id),doors=a?a.doors:doorSpecs.map(doorData);
     for(const d of doors){if(d.opening)continue;
       const v=doorDist(lx,lz,d);const gap=radius+.035;if(v.dist>=gap)continue;
       // Allow escape from an already intersecting moving leaf; no locked player.
       if(from){let [fx,fz]=local(r,from.x,from.z),prev=doorDist(fx,fz,d);if(prev.dist<gap-EPS)continue;
         if(a&&Math.hypot(fx-d.cx,fz-d.cz)<1.20&&Math.abs(d.angle)<1.52)continue;
       }
       const pen=gap-v.dist;if(pen<=deep)continue;deep=pen;const len=v.dist||1;out={x:(v.dx||EPS)/len*(pen+.0001)*r.sign,z:v.dz/len*(pen+.0001)*r.sign,name:r.name+r.num+' 自动门',minY:r.y,maxY:r.y+2.2,b:{name:'宿舍自动门',minY:r.y,maxY:r.y+2.2}};
     }
   }
   return out;
 }
 return {group,rooms:rooms.length,platesCount:plates?.userData?.count||0,inside:(x,z,y)=>rooms.some(r=>insideRoom(r,x,z,y)),near,hit,protectParkour,headBlocked,slabCrossing,update,load,preload,stats:()=>({rooms:rooms.length,active:active.size,maxActive:MAX_ACTIVE,trianglePerRoom:triangles,drawablesPerRoom:drawables,loaded:!!template,error:err,variantCache:variants.size,variantMetrics:[...variants.values()].map(v=>v.userData),activeRooms:[...active.values()].map(a=>a.r.name+a.r.num),activeVariants:[...active.values()].map(a=>({room:a.r.name+a.r.num,variant:a.r.variant}))}),roomList:rooms};
}





