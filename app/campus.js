/*!
 * 云上贵高 · Cloud GuiGao
 * 原创项目主创 / Project Leads: ZYJ & YJY
 * 项目主页: https://guigao.pages.dev/
 * 初始开发年份: 2026
 */
import * as T from 'three';
import {prepareRoomParts} from './dorm.js';

// 材质索引和原 GLB 保持对应。前三个顶点通道分别保存基色、表面属性和黄昏灯色。
function finish(m,lights) {
  const name=m.name, light=lights[name];
  const family= /^Stone\.(School|Rind)$/.test(name)?10 :
    /^(Wood\.|Tree\.Bark|Ref\.(Birch|Mulberry))/.test(name)?11 :
    /^Stone\.Carmine/.test(name)?12 : /^(Red\.(Wine|Rib|Grille))/.test(name)?13 :
    name.startsWith('Glass.')? 7 : name.startsWith('Light.')? 8 :
    name.startsWith('Gold.')? 9 : /^(Grass|Athletics.Turf|Athletics.Stripe)/.test(name)? 1 :
    /^(Paving|Residence.Paver|Stone\.|Ref\.Porcelain|Tile\.Ivory|Tile\.SchoolWhite|Store\.Tile|Bridge\.Paver|Lake\.Paver|Athletics\.Tile)/.test(name)? 2 :
    /^Asphalt/.test(name)? 3 :
    /^(Wall\.|Brick\.|Ref.Brick)/.test(name)? 4 : /^Tile\.(Clay|Red|Grey|Ridge)/.test(name)? 5 :
    /^(Leaf|Canopy|Lotus.Blossom)/.test(name)? 6 : 0;
  const dye=light ? new T.Color('#'+light.hex) : new T.Color(0);
  const rgb=c=>c.toArray().map(v=>Math.round(Math.sqrt(v)*255));
  return [
    [...rgb(m.color),family], [Math.round(255*m.roughness),Math.round(255*m.metalness),
      Math.round(255*Math.sqrt(light? light.strength/20:0)),0],
    [...rgb(dye),Math.round(255*Math.min(1,m.emissive.r))]
  ];
}
const pave=/^(Paving\.|Stone\.|Asphalt|Grass\.|Athletics\.|Lotus\.|Courts\.|Residence.(Timber|Paver)|Brick\.|Ref\.(Brick|Porcelain|Tile)|Store\.Tile|Tile\.Ivory|Tile\.SchoolWhite|Wood\.)/;
const NON_SOLID_MESH=/^(铭文|行道树|紫荆|垂柳|环湖垂柳|球形桂树|灌丛|路灯|草岸|亭周|湖岸提示|食堂 · 悬挂双管|食堂 · 柱装壁扇)/;
const NON_SOLID_MAT=/^(Leaf\.|Canopy\.|Lotus\.(Blossom|Leaf|Bud|Deep|Rose)|Lake\.Jade|Athletics\.Water|Courts\.Wire|Courts\.Net|Athletics\.Net|Light\.)/;
export function addFloor(ground,name,parts,matrices) {
  // 1. 为交互玩家登记全校所有实体 3D 模型（屋顶、花池、石球、桌椅、床柜、看台、栏杆、雨棚等），
  //    使用惰性局部空间索引，零启动开销即可实现任意跳上所有模型且防干涉穿模。
  if(ground.addSolidMesh && !NON_SOLID_MESH.test(name)) {
    for(const {geometry,material} of parts) {
      if(NON_SOLID_MAT.test(material.name)) continue;
      ground.addSolidMesh(geometry,matrices,name,material.name);
    }
  }
  if(/^(铭文|行道树|紫荆|垂柳|环湖垂柳|球形桂树|篮架|灌丛|路灯|校界|分节护栏|亭周|草岸|南门)/.test(name)) return;
  // 床柜、课桌由分层 blocker 限行，不把每张桌面和床板当成常规导航路线地面（保持严格路线验收不变）。
  if(/样板课室|样板床品|连排曲背|取餐窗|悬挂双管/.test(name)) return;
  const furniture=/共享课室|八人寝室/.test(name);
  for(const {geometry,material} of parts) {
    if(furniture && /^(Wood\.|Metal\.)/.test(material.name)) continue;
    const overhead=!pave.test(material.name);
    if(overhead && !/^(Wall\.|Tile\.|Clay\.|Metal\.White)/.test(material.name)) continue;
    for(const mat of matrices) ground.addMesh(geometry,mat,overhead);
  }
}

