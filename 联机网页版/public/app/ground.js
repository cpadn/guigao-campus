import * as T from 'three';

// Three.js 坐标，米。
// 非交互模式（路线验收）严格遵循导航网与 blocker，保持 4,214+ 次双向路线 0 偏差；
// 交互模式（玩家漫游）支持全校任意实体 3D 模型跳跃落脚、防模型干涉卡死与单人飞行即时落地。
const radius = .34, body = 1.69, crouchBody = 1.05, step = .205, curbStep = .34;
const key = (x,z) => Math.floor(x/6)*1024 + Math.floor(z/6);
const clamp = (x,a,b) => x<a ? a : x>b ? b : x;
const NO_VAULT = /水面|泳池|外沿|校界|塔楼|主墙|内厅北墙|外墙|墙体|山体/;
const WATER_OR_EDGE = /水面|泳池|外沿|校界/;
const TREE_OR_WATER = /水面|泳池|外沿|校界|乔木|紫荆|垂柳|院树|幼树支架/;
const STRUCTURAL_WALL = /水面|泳池|外沿|校界|外墙|主墙|内厅北墙|山体/;
// 跨多层的扶手导航盒没有实体墙高，漫游镜头以此处的真实网格为准。
const STAIR_RAIL = /扶手$|梯侧护栏$|井口横栏$|洞口护栏$|梯顶层护栏$/;

function index(grid, data, x1,z1,x2,z2, pad=0) {
  for(let i=Math.floor((x1-pad)/6); i<=Math.floor((x2+pad)/6); ++i)
    for(let j=Math.floor((z1-pad)/6); j<=Math.floor((z2+pad)/6); ++j) {
      const k=i*1024+j;
      let items=grid.get(k);
      if(!items) grid.set(k,items=[]);
      items.push(data);
    }
}
function face(grid, x,y,z,bx,by,bz,cx,cy,cz, solid=false, stairs=null) {
  const u=bx-x, v=bz-z, s=cx-x, t=cz-z, d=u*t-v*s;
  if (Math.abs(d)<1e-10 || (solid && (d>-.0004 || Math.max(y,by,cy)<-4.1))) return;
  const x0=Math.min(x,bx,cx), x1=Math.max(x,bx,cx), z0=Math.min(z,bz,cz), z1=Math.max(z,bz,cz);
  const tri={x0,x1,z0,z1,x,y,z,ux:t/d,uz:-s/d,vx:-v/d,vz:u/d,dy:by-y,ey:cy-y};
  index(grid,tri,x0,z0,x1,z1,1e-9);
  if(stairs) index(stairs,tri,x0,z0,x1,z1,1e-9);
}
function cast(grid,x,z,lo=-Infinity,hi=Infinity) {
  const list=grid.get(key(x,z));
  let h=-Infinity;
  if (list) for(const t of list) {
    if(x<t.x0-1e-9 || z<t.z0-1e-9 || x>t.x1+1e-9 || z>t.z1+1e-9) continue;
    const dx=x-t.x,dz=z-t.z,u=t.ux*dx+t.uz*dz,v=t.vx*dx+t.vz*dz;
    if(u < -1e-9 || v < -1e-9 || u+v>1.000000001) continue;
    const y=t.y+u*t.dy+v*t.ey;
    if(y>h && y>=lo && y<=hi) h=y;
  }
  return h;
}
function inside(x,z,points) {
  let yes=false;
  for(let i=0,j=points.length-1; i<points.length; j=i++) {
    const a=points[i],b=points[j];
    if((a[1]>z)!=(b[1]>z) && x<(b[0]-a[0])*(z-a[1])/(b[1]-a[1])+a[0]) yes=!yes;
  }
  return yes;
}
function pointOnBlockerXZ(x,z,b,pad=.08) {
  if(b.polygon) {
    if(inside(x,z,b.polygon)) return true;
    const pts=b.polygon, r2=pad*pad;
    for(let i=0;i<pts.length;i++) {
      const [ax,az]=pts[i], [cx,cz]=pts[(i+1)%pts.length];
      const dx=cx-ax, dz=cz-az, inv=1/(dx*dx+dz*dz||1);
      const t=clamp(((x-ax)*dx+(z-az)*dz)*inv,0,1);
      const ex=x-ax-dx*t, ez=z-az-dz*t;
      if(ex*ex+ez*ez<=r2) return true;
    }
    return false;
  }
  if(b.center) {
    const r=(b.radius||0)+pad;
    const dx=x-b.center[0], dz=z-b.center[1];
    return dx*dx+dz*dz<=r*r;
  }
  if(b.line) {
    const r=(b.radius||0)+pad, r2=r*r;
    const pts=b.line;
    for(let i=0;i<pts.length-1;i++) {
      const [ax,az]=pts[i], [cx,cz]=pts[i+1];
      const dx=cx-ax, dz=cz-az, inv=1/(dx*dx+dz*dz||1);
      const t=clamp(((x-ax)*dx+(z-az)*dz)*inv,0,1);
      const ex=x-ax-dx*t, ez=z-az-dz*t;
      if(ex*ex+ez*ez<=r2) return true;
    }
  }
  return false;
}
const obstacles = (grid,b) => {
  const r=b.radius || 0;
  const pts=b.polygon || b.line || [b.center];
  const n=b.line?pts.length-1:pts.length;
  for(let j=0;j<n;j++) {
    const [x,z]=pts[j], [a,c]=pts[(j+1)%pts.length];
    const dx=a-x,dz=c-z;
    index(grid,{x,z,dx,dz,inv:1/(dx*dx+dz*dz || 1),r,b,rail:STAIR_RAIL.test(b.name)}, Math.min(x,a),Math.min(z,c),Math.max(x,a),Math.max(z,c), r+radius+.1);
  }
};

// 惰性构建局部空间向上三角形加速网格（每个唯一几何体至多构建一次，兼容全校海量实例化）
function buildUprightIndex(entry) {
  const g=entry.geometry;
  const pos=g.getAttribute('position'), ix=g.index?g.index.array:null;
  const count=ix?ix.length:pos.count;
  const bb=entry.localBox;
  const span=Math.max(bb.max.x-bb.min.x, bb.max.z-bb.min.z, 1);
  const cell=clamp(span/14, .45, 3.2);
  const grid=new Map();
  const lkey=(cx,cz)=>cx*4096+cz;
  for(let j=0;j<count;j+=3) {
    const ia=ix?ix[j]:j, ib=ix?ix[j+1]:j+1, ic=ix?ix[j+2]:j+2;
    const ax=pos.getX(ia), ay=pos.getY(ia), az=pos.getZ(ia);
    const bx=pos.getX(ib), by=pos.getY(ib), bz=pos.getZ(ib);
    const cx=pos.getX(ic), cy=pos.getY(ic), cz=pos.getZ(ic);
    const ex=bx-ax, ey=by-ay, ez=bz-az;
    const fx=cx-ax, fy=cy-ay, fz=cz-az;
    // 法向量 (B-A) x (C-A)
    const nx=ey*fz-ez*fy, ny=ez*fx-ex*fz, nz=ex*fy-ey*fx;
    const len2=nx*nx+ny*ny+nz*nz;
    if(len2<1e-10) continue;
    // 支持双面实体顶部（取 |ny| >= 0.45 过滤垂直立面与极陡斜坡，确保单面反绕顶板也能稳妥站立）
    const invLen=1/Math.sqrt(len2);
    if(Math.abs(ny)*invLen < .45) continue;
    const d=ex*fz-ez*fx;
    if(Math.abs(d)<1e-10) continue;
    const x0=Math.min(ax,bx,cx), x1=Math.max(ax,bx,cx);
    const z0=Math.min(az,bz,cz), z1=Math.max(az,bz,cz);
    const tri={x0,x1,z0,z1,x:ax,y:ay,z:az,ux:fz/d,uz:-fx/d,vx:-ez/d,vz:ex/d,dy:by-ay,ey:cy-ay};
    const gx0=Math.floor(x0/cell), gx1=Math.floor(x1/cell);
    const gz0=Math.floor(z0/cell), gz1=Math.floor(z1/cell);
    for(let gx=gx0;gx<=gx1;gx++) for(let gz=gz0;gz<=gz1;gz++) {
      const k=lkey(gx,gz);
      let list=grid.get(k);
      if(!list) grid.set(k,list=[]);
      list.push(tri);
    }
  }
  entry.cell=cell;
  entry.uprightGrid=grid;
}

// 倾斜实例（非纯 Y 轴旋转）使用局部 Möller–Trumbore 射线求交
function buildTiltedList(entry) {
  const g=entry.geometry;
  const pos=g.getAttribute('position'), ix=g.index?g.index.array:null;
  const count=ix?ix.length:pos.count;
  const tris=new Float32Array(count*3);
  for(let j=0;j<count;j++) {
    const i=ix?ix[j]:j;
    tris[j*3]=pos.getX(i); tris[j*3+1]=pos.getY(i); tris[j*3+2]=pos.getZ(i);
  }
  entry.tiltedTris=tris;
}

