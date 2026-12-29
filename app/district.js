import * as T from 'three';
import {GLTFLoader} from '../vendor/loaders/GLTFLoader.js';

const path='./app/landscape/';
// 补足三公里圆形地形至原影像四角。之外只有经过模糊与雾化的远景，不增加可探索面积。
function backdrop(mesh,root,mat){
  const edge=[],p=mesh.geometry.attributes.position,xyz=[],uv=[],idx=[];
  for(let i=0;i<p.count;i++){
    const x=p.getX(i),z=p.getZ(i)+298;
    if(Math.abs(Math.hypot(x,z)-3000)<.012)edge.push([Math.atan2(z,x),x,p.getY(i),z]);
  }
  edge.sort((a,b)=>a[0]-b[0]);
  const n=edge.length;
  for(const radius of [3000,3040,3150,3300,3600,4000,4600,5500,7300,10200,14600]){
    const start=xyz.length/3;
    for(let j=0;j<n;j++){
      const [,x,h,z]=edge[j],a=x*radius/3000,b=z*radius/3000;
      xyz.push(a,T.MathUtils.lerp(h,-15,T.MathUtils.smoothstep(radius,3000,4340)),b-298);
      uv.push(.5+a/6000,.5-b/6000);
      if(start){const u=j+start,v=(j+1)%n+start;idx.push(u-n,v-n,u,u,v-n,v)}
    }
  }
  const g=new T.BufferGeometry();
  g.setAttribute('position',new T.Float32BufferAttribute(xyz,3));
  g.setAttribute('uv',new T.Float32BufferAttribute(uv,2));g.setIndex(idx);g.computeVertexNormals();
  const outer=new T.Mesh(g,mat);outer.name='卫星地表背景 · 雾化远景';root.add(outer);
}
export async function surroundings(renderer) {
  const loader=new T.TextureLoader();
  const [file,land,dem,stone,grain]=await Promise.all([
    new GLTFLoader().loadAsync(path+'district.glb'),loader.loadAsync(path+'land-4k.jpg'),
    fetch(path+'dem.bin').then(r=>r.arrayBuffer()),loader.loadAsync(path+'granite.jpg'),loader.loadAsync(path+'mineral.jpg')
  ]);
  const maxAF=Math.min(renderer.capabilities.getMaxAnisotropy(),8);
  land.anisotropy=stone.anisotropy=grain.anisotropy=maxAF;
  land.colorSpace=stone.colorSpace=T.SRGBColorSpace;
  grain.wrapS=grain.wrapT=T.RepeatWrapping;
  const root=file.scene, woods=[],nearby=[];
  const field=new T.MeshStandardMaterial({map:land,roughness:1,side:T.DoubleSide,color:0xe2ead8});
  land.wrapS=land.wrapT=T.MirroredRepeatWrapping;
  const shade={value:null},duskLevel={value:0},nightLevel={value:0},rainLevel={value:0},snowLevel={value:0};
  let main;
  field.onBeforeCompile=shader=>{
    shader.uniforms.treeShade=shade;
    shader.uniforms.rainLevel=rainLevel;
    shader.uniforms.duskLevel=duskLevel;
    shader.uniforms.nightLevel=nightLevel;
    shader.uniforms.snowLevel=snowLevel;
    shader.vertexShader='varying vec2 districtXZ;\n'+shader.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n districtXZ=position.xz;');
    shader.fragmentShader='varying vec2 districtXZ; uniform float duskLevel,nightLevel,rainLevel,snowLevel; uniform sampler2D treeShade;\n'+shader.fragmentShader
      .replace('#include <map_fragment>',`
        vec2 dp=abs(districtXZ+vec2(0.,298.));
        float fringe=smoothstep(2730.,3660.,max(dp.x,dp.y));
        float farSide=smoothstep(3010.,5640.,length(dp));
        vec3 rgb=texture2D(map,vMapUv,fringe*4.+farSide*2.).rgb;
        float underTree=texture2D(treeShade,(districtXZ+vec2(768.,1024.))/1536.).r;
        vec3 baseLand=rgb*(1.-.44*underTree);
        vec3 snowLand=mix(vec3(.84,.89,.96),vec3(.32,.40,.54),nightLevel);
        baseLand=mix(baseLand,snowLand,snowLevel*.78);
        diffuseColor.rgb*=baseLand;
      `).replace('#include <fog_fragment>',`
        #include <fog_fragment>
        vec3 veil=mix(vec3(.687,.801,.863),vec3(.822,.569,.645),duskLevel);
        veil=mix(veil,vec3(.075,.115,.20),nightLevel);
        veil=mix(veil,mix(vec3(.765,.798,.822),vec3(.24,.27,.35),max(duskLevel*.7,nightLevel)),rainLevel);
        veil=mix(veil,mix(vec3(.82,.88,.94),vec3(.16,.22,.34),nightLevel),snowLevel*.72);
        float ribbon=max(.56*fringe,farSide);
        // 天际线色标和天空一致，在 HDR 线性空间叠加远山薄雾。
        float air=smoothstep(360.,2350.,vFogDepth)*(.13+.08*rainLevel+.10*snowLevel);
        float fade=mix(air,1.,ribbon*.91+.09*farSide);
        gl_FragColor.rgb=mix(gl_FragColor.rgb,pow(veil,vec3(2.2)),fade);
      `);
  };
  const mats=new Map();
  const grid=new Int16Array(dem),K=241;
  if(grid.length!==K*K)throw Error('校外地形不完整');
  const tops=new Float32Array(K*K).fill(-100);
  const cell=(x,z)=>Math.round((x+3000)/25)+K*Math.round((z+3298)/25);
  root.traverse(o=>{
    if(!o.isMesh)return;
    const code=Number(o.name.slice(0,2));
    o.castShadow=false;o.receiveShadow=code<=73;
    if(code===70){o.material=field;main=o;}
    else {
      if(!mats.has(o.material))mats.set(o.material,o.material.clone());
      o.material=mats.get(o.material);
      if(code>=74){
        const p=o.geometry.attributes.position;
        for(let i=0;i<p.count;i++){
          const c=cell(p.getX(i),p.getZ(i));
          tops[c]=Math.max(tops[c],p.getY(i));
        }
      }
    }
    o.geometry.computeBoundingBox();const box=o.geometry.boundingBox;
    if(code===79)woods.push([o,box]);else if(code>73)nearby.push([o,box]);
    o.matrixAutoUpdate=false;
  });
  backdrop(main,root,field);
  root.updateMatrixWorld(true);
  function altitude(x,z) {
    let u=T.MathUtils.clamp((x+3000)/25,0,239.99),v=T.MathUtils.clamp((z+3298)/25,0,239.99);
    const i=Math.floor(u),j=Math.floor(v),k=j*K+i,a=u-i,b=v-j;
    const h=.01*(a+b<=1?grid[k]*(1-a-b)+grid[k+1]*a+grid[k+K]*b:grid[k+K+1]*(a+b-1)+grid[k+1]*(1-b)+grid[k+K]*(1-a));
    return Math.max(h+13,tops[k]+4,tops[k+1]+4,tops[k+K]+4,tops[k+K+1]+4);
  }
  function limit(p) {
    const r=Math.hypot(p.x,p.z+298);
    if(r>2780){p.x*=2780/r;p.z=(p.z+298)*2780/r-298;}
    const dist=Math.max(0,Math.abs(p.x+18)-278,Math.abs(p.z+278)-329);
    if(dist>0)p.y=Math.max(p.y,altitude(p.x,p.z)*T.MathUtils.smoothstep(dist,0,74));
  }
  const cDusk=new T.Color(0xffd6cc), cNight=new T.Color(0x526488), cSnow=new T.Color(0xeef4fa), cSnowNight=new T.Color(0x6e82a8);
  function update(eye,dusk,night,snow,fine){
    duskLevel.value=dusk;
    nightLevel.value=night;
    snowLevel.value=snow;
    const range=(fine?1190:790)+Math.min(3600,eye.y*4.8);
    for(const [o,b] of woods)o.visible=b.distanceToPoint(eye)<range;
    for(const [o,b] of nearby)o.visible=b.distanceToPoint(eye)<range*1.42;
    for(const m of mats.values()) {
      m.color.set(0xe8ebed).lerp(cDusk,dusk*.41*(1-night)).lerp(cNight,night*.55);
      if(snow>.01) m.color.lerp(night>.5?cSnowNight:cSnow,snow*.58);
    }
    field.color.set(0xe2ead8).lerp(cDusk,dusk*.37*(1-night)).lerp(cNight,night*.48);
    if(snow>.01) field.color.lerp(night>.5?cSnowNight:cSnow,snow*.35);
  }
  return {root,limit,update,shade,rainLevel,uniforms:{mineralMap:{value:grain},stoneMap:{value:stone}}};
}
