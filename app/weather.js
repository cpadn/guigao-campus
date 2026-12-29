import * as T from 'three';

// 遮雨高度是 GLB 实体朝地面投影的最高点。朝上看见天的地方才接雨。
export async function siteDetails(){
  const get=async file=>{
    const r=await fetch(new URL('./landscape/'+file,import.meta.url));
    if(!r.ok)throw Error('无法载入景观文件 '+file);
    return r;
  };
  const [raw,beds]=await Promise.all([get('cover.bin').then(r=>r.arrayBuffer()),get('beds.json').then(r=>r.json())]);
  const data=new Uint8Array(raw);
  if(data.length!==2880*2880)throw Error('檐口高度图不完整');
  const cover=new T.DataTexture(data,2880,2880,T.RedFormat);
  cover.minFilter=cover.magFilter=T.NearestFilter;cover.needsUpdate=true;
  return {cover,beds};
}
export const coverGLSL=/*glsl*/`uniform sampler2D coverMap;
float roofAt(vec2 xz){
  vec2 q=(xz+vec2(320.,632.))/720.;
  if(min(q.x,q.y)<0.||max(q.x,q.y)>=1.)return -4.;
  return textureLod(coverMap,q,0.).r*81.6-4.;
}
`;
// 每轮雨滴位置随格子和周期变化，环形波从落点扩散，边缘和远处柔化。
export const ringGLSL=/*glsl*/`vec3 rainRing(vec2 uv,float now){
  vec2 id=floor(uv);
  vec3 q=fract(id.xyx*vec3(.1831,.1943,.2973));
  q+=dot(q,q.yzx+19.19);
  float tick=now*1.51+fract((q.x+q.z)*q.y);
  vec2 seed=fract((q.xy+q.yz)*q.zy+floor(tick)*vec2(.37,.63));
  vec2 rel=fract(uv)-.5-.29*(seed-.5);
  float phase=fract(tick),r=length(rel),h=r-.31*phase;
  float amp=(1.-phase)*smoothstep(.0,.09,phase)*(1.-smoothstep(.31,.35,r));
  float hit=amp*exp(-h*h*570.)*cos(80.*h);
  return vec3(hit*rel/(r+.006),hit);
}
`;
export function rainfall(camera,uniforms){
  const count=8700, seeds=new Float32Array(count*4);let s=13579;
  for(let i=0;i<seeds.length;i++){
    s=(Math.imul(s,1664525)+1013904223)>>>0;
    seeds[i]=s/4294967296;
  }
  const g=new T.InstancedBufferGeometry();
  g.setAttribute('position',new T.Float32BufferAttribute([-1,0,0,1,0,0,-1,1,0,1,1,0],3));
  g.setIndex([0,1,2,2,1,3]);g.instanceCount=count;
  g.setAttribute('seed',new T.InstancedBufferAttribute(seeds,4));
  const material=new T.ShaderMaterial({uniforms,transparent:true,depthWrite:false,side:T.DoubleSide,
    vertexShader:coverGLSL+`
      attribute vec4 seed;
      uniform float time,rain,dusk;
      varying float strength;
      varying vec2 v;
      void main(){
        float speed=6.6+3.1*seed.w;
        vec3 volume=vec3(28.,16.,28.);
        vec3 wind=vec3(.63+.2*seed.z,-speed,.24);
        vec3 p=mod(seed.xyz*volume+wind*time-cameraPosition+volume*.5,volume)-volume*.5;
        float dist=length(p),h=cameraPosition.y+p.y;
        float floorY=roofAt(cameraPosition.xz+p.xz);
        float alpha=rain*smoothstep(.43,1.6,dist)*(1.-smoothstep(8.,14.,dist));
        alpha*=smoothstep(.0,.24,h-floorY)*(1.-smoothstep(6.,8.,abs(p.y)));
        strength=alpha*(.107+.205*seed.w)*(1.-.32*dusk);
        vec3 dir=normalize(wind);
        vec3 across=cross(dir,p);
        across*=inversesqrt(max(dot(across,across),.00001));
        v=position.xy;
        float width=clamp(dist*.00069,.0028,.013);
        p+=across*width*v.x-dir*v.y*(.084+.145*seed.w);
        gl_Position=alpha<.001?vec4(2.,2.,2.,1.):projectionMatrix*vec4(mat3(viewMatrix)*p,1.);
      }`,
    fragmentShader:`varying float strength;varying vec2 v;
      void main(){
        float alpha=strength*(1.-abs(v.x))*smoothstep(.0,.13,v.y)*(1.-v.y*v.y);
        gl_FragColor=vec4(.79,.88,.95,alpha);
        #include <colorspace_fragment>
      }`});
  material.forceSinglePass=true;
  const mesh=new T.Mesh(g,material);
  mesh.name='细雨 · 屋檐遮挡';mesh.frustumCulled=false;mesh.visible=false;mesh.renderOrder=6;
  // 单独的图层，湖面倒影相机不重复渲染雨丝。
  mesh.layers.set(2);camera.layers.enable(2);
  return {mesh,update(fine){
    mesh.visible=uniforms.rain.value>.003&&camera.position.y<110;
    g.instanceCount=fine?count:3800;
  }};
}