// 为实体网格惰性构建扁平 AABB-BVH，支持 60fps 极速精确 3D 射线检测（防镜头穿墙 + 严格飞行碰撞）
const _bvhStack=new Int32Array(128);
function buildRayBVH(entry) {
  const g=entry.geometry;
  const pos=g.getAttribute('position'), ix=g.index?g.index.array:null;
  const triCount=Math.floor((ix?ix.length:pos.count)/3);
  if(triCount<=0) {entry.bvh={nodes:new Float32Array(0),tris:new Float32Array(0),triCount:0};return;}
  const tris=new Float32Array(triCount*9);
  const tMinX=new Float32Array(triCount), tMaxX=new Float32Array(triCount);
  const tMinY=new Float32Array(triCount), tMaxY=new Float32Array(triCount);
  const tMinZ=new Float32Array(triCount), tMaxZ=new Float32Array(triCount);
  const tCen=new Float32Array(triCount*3);
  const order=new Int32Array(triCount);
  for(let t=0;t<triCount;t++) {
    order[t]=t;
    const j=t*3;
    const ia=ix?ix[j]:j, ib=ix?ix[j+1]:j+1, ic=ix?ix[j+2]:j+2;
    const ax=pos.getX(ia), ay=pos.getY(ia), az=pos.getZ(ia);
    const bx=pos.getX(ib), by=pos.getY(ib), bz=pos.getZ(ib);
    const cx=pos.getX(ic), cy=pos.getY(ic), cz=pos.getZ(ic);
    const o=t*9;
    tris[o]=ax; tris[o+1]=ay; tris[o+2]=az;
    tris[o+3]=bx-ax; tris[o+4]=by-ay; tris[o+5]=bz-az;
    tris[o+6]=cx-ax; tris[o+7]=cy-ay; tris[o+8]=cz-az;
    tMinX[t]=ax<bx?(ax<cx?ax:cx):(bx<cx?bx:cx);
    tMaxX[t]=ax>bx?(ax>cx?ax:cx):(bx>cx?bx:cx);
    tMinY[t]=ay<by?(ay<cy?ay:cy):(by<cy?by:cy);
    tMaxY[t]=ay>by?(ay>cy?ay:cy):(by>cy?by:cy);
    tMinZ[t]=az<bz?(az<cz?az:cz):(bz<cz?bz:cz);
    tMaxZ[t]=az>bz?(az>cz?az:cz):(bz>cz?bz:cz);
    tCen[t*3]=(ax+bx+cx)*(1/3);
    tCen[t*3+1]=(ay+by+cy)*(1/3);
    tCen[t*3+2]=(az+bz+cz)*(1/3);
  }
  // 节点布局：每节点 8 float (minX,minY,minZ,maxX,maxY,maxZ, leftOrFirst, rightOrNegCount)
  // 若 slot[7] < 0，表示叶节点，起始三角形下标为 slot[6]，数量为 -slot[7]
  const maxNodes=Math.max(2,triCount*2);
  const nodes=new Float32Array(maxNodes*8);
  let nodePtr=0;
  function buildNode(start,end) {
    const idx=nodePtr++;
    const base=idx*8;
    let x0=Infinity,y0=Infinity,z0=Infinity,x1=-Infinity,y1=-Infinity,z1=-Infinity;
    let cx0=Infinity,cy0=Infinity,cz0=Infinity,cx1=-Infinity,cy1=-Infinity,cz1=-Infinity;
    for(let i=start;i<end;i++) {
      const t=order[i];
      if(tMinX[t]<x0)x0=tMinX[t]; if(tMaxX[t]>x1)x1=tMaxX[t];
      if(tMinY[t]<y0)y0=tMinY[t]; if(tMaxY[t]>y1)y1=tMaxY[t];
      if(tMinZ[t]<z0)z0=tMinZ[t]; if(tMaxZ[t]>z1)z1=tMaxZ[t];
      const cx=tCen[t*3], cy=tCen[t*3+1], cz=tCen[t*3+2];
      if(cx<cx0)cx0=cx; if(cx>cx1)cx1=cx;
      if(cy<cy0)cy0=cy; if(cy>cy1)cy1=cy;
      if(cz<cz0)cz0=cz; if(cz>cz1)cz1=cz;
    }
    nodes[base]=x0; nodes[base+1]=y0; nodes[base+2]=z0;
    nodes[base+3]=x1; nodes[base+4]=y1; nodes[base+5]=z1;
    const count=end-start;
    if(count<=8) {
      nodes[base+6]=start; nodes[base+7]=-count;
      return idx;
    }
    const ex=cx1-cx0, ey=cy1-cy0, ez=cz1-cz0;
    const axis=ex>=ey?(ex>=ez?0:2):(ey>=ez?1:2);
    const mid=axis===0?(cx0+cx1)*.5:(axis===1?(cy0+cy1)*.5:(cz0+cz1)*.5);
    let l=start, r=end-1;
    while(l<=r) {
      if(tCen[order[l]*3+axis]<mid) l++;
      else {const tmp=order[l]; order[l]=order[r]; order[r]=tmp; r--;}
    }
    if(l===start || l===end) l=(start+end)>>1;
    nodes[base+6]=buildNode(start,l);
    nodes[base+7]=buildNode(l,end);
    return idx;
  }
  buildNode(0,triCount);
  // 重排三角形以获得连续内存访问
  const packed=new Float32Array(triCount*9);
  const detail=entry.trim ? new Uint8Array(triCount) : null;
  for(let i=0;i<triCount;i++) {
    const src=order[i]*9, dst=i*9;
    for(let k=0;k<9;k++) packed[dst+k]=tris[src+k];
    if(detail) {
      // 面积的两倍除以最长边即最小高。同材质的大面、柱体和完整踏板仍需挡镜头。
      const ax=tris[src+3],ay=tris[src+4],az=tris[src+5];
      const bx=tris[src+6],by=tris[src+7],bz=tris[src+8];
      const cross2=(ay*bz-az*by)**2+(az*bx-ax*bz)**2+(ax*by-ay*bx)**2;
      const edge2=Math.max(ax*ax+ay*ay+az*az,bx*bx+by*by+bz*bz,(ax-bx)**2+(ay-by)**2+(az-bz)**2);
      detail[i]=cross2<entry.trim*entry.trim*edge2;
    }
  }
  entry.bvh={nodes:nodes.slice(0,nodePtr*8),tris:packed,triCount,detail};
}

function rayAABB(ox,oy,oz,ix,iy,iz,x0,y0,z0,x1,y1,z1,maxT) {
  let t1=(x0-ox)*ix, t2=(x1-ox)*ix;
  let tmin=t1<t2?t1:t2, tmax=t1>t2?t1:t2;
  t1=(y0-oy)*iy; t2=(y1-oy)*iy;
  const tymin=t1<t2?t1:t2, tymax=t1>t2?t1:t2;
  if(tymin>tmin) tmin=tymin;
  if(tymax<tmax) tmax=tymax;
  t1=(z0-oz)*iz; t2=(z1-oz)*iz;
  const tzmin=t1<t2?t1:t2, tzmax=t1>t2?t1:t2;
  if(tzmin>tmin) tmin=tzmin;
  if(tzmax<tmax) tmax=tzmax;
  return tmax>=Math.max(0,tmin) && tmin<=maxT;
}

function intersectRayBVH(bvh,ox,oy,oz,dx,dy,dz,maxT,roaming) {
  if(!bvh.triCount) return maxT;
  const nodes=bvh.nodes, tris=bvh.tris;
  const ix=Math.abs(dx)>1e-9?1/dx:1e9, iy=Math.abs(dy)>1e-9?1/dy:1e9, iz=Math.abs(dz)>1e-9?1/dz:1e9;
  let best=maxT;
  if(!rayAABB(ox,oy,oz,ix,iy,iz,nodes[0],nodes[1],nodes[2],nodes[3],nodes[4],nodes[5],best)) return best;
  let sp=0;
  _bvhStack[sp++]=0;
  while(sp>0) {
    const idx=_bvhStack[--sp]*8;
    if(!rayAABB(ox,oy,oz,ix,iy,iz,nodes[idx],nodes[idx+1],nodes[idx+2],nodes[idx+3],nodes[idx+4],nodes[idx+5],best)) continue;
    const right=nodes[idx+7];
    if(right<0) {
      const start=nodes[idx+6], end=start-right;
      for(let t=start;t<end;t++) {
        if(roaming && bvh.detail?.[t]) continue;
        const o=t*9;
        const e1x=tris[o+3], e1y=tris[o+4], e1z=tris[o+5];
        const e2x=tris[o+6], e2y=tris[o+7], e2z=tris[o+8];
        const px=dy*e2z-dz*e2y, py=dz*e2x-dx*e2z, pz=dx*e2y-dy*e2x;
        const det=e1x*px+e1y*py+e1z*pz;
        if(Math.abs(det)<1e-8) continue;
        const invDet=1/det;
        const sx=ox-tris[o], sy=oy-tris[o+1], sz=oz-tris[o+2];
        const u=(sx*px+sy*py+sz*pz)*invDet;
        if(u<-1e-5 || u>1.00001) continue;
        const qx=sy*e1z-sz*e1y, qy=sz*e1x-sx*e1z, qz=sx*e1y-sy*e1x;
        const v=(dx*qx+dy*qy+dz*qz)*invDet;
        if(v<-1e-5 || u+v>1.00001) continue;
        const dist=(e2x*qx+e2y*qy+e2z*qz)*invDet;
        if(dist>1e-4 && dist<best) best=dist;
      }
    } else {
      _bvhStack[sp++]=nodes[idx+6];
      _bvhStack[sp++]=right;
    }
  }
  return best;
}

const _tmpV0=new T.Vector3(), _tmpV1=new T.Vector3();

// 只在关闭穿透时执行。用人物半径的外切多边形裁剪三角形，得到整条竖直
// 通道被实体占用的高度区间。这样连与移动方向平行的薄墙也不会漏掉。
const flightHull=Array.from({length:24},(_,i)=>[Math.cos(i*Math.PI/12),Math.sin(i*Math.PI/12)]);
function flightMeshSpans(inst,x,z,spans,crossings) {
  if(!inst.inv) inst.inv=inst.mat.clone().invert();
  if(!inst.entry.bvh) buildRayBVH(inst.entry);
  const {nodes,tris,triCount}=inst.entry.bvh;
  if(!triCount) return;
  const r=radius+.004;
  const {min,max}=new T.Box3(
    new T.Vector3(x-r,inst.minY-.01,z-r),new T.Vector3(x+r,inst.maxY+.01,z+r)
  ).applyMatrix4(inst.inv);
  const stack=[0], a=new T.Vector3(), b=new T.Vector3(), c=new T.Vector3(), hit=new T.Vector3();
  const ray=new T.Ray(new T.Vector3(x,inst.minY-1,z),new T.Vector3(0,1,0));
  const flip=inst.mat.determinant()<0?-1:1;
  while(stack.length) {
    const i=stack.pop()*8;
    if(nodes[i]>max.x || nodes[i+1]>max.y || nodes[i+2]>max.z ||
       nodes[i+3]<min.x || nodes[i+4]<min.y || nodes[i+5]<min.z) continue;
    const left=nodes[i+6], right=nodes[i+7];
    if(right>=0) {stack.push(left,right); continue;}
    for(let t=left;t<left-right;t++) {
      const o=t*9;
      a.fromArray(tris,o);
      b.fromArray(tris,o+3).add(a).applyMatrix4(inst.mat);
      c.fromArray(tris,o+6).add(a).applyMatrix4(inst.mat);
      a.applyMatrix4(inst.mat);
      if(Math.min(a.x,b.x,c.x)>x+r || Math.max(a.x,b.x,c.x)<x-r ||
         Math.min(a.z,b.z,c.z)>z+r || Math.max(a.z,b.z,c.z)<z-r) continue;
      // 厚实体内部可能完全不碰到侧面。按同一实例的出入面补齐实体内部，
      // 不把本层顶面到下一层底面间的房间判成实心。
      if(ray.intersectTriangle(a,b,c,false,hit)) {
        const ny=(b.z-a.z)*(c.x-a.x)-(b.x-a.x)*(c.z-a.z);
        let faces=crossings.get(inst.mat);
        if(!faces) crossings.set(inst.mat,faces=[]);
        faces.push([hit.y,ny*flip>0]);
      }
      let poly=[a,b,c];
      for(const [nx,nz] of flightHull) {
        const clipped=[];
        let p=poly[poly.length-1], d=(p.x-x)*nx+(p.z-z)*nz-radius;
        for(const q of poly) {
          const e=(q.x-x)*nx+(q.z-z)*nz-radius;
          if((e>0)!==(d>0)) clipped.push(p.clone().lerp(q,d/(d-e)));
          if(e<=0) clipped.push(q);
          p=q; d=e;
        }
        poly=clipped;
        if(!poly.length) break;
      }
      if(!poly.length) continue;
      let lo=Infinity, hi=-Infinity;
      for(const p of poly) {lo=Math.min(lo,p.y);hi=Math.max(hi,p.y);}
      spans.push([lo,hi]);
    }
  }
}