// 保留每份原网格的一套顶点。远距离仅换索引，省去细小花瓣、风叶、护网与杆件。
export function combine(parts,lights,name) {
  let n=0,k=0;
  for(const {geometry:g} of parts) { n+=g.attributes.position.count; k+=g.index.count; }
  const pos=new Float32Array(n*3), nor=new Int16Array(n*3);
  const buffers=[0,1,2].map(()=>new Uint8Array(n*4));
  const I=n>65535?Uint32Array:Uint16Array, ix=new I(k);
  let base=0,start=0;
  for(const {geometry:g, material:m} of parts) {
    const {position:p,normal:a}=g.attributes;
    pos.set(p.array,base*3);
    const values=finish(m,lights);
    for(let i=0;i<3;i++) {
      const list=buffers[i];
      new Uint32Array(list.buffer).fill(new Uint32Array(Uint8Array.from(values[i]).buffer)[0],base,base+p.count);
    }
    // 每块玻璃面由一对三角形组成。用整窗编号和局部高度控制亮度，避免半扇窗突然截断。
    if(m.name.startsWith('Glass.')) {
      const idx=g.index.array;
      for(let j=0;j<idx.length;j+=6) {
        let low=Infinity,high=-Infinity;
        for(let k=j;k<j+6;k++) {
          const y=p.getY(idx[k]);
          low=Math.min(y,low); high=Math.max(y,high);
        }
        const seed=(Math.imul(j/6+1,73)+start)%251;
        for(let k=j;k<j+6;k++) {
          const pixel=(base+idx[k])*4+3;
          buffers[2][pixel]=seed;
          buffers[1][pixel]=Math.round(255*(p.getY(idx[k])-low)/(high-low||1));
        }
      }
    }
    for(let i=0;i<a.array.length;i++) nor[base*3+i]=Math.round(a.array[i]*32767);
    for(let i=0;i<g.index.count;i++) ix[start++]=base+g.index.array[i];
    base+=p.count;
  }
  const full=new T.BufferGeometry();
  full.setAttribute('position',new T.BufferAttribute(pos,3));
  full.setAttribute('normal',new T.BufferAttribute(nor,3,true));
  ['paint','surface','lamp'].forEach((prop,i)=>full.setAttribute(prop,new T.BufferAttribute(buffers[i],4,true)));
  full.setIndex(new T.BufferAttribute(ix,1));
  full.computeBoundingSphere();
  if(k<870 || name.startsWith('场地') || name.startsWith('铭文')) return [full];
  const smaller=[];
  const plants=/树|紫荆|垂柳|桂树|灌丛|花灌|草岸/.test(name);
  const interior=/共享课室|八人寝室|样板课室|样板床品|连排曲背|取餐窗|悬挂双管/.test(name);
  const cutoff=interior ? .26 : plants ? .145 : .042;
  for(let i=0;i<k;i+=3) {
    const a=ix[i]*3,b=ix[i+1]*3,c=ix[i+2]*3;
    const u=pos[b]-pos[a],v=pos[b+1]-pos[a+1],w=pos[b+2]-pos[a+2];
    const x=pos[c]-pos[a],y=pos[c+1]-pos[a+1],z=pos[c+2]-pos[a+2];
    const area=(v*z-w*y)**2+(w*x-u*z)**2+(u*y-v*x)**2;
    if(area>cutoff*cutoff || buffers[0][4*ix[i]+3]===8 || (plants && Math.abs(v)>.48))
      smaller.push(ix[i],ix[i+1],ix[i+2]);
  }
  if(smaller.length>=.76*k) return [full];
  const far=new T.BufferGeometry();
  for(const [key,val] of Object.entries(full.attributes)) far.setAttribute(key,val);
  far.setIndex(new T.BufferAttribute(new I(smaller),1));
  far.boundingSphere=full.boundingSphere;
  return [full,far];
}
export function assemble(gltf,nav,ground,material) {
  const campus=new T.Group(), groups=new Map(), lod=[],trees=[];
  const stats={sourceMeshes:0,triangles:0,drawables:0,instances:0};
  // Keep enamel doorplate atlas (201-212 / 201-214 across all 590 dorm rooms) outside vertex-color batch
  const plates=gltf.scene.children.find(o=>o.userData?.residence==='plates')||null;
  if(plates) gltf.scene.remove(plates);
  gltf.scene.updateMatrixWorld(true);
  const {associations,json}=gltf.parser;
  gltf.scene.traverse(node=>{
    const n=associations.get(node)?.nodes;
    if(n===undefined) return;
    const id=json.nodes[n].mesh;
    if(id===undefined) return;
    if(!groups.has(id)) groups.set(id,{parts:node.isMesh?[node]:node.children.filter(o=>o.isMesh),matrices:[]});
    groups.get(id).matrices.push(node.matrixWorld);
  });
  function bounds(mesh) {
    if(mesh.isInstancedMesh)return mesh.boundingSphere;
    const g=mesh.geometry;
    if(!g.boundingSphere)g.computeBoundingSphere();
    return g.boundingSphere.clone().applyMatrix4(mesh.matrix);
  }
  function placed(geometry,paint,items) {
    let mesh;
    if(items.length===1) {
      mesh=new T.Mesh(geometry,paint);
      mesh.matrix.copy(items[0]);
    } else {
      mesh=new T.InstancedMesh(geometry,paint,items.length);
      items.forEach((m,i)=>mesh.setMatrixAt(i,m));
      mesh.computeBoundingSphere();
      stats.instances+=items.length;
    }
    mesh.matrixAutoUpdate=false;
    mesh.receiveShadow=true;
    campus.add(mesh);
    return mesh;
  }
  let lake;
  for(const [id,{parts:sourceParts,matrices}] of groups) {
    const name=json.meshes[id].name;
    const parts=id===903?prepareRoomParts(sourceParts):sourceParts;
    stats.sourceMeshes+=parts.length*matrices.length;
    stats.triangles+=parts.reduce((n,p)=>n+p.geometry.index.count/3,0)*matrices.length;
    addFloor(ground,name,parts,matrices);
    // w2 石榴雕塑保留原生烤漆、花岗岩贴图和灯罩材质。
    if(json.meshes[id].extras?.w2Pomegranate) {
      for(const obj of parts) {
        const mesh=placed(obj.geometry,obj.material,matrices);
        mesh.name=name;
        mesh.castShadow=!name.startsWith('铭文');
      }
      continue;
    }
    const indoor=/共享课室|八人寝室|样板课室|样板床品|连排曲背|取餐窗|悬挂双管|学习园地|规范管理|服务至上|洁净餐具/.test(name);
    // 透明隔板与实体家具按同一片区合批，避免逐房间提交绘制。
    const batches=new Map();
    const width=indoor?22:65;
    for(const mat of matrices) {
      const e=mat.elements;
      const tile=Math.floor(e[12]/width)*128+Math.floor(e[14]/width);
      if(!batches.has(tile)) batches.set(tile,[]);
      batches.get(tile).push(mat);
    }
    const opaque=[];
    for(const obj of parts) {
      if(obj.material.name==='Lake.Jade') {
        lake=new T.Mesh(obj.geometry,obj.material);
        lake.applyMatrix4(matrices[0]);
      } else if (obj.material.transparent) {
        // 其它透明面仍独立排序，泳池只使用自身材质。
        if(indoor || id===903) {
          for(const items of batches.values()) {
            const sheet=placed(obj.geometry,obj.material,items);
            if(id===903)sheet.name="宿舍真实透明玻璃"; lod.push({mesh:sheet,bound:bounds(sheet),limit:id===903?90:70});
          }
        } else for(const mat of matrices) placed(obj.geometry,obj.material,[mat]);
      } else opaque.push(obj);
    }
    if(!opaque.length) continue;
    const [near,far]=combine(opaque,nav.lighting.evening,name);
    if(name.startsWith('行道树 · 林带'))trees.push(near);
    const lettering=name.startsWith('铭文');
    for(const items of batches.values()) {
      const mesh=placed(near,material,items);
      mesh.name=name;
      mesh.castShadow=!/^场地|^铭文/.test(name);
      const bound=bounds(mesh);
      if(indoor || far || lettering || bound.radius<1.6)
        lod.push({mesh,near,far,bound,indoor,plant:/树|紫荆|垂柳|桂树|灌丛|花灌/.test(name),limit:indoor?70:lettering?135:bound.radius<1.6?205:Infinity});
    }
  }
  stats.drawables=campus.children.length+1;
  campus.updateMatrixWorld(true);
  campus.matrixWorldAutoUpdate=false;
  for(const c of campus.children) c.matrixWorldAutoUpdate=false;
  return {campus,lake,stats,trees,plates,update(eye) {
    for(const {mesh,near,far,bound,indoor,plant,limit} of lod) {
      const d=eye.distanceTo(bound.center)-bound.radius;
      mesh.visible=d<limit;
      if(far) mesh.geometry=d>(indoor?18:plant?56:88)?far:near;
    }
  }};
}