export class Ground {
  constructor(nav) {
    this.nav=nav;
    this.tiles=new Map();
    this.upper=new Map();
    this.model=new Map();
    this.ceiling=new Map();
    this.walls=new Map();
    this.solidGrid=new Map();
    this.solidGeomMap=new WeakMap();
    this.warmMeshes=[];
    this.standableBlockers=new Map();
    this.boundary=nav.ground.boundary;
    this.waterPolygon=nav.water?.polygon||null;
    this.waterHeight=nav.water?.height??-2.82;
    this.frozenLake=false;
    this._raySeq=0;

    this.stairs=new Map();
    for(const [surfaces,grid] of [[nav.surfaces,this.tiles],[nav.upperSurfaces,this.upper]]) {
      for(const s of surfaces) {
        const stair=s.kind==='stairs' || s.kind==='step' ||
          (s.kind==='landing' && /梯|台阶|折返|休息台|半层|缓步/.test(s.name));
        for(const [a,b,c] of s.triangles) face(grid,...a,...b,...c,false,stair?this.stairs:null);
      }
    }
    // 门宽由两侧实体限定。另按净高给镜头与跳跃补上门楣。
    for(const {left:l,right:r,clearHeight,name} of nav.openings) {
      const y=Math.min(l[1],r[1])+clearHeight;
      obstacles(this.walls,{name,line:[[l[0],l[2]],[r[0],r[2]]],minY:y,maxY:y+.17});
    }
    for(const b of nav.blockers) {
      obstacles(this.walls,b);
      // 同时登记所有非水体/非树木/非校界的实体阻挡顶面，作为 3D 网格间隙防坠落兜底
      if(!TREE_OR_WATER.test(b.name) && b.maxY>-3.5 && b.maxY<45) {
        let x0=Infinity,z0=Infinity,x1=-Infinity,z1=-Infinity;
        if(b.polygon) {
          for(const [px,pz] of b.polygon) {
            if(px<x0)x0=px; if(px>x1)x1=px; if(pz<z0)z0=pz; if(pz>z1)z1=pz;
          }
        } else if(b.line) {
          const r=b.radius||0;
          for(const [px,pz] of b.line) {
            if(px-r<x0)x0=px-r; if(px+r>x1)x1=px+r; if(pz-r<z0)z0=pz-r; if(pz+r>z1)z1=pz+r;
          }
        } else if(b.center) {
          const r=b.radius||.18;
          x0=b.center[0]-r; x1=b.center[0]+r; z0=b.center[1]-r; z1=b.center[1]+r;
        }
        if(x0<=x1 && x1-x0<160 && z1-z0<160) index(this.standableBlockers,b,x0,z0,x1,z1,.12);
      }
    }
    // 外部道路的首末采样点正好位于地块边缘，给校外衔接地带预留 1% 的收步空间。
    const edge=nav.ground.boundary.map(([x,z])=>[x*1.01,(z+275)*1.01-275]);
    obstacles(this.walls,{name:'场地外沿',minY:-6,maxY:8,line:[...edge,edge[0]]});
  }

  // 登记全校所有可站立实体 3D 模型实例（仅记录世界包围盒与逆矩阵，具体三角形网格按需惰性构建）
  addSolidMesh(geometry,matrices,name='',material='') {
    if(!geometry.boundingBox) geometry.computeBoundingBox();
    const bb=geometry.boundingBox;
    if(!bb) return;
    let entry=this.solidGeomMap.get(geometry);
    if(!entry) {
      const stair=/梯|台阶/.test(name);
      const rods=(stair || /课室|寝室|连排曲背|餐桌/.test(name)) && /^(Steel\.Brushed|Metal\.(Frame|White|Aluminium|Zinc))$/.test(material);
      const edging=stair && /^(Ref\.Grout|Paving\.Joint|Stone\.Slate)$/.test(material);
      const trim=rods ? .075 : edging ? .035 : 0;
      entry={geometry,localBox:bb.clone(),uprightGrid:null,tiltedTris:null,bvh:null,cell:1,trim};
      this.solidGeomMap.set(geometry,entry);
      const triangles=(geometry.index?.count ?? geometry.attributes.position.count)/3;
      if(triangles>=12000 || (matrices.length>1 && triangles>=3000)) this.warmMeshes.push(entry);
    }
    const min=bb.min, max=bb.max;
    const corners=[
      [min.x,min.y,min.z],[max.x,min.y,min.z],[min.x,max.y,min.z],[max.x,max.y,min.z],
      [min.x,min.y,max.z],[max.x,min.y,max.z],[min.x,max.y,max.z],[max.x,max.y,max.z]
    ];
    for(const mat of matrices) {
      const m=mat.elements;
      let x0=Infinity,y0=Infinity,z0=Infinity,x1=-Infinity,y1=-Infinity,z1=-Infinity;
      for(let i=0;i<8;i++) {
        const [cx,cy,cz]=corners[i];
        const wx=m[0]*cx+m[4]*cy+m[8]*cz+m[12];
        const wy=m[1]*cx+m[5]*cy+m[9]*cz+m[13];
        const wz=m[2]*cx+m[6]*cy+m[10]*cz+m[14];
        if(wx<x0)x0=wx; if(wx>x1)x1=wx;
        if(wy<y0)y0=wy; if(wy>y1)y1=wy;
        if(wz<z0)z0=wz; if(wz>z1)z1=wz;
      }
      if(y1<-4.0 || x1-x0>320 || z1-z0>320) continue;
      // 判定是否为纯竖直朝向（局部 +Y 与世界 +Y 一致，占全校 96.7%）
      const upright=Math.abs(m[1])<1e-4 && Math.abs(m[9])<1e-4 && Math.abs(m[4])<1e-4 && Math.abs(m[6])<1e-4 && m[5]>1e-4;
      const inst={entry,mat,inv:null,upright,minX:x0,maxX:x1,minY:y0,maxY:y1,minZ:z0,maxZ:z1,name};
      index(this.solidGrid,inst,x0,z0,x1,z1,.04);
    }
  }

  // 利用着色器编译的空档分帧预热大网格及复用率高的室内网格。未轮到的仍可立即精确查询。
  warmSolids() {
    // 先让小批量的共享网格跑热几何计算，再处理万面以上的单体。
    const queue=this.warmMeshes.sort((a,b)=>b.geometry.attributes.position.count-a.geometry.attributes.position.count);
    const warm=()=>{
      const entry=queue.pop();
      if(!entry) return;
      if(!entry.bvh) buildRayBVH(entry);
      if(!entry.uprightGrid) buildUprightIndex(entry);
      if(queue.length) requestAnimationFrame(warm);
    };
    requestAnimationFrame(warm);
  }

  // 查询 (x,z) 处所有实体 3D 模型表面在 [lo, hi] 高度区间内的最高落脚点
  castSolid3D(x,z,lo=-Infinity,hi=Infinity) {
    const list=this.solidGrid.get(key(x,z));
    if(!list) return -Infinity;
    let best=-Infinity;
    for(let i=0;i<list.length;i++) {
      const inst=list[i];
      if(x<inst.minX-.02 || x>inst.maxX+.02 || z<inst.minZ-.02 || z>inst.maxZ+.02) continue;
      if(inst.maxY<lo || inst.minY>hi || inst.maxY<=best) continue;
      if(!inst.inv) inst.inv=inst.mat.clone().invert();
      const im=inst.inv.elements, wm=inst.mat.elements;
      if(inst.upright) {
        if(!inst.entry.uprightGrid) buildUprightIndex(inst.entry);
        const lx=im[0]*x+im[8]*z+im[12];
        const lz=im[2]*x+im[10]*z+im[14];
        const cell=inst.entry.cell;
        const tris=inst.entry.uprightGrid.get(Math.floor(lx/cell)*4096+Math.floor(lz/cell));
        if(!tris) continue;
        const sy=wm[5], ty=wm[13];
        for(let tIdx=0;tIdx<tris.length;tIdx++) {
          const t=tris[tIdx];
          if(lx<t.x0-1e-6 || lz<t.z0-1e-6 || lx>t.x1+1e-6 || lz>t.z1+1e-6) continue;
          const dx=lx-t.x, dz=lz-t.z;
          const u=t.ux*dx+t.uz*dz, v=t.vx*dx+t.vz*dz;
          if(u<-1e-6 || v<-1e-6 || u+v>1.000001) continue;
          const wy=(t.y+u*t.dy+v*t.ey)*sy+ty;
          if(wy>best && wy>=lo && wy<=hi) best=wy;
        }
      } else {
        // 倾斜实体：在局部空间执行垂直向下射线求交
        if(!inst.entry.tiltedTris) buildTiltedList(inst.entry);
        const topY=Math.min(hi,inst.maxY+.05);
        _tmpV0.set(x,topY,z).applyMatrix4(inst.inv);
        _tmpV1.set(x,topY-1,z).applyMatrix4(inst.inv).sub(_tmpV0);
        const ox=_tmpV0.x, oy=_tmpV0.y, oz=_tmpV0.z;
        const rx=_tmpV1.x, ry=_tmpV1.y, rz=_tmpV1.z;
        const tris=inst.entry.tiltedTris;
        for(let k=0;k<tris.length;k+=9) {
          const ax=tris[k], ay=tris[k+1], az=tris[k+2];
          const e1x=tris[k+3]-ax, e1y=tris[k+4]-ay, e1z=tris[k+5]-az;
          const e2x=tris[k+6]-ax, e2y=tris[k+7]-ay, e2z=tris[k+8]-az;
          const px=ry*e2z-rz*e2y, py=rz*e2x-rx*e2z, pz=rx*e2y-ry*e2x;
          const det=e1x*px+e1y*py+e1z*pz;
          if(Math.abs(det)<1e-8) continue;
          const invDet=1/det;
          const sx=ox-ax, sy=oy-ay, sz=oz-az;
          const u=(sx*px+sy*py+sz*pz)*invDet;
          if(u<-1e-5 || u>1.00001) continue;
          const qx=sy*e1z-sz*e1y, qy=sz*e1x-sx*e1z, qz=sx*e1y-sy*e1x;
          const v=(rx*qx+ry*qy+rz*qz)*invDet;
          if(v<-1e-5 || u+v>1.00001) continue;
          const dist=(e2x*qx+e2y*qy+e2z*qz)*invDet;
          if(dist<0) continue;
          const wy=topY-dist;
          if(wy<=best || wy<lo || wy>hi) continue;
          // 验证世界法线足够朝上（可站立而非垂直侧墙）
          const lnx=e1y*e2z-e1z*e2y, lny=e1z*e2x-e1x*e2z, lnz=e1x*e2y-e1y*e2x;
          const wnx=wm[0]*lnx+wm[4]*lny+wm[8]*lnz;
          const wny=wm[1]*lnx+wm[5]*lny+wm[9]*lnz;
          const wnz=wm[2]*lnx+wm[6]*lny+wm[10]*lnz;
          const wlen=Math.hypot(wnx,wny,wnz);
          if(wlen>1e-6 && Math.abs(wny)/wlen>=.45) best=wy;
        }
      }
    }
    return best;
  }

  // 查询实体阻挡顶面（作为镂空道具/护栏/小体量物体的兜底站立面）
  castBlockerTop(x,z,lo=-Infinity,hi=Infinity) {
    const list=this.standableBlockers.get(key(x,z));
    if(!list) return -Infinity;
    let best=-Infinity;
    for(let i=0;i<list.length;i++) {
      const b=list[i];
      if(b.maxY<=best || b.maxY<lo || b.maxY>hi) continue;
      if(pointOnBlockerXZ(x,z,b,.08)) best=b.maxY;
    }
    return best;
  }

  // 从可见的共享地面网格提取向上的三角形。用空间格子筛选，移动时无需遍历场景。
  addMesh(geometry,matrix,overhead=false) {
    const point=geometry.getAttribute('position'), ix=geometry.index.array, m=matrix.elements;
    const verts=new Float32Array(point.count*3);
    for(let i=0;i<point.count;++i) {
      const x=point.getX(i), y=point.getY(i), z=point.getZ(i);
      verts[3*i]=m[0]*x+m[4]*y+m[8]*z+m[12];
      verts[3*i+1]=m[1]*x+m[5]*y+m[9]*z+m[13];
      verts[3*i+2]=m[2]*x+m[6]*y+m[10]*z+m[14];
    }
    for(let j=0;j<ix.length;j+=3) {
      const a=ix[j]*3,b=ix[j+1]*3,c=ix[j+2]*3;
      const top=Math.max(verts[a+1],verts[b+1],verts[c+1]);
      if(top>1.5) {
        const area=(verts[b]-verts[a])*(verts[c+2]-verts[a+2])-(verts[b+2]-verts[a+2])*(verts[c]-verts[a]);
        if(area>.14) face(this.ceiling,verts[a],verts[a+1],verts[a+2],verts[b],verts[b+1],verts[b+2],verts[c],verts[c+1],verts[c+2]);
      }
      if(!overhead) face(this.model,verts[a],verts[a+1],verts[a+2],verts[b],verts[b+1],verts[b+2],verts[c],verts[c+1],verts[c+2],true);
    }
  }

  isOnFrozenLake(x,z) {
    return this.frozenLake && this.waterPolygon && inside(x,z,this.waterPolygon);
  }
  level(x,z,feet=-Infinity,maxStep=step) {
    const h=cast(this.tiles,x,z);
    // 湖心缺少导航面，先比较真实高程，避免默认的 0 米盖过负高程冰面。
    const base=this.isOnFrozenLake(x,z)?Math.max(h,this.waterHeight):(h===-Infinity?0:h);
    return feet===-Infinity?base:Math.max(base,cast(this.upper,x,z,-Infinity,feet+maxStep));
  }
  height(x,z,feet=-Infinity,maxStep=step,free=false,prevY=feet) {
    const h=this.level(x,z,feet,maxStep);
    // 仅接纳同一层的薄饰面，保留阶沿及上下重叠的桥板。
    const top=cast(this.model,x,z,h-.033,h+.033);
    const navH=top===-Infinity || top===Math.fround(h) ? h : top;
    if(!free) return navH;

    // 交互玩家：支持自由跳上任意 3D 模型（屋顶、花池、石球、桌椅、床柜、栏杆、看台、雕塑等）
    const hi=feet===-Infinity ? navH+maxStep : Math.max(feet,prevY)+maxStep;
    // 同层行走以踏面为准，不让重叠的下一阶饰边、梯梁底面或扶手基座抢走落脚点。
    // 从上方落下、攀爬和探测较高模型时仍检查完整实体。
    if(maxStep>0 && maxStep<=.42 && Math.max(feet,prevY)<=navH+step &&
       cast(this.stairs,x,z,h-.001,h+.001)>-Infinity) return navH;
    const solidH=this.castSolid3D(x,z,navH-.02,hi);
    let best=Math.max(navH,solidH);
    // 仅当 3D 表面附近没有对应顶面时，以实体阻挡顶面兜底，防止踩进空心碰撞盒
    const blkH=this.castBlockerTop(x,z,best+.06,hi);
    if(blkH>best && (solidH===-Infinity || blkH-solidH>.38)) best=blkH;
    return best;
  }

  // 每次只处理最深的接触，墙角的另一条边在下一次迭代处理。
  hit(x,z,y,r=radius,size=body,free=false,from=null,roaming=false) {
    if(free && this.dormSystem?.near(x,z,y)) r=Math.min(r,.22);
    let deepest=0, push=null;
    const list=this.walls.get(key(x,z));
    if(list) for(const e of list) {
      const b=e.b;
      if (y>=b.maxY || y+size<=b.minY || (roaming && e.rail)) continue;
      if(free && this.frozenLake && /^龙湖水面/.test(b.name)) continue;
      if(free) {
        const isHazard=WATER_OR_EDGE.test(b.name);
        if(!isHazard) {
          // 梯基按正常步高跨越，避免 16 cm 踏步的毫米级舍入差把玩家挡在立面。
          if(y+.16>=b.maxY || (y+step>=b.maxY && /梯基$/.test(b.name))) continue;
          // 2. 针对低矮家具/花池/石球/餐桌椅等可跳上物体：当脚已抬升至其上部区间时放行，
          //    避免例如餐桌视觉高 0.78m 而椅背 blocker 高 1.11m 导致的干涉弹飞
          const hSpan=b.maxY-b.minY;
          if(hSpan<=1.78 && !STRUCTURAL_WALL.test(b.name) && y>=b.minY+.26 && y>=b.maxY-.46) continue;
        }
      }
      const u=x-e.x,v=z-e.z;
      const t=clamp((u*e.dx+v*e.dz)*e.inv,0,1);
      const dx=u-e.dx*t, dz=v-e.dz*t, d2=dx*dx+dz*dz;
      const gap=r+e.r;
      if(d2>=gap*gap) continue;
      let nx=dx, nz=dz, d=Math.sqrt(d2), pen=gap-d;
      if(from) {
        // 用子步起点的法线裁掉向内的位移，保留切向分量。换层时若已轻微重叠，
        // 允许沿边走和向外退出，不把旧穿入量作为本帧位移强推给玩家。
        const ax=from.x-e.x, az=from.z-e.z;
        const at=clamp((ax*e.dx+az*e.dz)*e.inv,0,1);
        nx=ax-e.dx*at; nz=az-e.dz*at;
        d=Math.hypot(nx,nz);
        if(d<1e-9) continue;
        pen=((from.x-x)*nx+(from.z-z)*nz)/d-Math.max(0,d-gap);
        if(pen<1e-9) continue;
      }
      if(pen>deepest) {
        deepest=pen;
        const amount=(pen+(from?0:1e-6))/(d||1);
        push={x:nx*amount,z:nz*amount,name:b.name,minY:b.minY,maxY:b.maxY,b};
      }
    }
    const door=this.dormSystem?.hit(x,z,y,r,size,from);
    if(door && (!push || Math.hypot(door.x,door.z)>Math.hypot(push.x,push.z))) return door;
    return push;
  }

  solid(x,z,y,size=body,free=false) {
    const wall=this.hit(x,z,y,radius,size,free);
    if(wall) return wall.name;
    for(const b of this.nav.blockers) {
      if(!b.polygon || y>=b.maxY || y+size<=b.minY) continue;
      if(free && this.frozenLake && /^龙湖水面/.test(b.name)) continue;
      if(free && !WATER_OR_EDGE.test(b.name)) {
        if(y+.16>=b.maxY || (y+step>=b.maxY && /梯基$/.test(b.name))) continue;
        if(b.maxY-b.minY<=1.78 && !STRUCTURAL_WALL.test(b.name) && y>=b.minY+.26 && y>=b.maxY-.46) continue;
      }
      if(inside(x,z,b.polygon)) return b.name;
    }
    return null;
  }

  // 每个物理子步不足 8 厘米。先沿墙/扶手推回合法梯面再校验高差，遇阶沿自动分轴滑行。
  // 交互玩家（p.interactive）支持任意跳上 3D 模型、高台/屋顶自由走动、防干涉退让与重力着陆。
  stepTo(p,tx,tz,wantX=tx,wantZ=tz) {
    let x=tx, z=tz;
    const size=p.bodyHeight || body;
    const free=!!p.interactive;
    const maxStep=free ? (p.grounded ? (p.crouching ? step : curbStep) : .42) : step;
    for(let i=0;i<6;i++) {
      const refY=p.grounded?p.y:(free?p.y:Math.max(p.y,p.support-.45));
      const pre=this.hit(x,z,refY,radius,size,free,free?p:null);
      if(pre) {x+=pre.x; z+=pre.z; continue;}
      const h=this.height(x,z,p.y,maxStep,free);
      if(free && this.dormSystem?.slabCrossing(p.x,p.z,p.y,x,z,h))return false;
      if(h>p.y+maxStep) return false;
      if(!free) {
        // 路线自动验算保持严格防跌规则，确保双向路线零偏差。
        if(p.support-h>.45) return false;
      } else {
        // 交互模式：可自由从任意屋顶/模型/高台跃下或走下，仅拦截水面与校界外沿防落水出界
        const drop=p.support-h;
        if(drop>.25) {
          const hazard=this.solid(x,z,h,size,true);
          if(hazard && WATER_OR_EDGE.test(hazard)) return false;
        }
      }
      // 仅非交互模式在空中用 lowHeadroom 阻断水平位移；交互玩家避免因重叠斜板/挑檐在空中被“粘住”
      if(!free && !p.grounded && this.lowHeadroom(x,z,p.y,size)) return false;
      const checkY=p.grounded?(p.y-h<.42?h:p.y):Math.max(h,p.y);
      const wall=checkY===refY?null:this.hit(x,z,checkY,radius,size,free,free?p:null);
      if(!wall) {
        if(free && (wantX-p.x)*(x-p.x)+(wantZ-p.z)*(z-p.z)<-1e-10) return false;
        p.x=x; p.z=z;
        if(p.grounded && p.y-h<.42) {
          p.support=p.y=h;
        } else if(!p.grounded && free && h>p.y && h<=p.y+.42 && p.vy<=1.4) {
          // 空中越过模型边缘时平滑登顶落脚
          p.support=p.y=h; p.vy=0; p.grounded=true; p.freeFall=false;
        } else if(h<p.y) {
          if(p.grounded) {
            p.grounded=false;
            if(free) {p.freeFall=true; p.fallPeakY=Math.max(p.fallPeakY||p.y,p.y);}
          }
        }
        return true;
      }
      x+=wall.x; z+=wall.z;
    }
    return false;
  }
  move(p,dx,dz) {
    const x=p.x,z=p.z,tx=x+dx,tz=z+dz;
    let moved=this.stepTo(p,tx,tz);
    if(!moved && dx && dz) {
      const xFirst=Math.abs(dx)>=Math.abs(dz);
      moved=this.stepTo(p,xFirst?tx:x,xFirst?z:tz,tx,tz) ||
            this.stepTo(p,xFirst?x:tx,xFirst?tz:z,tx,tz);
    }
    if(moved && p.interactive) {
      // 同时去掉撞墙积攒的法向速度，转向离墙时不再被旧速度压回墙面。
      const nx=tx-p.x, nz=tz-p.z, n2=nx*nx+nz*nz;
      if(n2>1e-14) {
        const v=Math.max(0,(p.vx*nx+p.vz*nz)/n2);
        p.vx-=nx*v; p.vz-=nz*v;
      }
    }
  }
  lowHeadroom(x,z,y,size=body) {
    return this.dormSystem?.headBlocked(x,z,y,size)||cast(this.ceiling,x,z,y+size-.10,y+size+.02)>-Infinity || this.hit(x,z,y+size-.10,.20,.10,false);
  }

  // 取消单人飞行时，精准寻找正下方（或极近安全点）的真实地面 / 屋顶 / 平台落脚位
  findLandingSpot(x,y,z) {
    const cx0=clamp(x,-660,650), cz0=clamp(z,-900,450);
    const trySpot=(tx,tz)=>{
      const capY=Math.max(y+.45, this.level(tx,tz)+.5);
      let h=this.height(tx,tz,capY,0,true,capY);
      if(!Number.isFinite(h) || h<-10) h=this.level(tx,tz);

      // 若飞行时恰好进入大型封闭楼栋的非开放空心内部（脚下并非开放导航楼板，且被建筑墙体或上层屋顶封盖），
      // 自动顺滑登顶至该建筑屋面，杜绝卡进空心夹层或 Z-fighting 内部！
      const navUnder=this.level(tx,tz,capY,0);
      const onOpenNav=Math.abs(h-navUnder)<.30 && !this.hit(tx,tz,h+.12,radius*.85,body,true);
      const enclosed=this.solid(tx,tz,h+.12,body,true);
      if(enclosed && WATER_OR_EDGE.test(enclosed)) return null;
      const trappedInShell=!onOpenNav && (enclosed || this.castSolid3D(tx,tz,h+1.2,Infinity)>-Infinity);
      if(trappedInShell) {
        const roofH=this.castSolid3D(tx,tz,Math.max(h+.5,y-.5),Infinity);
        if(roofH>-Infinity && !this.solid(tx,tz,roofH+.12,body,true)) {
          return {x:tx,y:roofH,z:tz};
        }
        if(enclosed) return null;
      }

      // 若轻微贴近侧墙/栏杆，自动微推脱出
      let px=tx, pz=tz;
      for(let i=0;i<5;i++) {
        const w=this.hit(px,pz,h+.08,radius*.92,body,true);
        if(!w) break;
        if(WATER_OR_EDGE.test(w.name)) return null;
        px+=w.x; pz+=w.z;
      }
      if(this.hit(px,pz,h+.08,radius*.85,body,true)) return null;
      const finalH=this.height(px,pz,h+.4,0,true,h+.4);
      const finalHaz=this.solid(px,pz,finalH+.08,body,true);
      if(finalHaz && WATER_OR_EDGE.test(finalHaz)) return null;
      return {x:px,y:Number.isFinite(finalH)?finalH:h,z:pz};
    };

    const exact=trySpot(cx0,cz0);
    if(exact) return {...exact,adjusted:false};

    // 若正下方为龙湖水面/泳池/封闭实心塔体，按渐扩同心圆就近搜寻最近安全地面、岸边或屋顶
    const radii=[.6,1.2,2.4,4,6.5,10,15,22,32,45,60,80];
    for(const rad of radii) {
      const steps=rad<5?8:(rad<25?16:24);
      for(let k=0;k<steps;k++) {
        const ang=(k/steps)*Math.PI*2;
        const hit=trySpot(cx0+Math.cos(ang)*rad, cz0+Math.sin(ang)*rad);
        if(hit) return {...hit,adjusted:true};
      }
    }
    // 兜底：就近落在最近的合法导览点，确保 100% 不落水、不卡死
    let bestSpot=null, bestD=Infinity;
    for(const sp of (this.nav.teleports||[])) {
      const [sx,sy,sz]=sp.position;
      const d=Math.hypot(sx-cx0,sz-cz0);
      if(d<bestD) {bestD=d; bestSpot={x:sx,y:this.level(sx,sz,sy),z:sz};}
    }
    return bestSpot ? {...bestSpot,adjusted:true} : {x:cx0,y:this.level(cx0,cz0),z:cz0,adjusted:true};
  }

  // 智能探测前方是否可翻越（Vault）或攀爬登顶（Climb），同时兼容全校 3D 模型表面！
  probeParkour(p,fx,fz) {
    if(!p.grounded || p.parkour || p.flying) return null;
    const len=Math.hypot(fx,fz);
    if(len<1e-4) return null;
    if(this.dormSystem?.protectParkour(p.x,p.z,p.y,fx/len,fz/len))return null;
    const nx=fx/len, nz=fz/len;
    const size=body;

    // 1. 探测前方可站立 3D 模型高台攀爬登顶（花池台、课桌、舞台、矮墙、看台、雨棚边等：0.44m ~ 2.25m）
    for(let d=.38; d<=1.30; d+=.16) {
      const tx=p.x+nx*d, tz=p.z+nz*d;
      const topY=this.height(tx,tz,p.y+2.25,0,true,p.y+2.25);
      const relH=topY-p.y;
      if(relH<.44 || relH>2.25) continue;
      const lx=p.x+nx*(d+.30), lz=p.z+nz*(d+.30);
      const ly=this.height(lx,lz,topY+.22,.22,true,topY+.22);
      if(Math.abs(ly-topY)>.32) continue;
      const blk=this.solid(lx,lz,ly+.05,size,true);
      if(blk && WATER_OR_EDGE.test(blk)) continue;
      if(this.hit(lx,lz,ly+.12,radius*.85,size,true)) continue;
      if(this.lowHeadroom(lx,lz,ly,size)) continue;
      return {
        kind:'climb',label:'攀爬登顶',obstacle:'模型高台',
        target:[lx,ly,lz],
        apexY:ly+.24,
        duration:.42
      };
    }

    // 2. 探测低矮障碍翻越（石球、石桩、护栏、矮墙、花池、反光锥、桌椅等：0.34m ~ 1.68m）
    for(let d=.35; d<=1.25; d+=.15) {
      const px=p.x+nx*d, pz=p.z+nz*d;
      const obs=this.hit(px,pz,p.y+.08,.24,1.58,false);
      if(!obs) continue;
      const relH=obs.maxY-p.y;
      if(relH<.34 || relH>1.68 || NO_VAULT.test(obs.name)) continue;
      for(let ld=d+.45; ld<=d+1.85; ld+=.14) {
        const lx=p.x+nx*ld, lz=p.z+nz*ld;
        const ly=this.height(lx,lz,p.y+.45,curbStep,true);
        if(ly<p.y-3.2 || ly>obs.maxY+.25) continue;
        const blk=this.solid(lx,lz,ly,size,true);
        if(blk) continue;
        if(this.lowHeadroom(lx,lz,ly,size)) continue;
        const mx=p.x+nx*((d+ld)*.5), mz=p.z+nz*((d+ld)*.5);
        if(this.lowHeadroom(mx,mz,obs.maxY,.88)) continue;
        if(Math.hypot(lx-p.x,lz-p.z)<.78) continue;
        return {
          kind:'vault',label:'翻越',obstacle:obs.name,
          target:[lx,ly,lz],
          apexY:Math.max(obs.maxY+.24,Math.max(p.y,ly)+.44),
          duration:.36
        };
      }
    }
    return null;
  }

  // 精确 3D 实体射线求交（遍历 6m 空间格子 + 惰性 AABB-BVH），用于杜绝镜头穿墙与严格飞行碰撞
  raycastSolid3D(ox,oy,oz,dx,dy,dz,maxDist,roaming=false) {
    const seq=++this._raySeq;
    let best=maxDist;
    const ex=ox+dx*maxDist, ey=oy+dy*maxDist, ez=oz+dz*maxDist;
    const gx0=Math.floor((Math.min(ox,ex)-.05)/6), gx1=Math.floor((Math.max(ox,ex)+.05)/6);
    const gz0=Math.floor((Math.min(oz,ez)-.05)/6), gz1=Math.floor((Math.max(oz,ez)+.05)/6);
    const ix=Math.abs(dx)>1e-9?1/dx:1e9, iy=Math.abs(dy)>1e-9?1/dy:1e9, iz=Math.abs(dz)>1e-9?1/dz:1e9;
    for(let gx=gx0;gx<=gx1;gx++) {
      for(let gz=gz0;gz<=gz1;gz++) {
        const list=this.solidGrid.get(gx*1024+gz);
        if(!list) continue;
        for(let i=0;i<list.length;i++) {
          const inst=list[i];
          if(inst._rayStamp===seq) continue;
          inst._rayStamp=seq;
          if(!rayAABB(ox,oy,oz,ix,iy,iz,inst.minX-.01,inst.minY-.01,inst.minZ-.01,inst.maxX+.01,inst.maxY+.01,inst.maxZ+.01,best)) continue;
          if(!inst.inv) inst.inv=inst.mat.clone().invert();
          if(!inst.entry.bvh) buildRayBVH(inst.entry);
          const im=inst.inv.elements;
          const lox=im[0]*ox+im[4]*oy+im[8]*oz+im[12];
          const loy=im[1]*ox+im[5]*oy+im[9]*oz+im[13];
          const loz=im[2]*ox+im[6]*oy+im[10]*oz+im[14];
          const ldx=im[0]*dx+im[4]*dy+im[8]*dz;
          const ldy=im[1]*dx+im[5]*dy+im[9]*dz;
          const ldz=im[2]*dx+im[6]*dy+im[10]*dz;
          const hit=intersectRayBVH(inst.entry.bvh,lox,loy,loz,ldx,ldy,ldz,best,roaming);
          if(hit<best) best=hit;
        }
      }
    }
    return best;
  }

  // 通用镜头防穿墙弹簧臂：从 eye 沿 unitRay 方向最多伸出 distance，
  // 通过 5 路视锥须状 3D 网格精确射线 + 墙体阻挡 + 地面/天花板校验，杜绝镜头卡进任何墙体内部！
  boomAlong(eye,rx,ry,rz,distance,roaming=false) {
    if(distance<=0) return 0;
    const pad=.24;
    const maxRay=distance+pad;
    let best=maxRay;

    // 构造垂直于 ray 的正交基 (ux,uy,uz) 与 (vx,vy,vz)，模拟相机近裁剪面四角
    let ux=0, uy=0, uz=0;
    if(Math.abs(ry)<.95) {
      const il=1/Math.hypot(-rz,rx);
      ux=-rz*il; uy=0; uz=rx*il;
    } else {
      ux=1; uy=0; uz=0;
    }
    const vx=uy*rz-uz*ry, vy=uz*rx-ux*rz, vz=ux*ry-uy*rx;

    // 5 路金字塔视锥射线：中心 + 近裁剪面四角偏移，防止墙角斜切穿模
    const wR=.17, wU=.15;
    const offsets=[
      [0,0],[wR,wU],[-wR,wU],[wR,-wU],[-wR,-wU]
    ];
    for(let k=0;k<offsets.length;k++) {
      const [ou,ov]=offsets[k];
      const tx=rx*maxRay+ux*ou+vx*ov;
      const ty=ry*maxRay+uy*ou+vy*ov;
      const tz=rz*maxRay+uz*ou+vz*ov;
      const len=Math.hypot(tx,ty,tz);
      const inv=1/(len||1);
      const hit=this.raycastSolid3D(eye.x,eye.y,eye.z,tx*inv,ty*inv,tz*inv,Math.min(len,best*(len/maxRay)),roaming);
      const along=hit*(maxRay/len);
      if(along<best) best=along;
    }

    // 同步叠加 2D 导航阻挡、地形和天花板安全校验（覆盖透明玻璃/边界/极薄坡面）
    const checkMax=Math.min(best,maxRay);
    const blocked=d=>{
      const x=eye.x+rx*d, y=eye.y+ry*d, z=eye.z+rz*d;
      return y<this.level(x,z,y)+.18 || this.hit(x,z,y-.12,.18,.24,false,null,roaming) ||
        cast(this.model,x,z,y-.16,y+.10)>-Infinity || cast(this.ceiling,x,z,y-.12,y+.18)>-Infinity;
    };
    for(let d=.08;d<=checkMax;d+=.09) {
      if(!blocked(d)) continue;
      best=d;
      // 消除贴墙转身时 9 cm 一档的距离量化，始终取保守侧。
      if(roaming) {
        let lo=Math.max(0,d-.09);
        for(let i=0;i<4;i++) {
          const mid=(lo+best)*.5;
          if(blocked(mid)) best=mid; else lo=mid;
        }
        best=lo;
      }
      break;
    }
    return Math.max(0,Math.min(distance,best-pad));
  }

  // 第三人称默认沿 -dir 后退的便捷包装
  boom(eye,dir,distance) {
    return this.boomAlong(eye,-dir.x,-dir.y,-dir.z,distance,true);
  }

  // 从当前位置向上，逐个越过与脚至头顶相交的区间；一旦净空够高就停止。
  safeFlightHeight(x,y,z) {
    const spans=[], crossings=new Map(), seen=new Set();
    const edge=radius+.004;
    for(const px of [x-edge,x+edge]) for(const pz of [z-edge,z+edge]) {
      for(const inst of this.solidGrid.get(key(px,pz))||[]) {
        if(seen.has(inst) || inst.maxY<=y || inst.minX>x+edge || inst.maxX<x-edge ||
           inst.minZ>z+edge || inst.maxZ<z-edge) continue;
        seen.add(inst);
        flightMeshSpans(inst,x,z,spans,crossings);
      }
    }
    for(const faces of crossings.values()) {
      faces.sort((a,b)=>a[0]-b[0]);
      for(let i=1;i<faces.length;i++) {
        if(!faces[i-1][1] && faces[i][1]) spans.push([faces[i-1][0],faces[i][0]]);
      }
    }
    // 导航墙段、门楣及整块封闭区域也可能没有可见三角形。
    for(const {b} of this.walls.get(key(x,z))||[]) {
      if(!seen.has(b) && b.maxY>y && pointOnBlockerXZ(x,z,b,radius)) spans.push([b.minY,b.maxY]);
      seen.add(b);
    }
    for(const b of this.nav.blockers) {
      if(b.polygon && b.maxY>y && !seen.has(b) && !/水面/.test(b.name) && inside(x,z,b.polygon))
        spans.push([b.minY,b.maxY]);
    }
    for(const grid of [this.upper,this.model,this.ceiling]) {
      let h=cast(grid,x,z,y);
      while(h>-Infinity) {spans.push([h,h]);h=cast(grid,x,z,y,h-1e-5);}
    }
    const floor=this.level(x,z);
    let feet=y<floor?floor+.08:y;
    spans.sort((a,b)=>a[0]-b[0]);
    for(const [lo,hi] of spans) {
      if(lo>=feet+body) break;
      if(hi>feet+1e-6) feet=hi+.08;
    }
    return Math.min(feet,520);
  }
}

export class Walker {
  constructor(ground,x,z,startY) {
    this.ground=ground;
    this.interactive=false;
    this.place(x,z,startY);
  }
  place(x,z,startY) {
    this.x=x;this.z=z;this.y=this.ground.height(x,z,startY,step,this.interactive);
    this.support=this.viewY=this.y;
    this.vy=0;this.vx=0;this.vz=0;
    this.grounded=true;this.stride=0;
    this.crouching=false;
    this.flying=false;
    this.flightCollision=true;
    this.bodyHeight=body;
    this.eyeHeight=1.56;
    this.sprinting=false;
    this.walking=false;
    this.freeFall=false;
    this.stamina=100;
    this.exhausted=false;
    this.parkour=null;
    this.parkourHint=null;
    this.landImpact=0;
    this.fallPeakY=this.y;
    // 极限国度风滑板载具状态（非交互验证全程为 false，零影响路线验收）
    this.skating=false;
    this.skateHeading=0;
    this.skateSpeed=0;
    this.skateSteer=0;
    this.drifting=false;
    this.driftSide=0;
    this.driftAngle=0;
    this.driftCharge=0;
    this.boostTimer=0;
    this.manual=false;
    this.manualPitch=0;
    this.manualTime=0;
    this.olliePop=0;
    this.spinYaw=0;
    this.slopePitch=0;
    this.pushPhase=0;
    this.pushing=false;
  }
  startSkate(yaw=0) {
    if(this.skating) return true;
    if(this.flying) this.stopFlight();
    if(this.crouching && !this.setCrouch(false)) return false;
    this.parkour=null;this.parkourHint=null;
    this.skating=true;
    this.skateHeading=yaw;
    this.skateSpeed=Math.max(Math.hypot(this.vx,this.vz),2.8);
    this.skateSteer=0;this.drifting=false;this.driftSide=0;this.driftAngle=0;
    this.driftCharge=0;this.boostTimer=0;
    this.manual=false;this.manualPitch=0;this.manualTime=0;
    this.olliePop=0;this.spinYaw=0;this.slopePitch=0;this.pushing=false;
    return true;
  }
  stopSkate() {
    if(!this.skating) return;
    this.skating=false;
    this.drifting=false;this.driftAngle=0;this.driftCharge=0;this.boostTimer=0;
    this.manual=false;this.manualPitch=0;this.manualTime=0;
    this.olliePop=0;this.spinYaw=0;this.slopePitch=0;this.pushing=false;
    this.skateSpeed=0;
  }
  ollie() {
    if(!this.skating || !this.grounded) return false;
    this.vy=6.75;
    this.grounded=false;
    this.freeFall=true;
    this.fallPeakY=this.y;
    this.olliePop=1.0;
    this.drifting=false;
    this.manual=false;
    this.manualTime=0;
    return true;
  }
  tickSkate(dt,input) {
    const {throttle=0,steer=0,boost=false,drift=false,manual=false}=input;
    const n=Math.max(1,Math.ceil(dt*105));
    const t=dt/n;
    const free=true;

    for(let i=0;i<n;i++) {
      const fx=Math.sin(this.skateHeading), fz=-Math.cos(this.skateHeading);
      const rx=Math.cos(this.skateHeading), rz=Math.sin(this.skateHeading);

      // 采样前后坡度（实现下坡重力自然加速、板身贴合坡面）
      let slope=0;
      if(this.grounded) {
        const hF=this.ground.height(this.x+fx*.48,this.z+fz*.48,this.y,.42,free);
        const hB=this.ground.height(this.x-fx*.48,this.z-fz*.48,this.y,.42,free);
        if(Number.isFinite(hF) && Number.isFinite(hB) && Math.abs(hF-hB)<.55) {
          slope=clamp((hF-hB)/.96,-.42,.42);
        }
      }
      this.slopePitch+=(Math.atan(slope)-this.slopePitch)*(1-Math.exp(-14*t));

      // 漂移（Powerslide）判定：滑行中按住 C/Ctrl 即可甩尾漂移，出弯松开获得瞬时冲刺加成
      const curSpd=Math.hypot(this.vx,this.vz);
      const wantDrift=this.grounded && drift && curSpd>2.4;
      if(wantDrift) {
        if(!this.drifting) {
          this.driftSide=steer!==0?Math.sign(steer):(this.driftSide||1);
        } else if(steer!==0 && Math.sign(steer)!==this.driftSide && curSpd>5.5) {
          this.driftSide=Math.sign(steer);
        }
        this.drifting=true;
        this.driftCharge=Math.min(1.6,this.driftCharge+t);
      } else {
        if(this.drifting && this.driftCharge>.35 && curSpd>4.5) {
          this.boostTimer=.75;
        }
        this.drifting=false;
        this.driftCharge=Math.max(0,this.driftCharge-t*3);
      }

      // 抬头（Manual）判定：地面按住 E/Q 翘起板头滑行并持续计时
      const wantManual=this.grounded && manual && !this.drifting;
      this.manual=wantManual;
      const targetManual=wantManual?(.42+.028*Math.sin(this.manualTime*6.2)):0;
      this.manualPitch+=(targetManual-this.manualPitch)*(1-Math.exp(-13*t));
      if(wantManual && curSpd>1.2) this.manualTime+=t;
      else if(!wantManual) this.manualTime=0;

      // 转向与压弯（漂移时转向更迅猛甩尾，空中可做 180/360 转体）
      this.skateSteer+=(steer-this.skateSteer)*(1-Math.exp(-12*t));
      if(this.grounded) {
        const turnRate=this.drifting?2.55:(2.05-clamp(curSpd/28,0,.68));
        const steerSign=this.skateSpeed<-.4?-1:1;
        if(Math.abs(steer)>.01) {
          this.skateHeading+=steer*turnRate*steerSign*t;
        } else if(this.drifting) {
          this.skateHeading+=this.driftSide*.75*t;
        }
        this.spinYaw+=(0-this.spinYaw)*(1-Math.exp(-16*t));
      } else {
        // 空中按 A/D 帅气转体
        this.spinYaw+=steer*5.2*t;
      }

      // 漂移板身横甩角度（42°~58° 极限国度甩尾姿态）
      const targetDriftAng=this.drifting?(this.driftSide*(.82+.18*Math.abs(this.skateSteer))):0;
      this.driftAngle+=(targetDriftAng-this.driftAngle)*(1-Math.exp(-11*t));

      // 极速与动量推进（明显快于 7.8 m/s 奔跑：常规 12.2 m/s，Shift 极速俯冲 16.4 m/s，出弯增压 18.2 m/s！）
      this.boostTimer=Math.max(0,this.boostTimer-t);
      const topSpeed=this.boostTimer>0?18.2:(boost?16.4:12.2);
      const nfx=Math.sin(this.skateHeading), nfz=-Math.cos(this.skateHeading);
      const nrx=Math.cos(this.skateHeading), nrz=Math.sin(this.skateHeading);

      let fwdSpd=this.vx*nfx+this.vz*nfz;
      let latSpd=this.vx*nrx+this.vz*nrz;

      if(this.grounded) {
        // 斜坡重力加减速（下坡超爽加速！）
        fwdSpd-=slope*12.5*t;
        if(throttle>0) {
          const accel=(this.boostTimer>0?18:(boost?13.2:9.6))*(this.drifting?.52:1);
          fwdSpd=Math.min(topSpeed,fwdSpd+accel*t);
        } else if(throttle<0) {
          // 轻刹车 / 倒滑
          if(fwdSpd>.6) fwdSpd=Math.max(0,fwdSpd-13.5*t);
          else fwdSpd=Math.max(-4.5,fwdSpd-6.5*t);
        } else {
          // 真实滑板惯性滑行（极低滚动阻力，松开 W 依然丝滑滑行很远）
          const coastDrag=this.manual?.85:1.15;
          fwdSpd*=Math.exp(-coastDrag*t);
          if(Math.abs(fwdSpd)<.05) fwdSpd=0;
        }
        if(this.drifting) {
          // 漂移侧向惯性保留 + 磨轮阻力，形成真实甩尾弧线
          fwdSpd*=Math.exp(-1.15*t);
          latSpd*=Math.exp(-2.3*t);
        } else {
          // 正常抓地抓弯（极高侧向抓地力，不打滑）
          latSpd*=Math.exp(-14.5*t);
        }
        this.vx=nfx*fwdSpd+nrx*latSpd;
        this.vz=nfz*fwdSpd+nrz*latSpd;
      }

      const ox=this.x, oz=this.z;
      this.ground.move(this,this.vx*t,this.vz*t);
      const movedX=this.x-ox, movedZ=this.z-oz;
      if(Math.abs(movedX)<1e-6 && Math.abs(this.vx)>.5) this.vx*=.25;
      if(Math.abs(movedZ)<1e-6 && Math.abs(this.vz)>.5) this.vz*=.25;

      this.skateSpeed=this.vx*nfx+this.vz*nfz;
      this.sprinting=boost && curSpd>10.5;
      this.pushing=this.grounded && throttle>0 && !this.drifting && !this.manual && curSpd<11.8;
      if(this.pushing) this.pushPhase+=t*(4.6+curSpd*.22);

      if(this.grounded) {
        this.stride+=Math.hypot(movedX,movedZ);
        this.fallPeakY=this.y;
        this.olliePop=Math.max(0,this.olliePop-t*6);
      } else {
        const prevY=this.y;
        this.vy-=16.8*t;
        if(this.vy>0 && this.ground.lowHeadroom(this.x,this.z,this.y+this.vy*t,this.bodyHeight)) this.vy=0;
        this.y+=this.vy*t;
        if(this.y>this.fallPeakY) this.fallPeakY=this.y;
        this.olliePop=Math.max(0,this.olliePop-t*2.4);
        const h=this.ground.height(this.x,this.z,this.y,.42,free,prevY);
        if(this.y<=h && this.vy<=0) {
          const drop=Math.max(0,this.fallPeakY-h);
          this.support=this.y=h;this.vy=0;this.grounded=true;this.freeFall=false;
          this.skateHeading+=this.spinYaw;this.spinYaw=0;
          if(drop>.25) this.landImpact=clamp(drop/3.0,.18,.85);
        }
      }
      const targetEye=this.drifting?1.32:(boost?1.44:1.58);
      this.viewY+=(this.y-this.viewY)*(1-Math.exp(-t*(this.grounded?22:36)));
      this.eyeHeight+=(targetEye-this.eyeHeight)*(1-Math.exp(-t*12));
    }
    this.landImpact=Math.max(0,this.landImpact-dt*4.0);
  }
  setCrouch(want) {
    if(this.flying) return false;
    if(want===this.crouching) return true;
    if(!want && this.ground.lowHeadroom(this.x,this.z,this.y,body)) return false;
    this.crouching=want;
    this.bodyHeight=want?crouchBody:body;
    return true;
  }
  toggleCrouch() {
    return this.setCrouch(!this.crouching);
  }
  startFlight() {
    if(this.flying) return;
    if(this.skating) this.stopSkate();
    this.parkour=null;
    this.parkourHint=null;
    this.crouching=false;
    this.bodyHeight=body;
    this.flying=true;
    this.flightCollision=true;
    this.grounded=false;
    this.freeFall=false;
    this.vy=0;
    // 地面起飞时轻快离地，但严格检测头顶 3D 实体/天花板净空，绝不撞穿室内顶板或雨棚
    const groundY=this.ground.height(this.x,this.z,this.y,.4,true);
    const wantY=Math.max(this.y,groundY+.75);
    const lift=wantY-this.y;
    if(lift>0) {
      const headClear=this.ground.raycastSolid3D(this.x,this.y+body-.12,this.z,0,1,0,lift+.30);
      const safeLift=Math.max(0,Math.min(lift,headClear-.22));
      this.y+=safeLift;
    }
    this.support=this.y;
  }
  toggleFlightCollision() {
    if(!this.flying) return false;
    this.flightCollision=!this.flightCollision;
    if(!this.flightCollision) return false;
    const y=this.ground.safeFlightHeight(this.x,this.y,this.z);
    if(y<=this.y) return false;
    this.support=this.viewY=this.y=y;
    return true;
  }
  stopFlight() {
    if(!this.flying) return null;
    if(!this.flightCollision) this.toggleFlightCollision();
    const spot=this.ground.findLandingSpot(this.x,this.y,this.z);
    this.flying=false;
    this.x=spot.x; this.z=spot.z; this.y=spot.y;
    this.support=this.viewY=this.y;
    this.vx=0; this.vy=0; this.vz=0;
    this.grounded=true;
    this.freeFall=false;
    this.crouching=false;
    this.bodyHeight=body;
    this.landImpact=.22;
    this.fallPeakY=this.y;
    return spot;
  }
  jump() {
    if(this.parkour || this.flying) return false;
    if(this.crouching && !this.setCrouch(false)) return false;
    if(this.grounded) {
      // 6.0 m/s 利落起跳（峰值 ~1.14 m），轻松跃上花池、石球、桌椅、矮墙与各类校园模型
      this.vy=6.0;
      this.grounded=false;
      if(this.interactive) {
        this.freeFall=true;
        this.fallPeakY=this.y;
      }
      return true;
    }
    return false;
  }
  triggerSpace(fx,fz) {
    if(this.parkour || this.flying) return null;
    // 优先判断是否是高台攀爬（0.44m~2.25m）或障碍翻越，否则利落垂直起跳
    const probe=this.ground.probeParkour(this,fx,fz);
    if(probe) {
      this.crouching=false;
      this.bodyHeight=body;
      this.grounded=false;
      this.freeFall=false;
      this.vy=0;this.vx=0;this.vz=0;
      const [tx,ty,tz]=probe.target;
      this.parkour={
        kind:probe.kind,label:probe.label,obstacle:probe.obstacle,
        sx:this.x,sy:this.y,sz:this.z,
        tx,ty,tz,apexY:probe.apexY,
        t:0,duration:probe.duration,
        heading:Math.atan2(tx-this.x,-(tz-this.z))
      };
      this.parkourHint=null;
      return probe.kind;
    }
    return this.jump()?'jump':null;
  }
  // 两种飞行状态共用地图外沿，穿透状态不再查询实体。
  flightBlockedXZ(x,z,y,ox,oz) {
    const g=this.ground;
    if(!inside(x,z,g.boundary)) return true;
    if(!this.flightCollision) return false;
    // 1. 严格 2D 建筑墙体/护栏/阻挡体碰撞（free=false 全面生效）
    if(g.hit(x,z,y+.06,radius,body-.08,false)) return true;
    // 2. 精确 3D 实体网格胶囊探测（在脚踝、腰腹、头部 3 层高度检测移动线段及外扩安全半径）
    const mx=x-ox, mz=z-oz;
    const dist=Math.hypot(mx,mz);
    const nx=dist>1e-6?mx/dist:0, nz=dist>1e-6?mz/dist:0;
    const px=-nz, pz=nx;
    const heights=[y+.26,y+.90,y+1.52];
    const probeLen=dist+radius+.06;
    for(let i=0;i<heights.length;i++) {
      const h=heights[i];
      if(dist>1e-6) {
        if(g.raycastSolid3D(ox,h,oz,nx,0,nz,probeLen)<probeLen-.01) return true;
        // 两侧肩宽偏移射线，防薄墙角斜插穿模
        const side=radius*.72;
        if(g.raycastSolid3D(ox+px*side,h,oz+pz*side,nx,0,nz,probeLen)<probeLen-.01) return true;
        if(g.raycastSolid3D(ox-px*side,h,oz-pz*side,nx,0,nz,probeLen)<probeLen-.01) return true;
      }
    }
    return false;
  }
  tickFlight(dt,dx,dy,dz) {
    const pull=1-Math.exp(-dt*9.5);
    this.vx+=(dx-this.vx)*pull;
    this.vy+=(dy-this.vy)*pull;
    this.vz+=(dz-this.vz)*pull;

    const totalMove=Math.hypot(this.vx*dt,this.vy*dt,this.vz*dt);
    const steps=Math.max(1,Math.min(24,Math.ceil(totalMove/.12)));
    const st=dt/steps;
    const g=this.ground;
    let movedH=0;

    for(let s=0;s<steps;s++) {
      const mx=this.vx*st, my=this.vy*st, mz=this.vz*st;

      // 1) 水平碰撞 + 顺滑贴墙滑行
      if(Math.abs(mx)>1e-6 || Math.abs(mz)>1e-6) {
        const ox=this.x, oz=this.z;
        const tx=clamp(ox+mx,-660,650), tz=clamp(oz+mz,-900,450);
        if(!this.flightBlockedXZ(tx,tz,this.y,ox,oz)) {
          this.x=tx; this.z=tz;
        } else {
          // 分别尝试单轴贴墙滑行，碰墙不卡死
          let slid=false;
          if(Math.abs(mx)>1e-6 && !this.flightBlockedXZ(tx,oz,this.y,ox,oz)) {
            this.x=tx; this.vz=0; slid=true;
          }
          if(Math.abs(mz)>1e-6 && !this.flightBlockedXZ(this.x,tz,this.y,this.x,oz)) {
            this.z=tz; this.vx=0; slid=true;
          }
          if(!slid) {this.vx=0; this.vz=0;}
        }
        movedH+=Math.hypot(this.x-ox,this.z-oz);
      }

      if(!this.flightCollision) {
        this.y=Math.min(520,this.y+my);
        if(this.y>=520 && this.vy>0) this.vy=0;
        continue;
      }
      // 2) 垂直碰撞：上升不得顶穿屋檐/楼板，下降不得钻入屋顶/地面/模型
      if(my>1e-6) {
        const headStart=this.y+body-.16;
        const probe=my+.26;
        let maxUp=probe;
        const pts=[[0,0],[.20,0],[-.20,0],[0,.20],[0,-.20]];
        for(let k=0;k<pts.length;k++) {
          const px=this.x+pts[k][0], pz=this.z+pts[k][1];
          const hit=g.raycastSolid3D(px,headStart,pz,0,1,0,maxUp);
          if(hit<maxUp) maxUp=hit;
          const ceilY=cast(g.ceiling,px,pz,headStart,headStart+maxUp);
          if(ceilY>-Infinity && ceilY-headStart<maxUp) maxUp=ceilY-headStart;
        }
        const safeMy=Math.max(0,Math.min(my,maxUp-.22));
        const ny=Math.min(520,this.y+safeMy);
        if(ny>this.y+1e-6 && !g.hit(this.x,this.z,ny+body-.14,radius*.85,.14,false)) {
          this.y=ny;
        } else {
          this.vy=0;
        }
        if(safeMy<my-1e-4) this.vy=0;
      } else if(my<-1e-6) {
        const footStart=this.y+.18;
        const probe=-my+.32;
        let maxDn=probe;
        const pts=[[0,0],[.20,0],[-.20,0],[0,.20],[0,-.20]];
        let floorCap=g.level(this.x,this.z,this.y)+.08;
        for(let k=0;k<pts.length;k++) {
          const px=this.x+pts[k][0], pz=this.z+pts[k][1];
          const hit=g.raycastSolid3D(px,footStart,pz,0,-1,0,maxDn);
          if(hit<maxDn) maxDn=hit;
          const bTop=g.castBlockerTop(px,pz,-Infinity,this.y+.12);
          if(bTop+.08>floorCap) floorCap=bTop+.08;
        }
        const solidFloor=footStart-maxDn+.08;
        const minY=Math.max(floorCap,solidFloor);
        const ny=Math.max(minY,this.y+my);
        this.y=ny;
        if(ny<=minY+1e-4) this.vy=0;
      } else {
        const minFloor=Math.max(g.level(this.x,this.z,this.y),g.castSolid3D(this.x,this.z,-Infinity,this.y+.10))+.08;
        if(this.y<minFloor) this.y=minFloor;
      }
    }

    this.support=this.y;
    this.viewY+=(this.y-this.viewY)*(1-Math.exp(-dt*24));
    this.eyeHeight+=(1.56-this.eyeHeight)*(1-Math.exp(-dt*14));
    this.stride+=movedH;
    this.landImpact=Math.max(0,this.landImpact-dt*4);
  }
  tick(dt,dx,dz,dy=0) {
    if(this.flying) {
      this.tickFlight(dt,dx,dy,dz);
      return;
    }
    if(this.parkour) {
      const pk=this.parkour;
      pk.t=Math.min(1,pk.t+dt/pk.duration);
      const u=pk.t;
      const ease=u*u*(3-2*u);
      this.x=pk.sx+(pk.tx-pk.sx)*ease;
      this.z=pk.sz+(pk.tz-pk.sz)*ease;
      const base=pk.sy+(pk.ty-pk.sy)*ease;
      const arc=4*u*(1-u)*Math.max(.14,pk.apexY-Math.max(pk.sy,pk.ty));
      this.y=base+arc;
      this.viewY+=(this.y-this.viewY)*(1-Math.exp(-dt*28));
      this.eyeHeight+=(1.56-this.eyeHeight)*(1-Math.exp(-dt*14));
      if(pk.t>=1) {
        this.x=pk.tx;this.z=pk.tz;this.y=pk.ty;
        this.support=this.y;
        this.grounded=true;
        this.freeFall=false;
        this.landImpact=.28;
        this.parkour=null;
      }
      return;
    }

    const n=Math.ceil(dt*105);
    if(!n)return;
    const t=dt/n;
    const free=!!this.interactive;
    const targetEye=this.crouching?.98:1.56;
    const onIce=free && this.grounded && this.ground.isOnFrozenLake(this.x,this.z) && Math.abs(this.y-this.ground.waterHeight)<.35;
    this.onIce=onIce;
    for(let i=0;i<n;i++) {
      const pull=1-Math.exp(-(this.grounded?(onIce?5.2:22):9.5)*t);
      this.vx+=(dx-this.vx)*pull;
      this.vz+=(dz-this.vz)*pull;
      const x=this.x, z=this.z;
      this.ground.move(this,this.vx*t,this.vz*t);
      if(Math.abs(this.x-x)<1e-7) this.vx=0;
      if(Math.abs(this.z-z)<1e-7) this.vz=0;
      if(this.grounded) {
        this.stride+=Math.hypot(this.x-x,this.z-z);
        this.fallPeakY=this.y;
      } else {
        const prevY=this.y;
        this.vy-=15.8*t;
        if(this.vy>0 && this.ground.lowHeadroom(this.x,this.z,this.y+this.vy*t,this.bodyHeight)) this.vy=0;
        this.y+=this.vy*t;
        if(this.y>this.fallPeakY) this.fallPeakY=this.y;
        // 连续扫描落地检测，避免高速坠落穿透薄屋顶/雨棚/桌面
        const h=this.ground.height(this.x,this.z,this.y,free?.36:step,free,prevY);
        if(this.y<=h && this.vy<=0) {
          const drop=Math.max(0,this.fallPeakY-h);
          this.support=this.y=h;this.vy=0;this.grounded=true;this.freeFall=false;
          if(drop>.35) this.landImpact=clamp(drop/3.2,.18,1);
        }
      }
      this.viewY+=(this.y-this.viewY)*(1-Math.exp(-t*(this.grounded?20:36)));
      this.eyeHeight+=(targetEye-this.eyeHeight)*(1-Math.exp(-t*13));
    }
    this.landImpact=Math.max(0,this.landImpact-dt*3.8);
  }
}


