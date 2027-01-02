import * as T from 'three';
import {ringGLSL} from './weather.js';

const clouds=/* glsl */`
uniform float dusk, night, lampGlow, snow, rain, time;
uniform vec3 sunDir, moonDir;
uniform vec4 daySky[4],lateSky[4];
uniform sampler2D grainMap,cloudsMap;
float noiseP(vec2 p) {
  vec2 b=floor(p), f=fract(p);
  f=f*f*(3.-2.*f);
  return texture2D(grainMap,(b+.5+f)/256.).g;
}
float fbm(vec2 p) {
  mat2 t=mat2(1.63,1.26,-1.26,1.63);
  float q=.5*noiseP(p);p=t*p+12.7;
  q+=.25*noiseP(p);p=t*p;
  q+=.125*noiseP(p);p=t*p;
  q+=.0625*noiseP(p);p=t*p;
  q+=.03125*noiseP(p);p=t*p;
  return q+.015625*noiseP(p);
}
vec3 gradientSky(float h,vec4 stops[4]) {
  vec3 sky=mix(stops[0].rgb,stops[1].rgb,smoothstep(stops[0].a,stops[1].a,h));
  sky=mix(sky,stops[2].rgb,smoothstep(stops[1].a,stops[2].a,h));
  return mix(sky,stops[3].rgb,smoothstep(stops[2].a,stops[3].a,h));
}
float starHash(vec3 p) {
  p=fract(p*vec3(443.8975,397.2973,491.1871));
  p+=dot(p,p.yxz+19.19);
  return fract((p.x+p.y)*p.z);
}
vec3 skyColor(vec3 d) {
  float h=max(0.,d.y);
  float sun=max(0.,dot(d,sunDir));
  float moon=max(0.,dot(d,moonDir));
  float band=2.166*h+.014;
  vec3 blue=gradientSky(band,daySky);
  vec3 rose=gradientSky(band,lateSky);
  rose+=vec3(.235,.067,-.011)*pow(sun,5.);
  vec3 nightSky=mix(vec3(.11,.15,.25),vec3(.022,.038,.082),smoothstep(0.,.65,h));
  vec3 sky=mix(blue,rose,dusk)+mix(vec3(.28,.288,.20),vec3(.52,.289,.102),dusk)*(1.-night)*pow(sun,24.);
  sky=mix(sky,nightSky,night);
  // 下雪天浪漫银灰冬日天色
  vec3 winterSky=mix(vec3(.68,.76,.85),vec3(.13,.17,.27),night);
  winterSky=mix(winterSky,vec3(.74,.56,.62),dusk*.5*(1.-night));
  sky=mix(sky,winterSky,snow*.58);

  // 星空与明月（夜晚显现，下雪厚云时柔化）
  if(night>.03 && h>.02) {
    vec3 cell=floor(d*240.);
    vec3 f=fract(d*240.)-.5;
    float r=starHash(cell);
    float star=step(.9935,r)*smoothstep(.38,.05,length(f));
    float twinkle=.65+.35*sin(time*(2.2+r*5.5)+r*80.);
    vec3 starTint=mix(vec3(.82,.90,1.),vec3(1.,.93,.80),fract(r*37.));
    sky+=starTint*star*twinkle*night*(1.-snow*.72)*smoothstep(.04,.28,h)*1.15;
    // 月盘与清辉月晕
    float moonDisc=smoothstep(.99915,.99952,moon);
    float moonHalo=pow(moon,48.)*.24+pow(moon,180.)*.36;
    sky+=vec3(.88,.93,1.)*(moonDisc*1.35+moonHalo)*night*(1.-snow*.55);
  }

  vec2 uv=vec2(atan(d.z,d.x)*.159154943+.5+time*.000113,asin(clamp(h,0.,1.))*.63661977);
  vec3 cloud=texture2D(cloudsMap,uv).rgb;
  float lit=smoothstep(.18,.82,cloud.g-.24*cloud.b+.085*sun);
  float cover=smoothstep(.039,.126,h)*clamp(cloud.r+snow*.26,0.,1.);
  vec3 white=mix(vec3(.647,.728,.83),vec3(1.,.998,.982),lit);
  vec3 pink=mix(vec3(.51,.32,.53),vec3(1.,.744,.689),lit);
  pink+=vec3(.16,.058,.014)*(1.-smoothstep(.09,.24,h));
  vec3 darkCloud=mix(vec3(.065,.09,.15),vec3(.18,.23,.34),lit);
  vec3 cloudCol=mix(mix(white,pink,dusk),darkCloud,night);
  cloudCol=mix(cloudCol,mix(vec3(.76,.82,.89),vec3(.17,.22,.32),night),snow*.46);
  float edges=pow(sun,8.)*sqrt(max(0.,1.-cloud.r))*(1.-night);
  sky=mix(sky,cloudCol+vec3(.4,.31,.22)*edges,cover*(.972-.22*night));

  vec2 stratum=vec2(d.x*2.37+d.z,d.z*1.96+d.y*4.26)/(h+.17)+vec2(time*.002,3.);
  float silk=smoothstep(.55,.811,fbm(stratum))*(1.-cover)*smoothstep(.025,.26,h);
  vec3 silkCol=mix(mix(vec3(.97),vec3(1.,.641,.675),dusk),vec3(.24,.31,.46),night);
  sky=mix(sky,silkCol,.174*silk*(1.-night*.45));
  // 太阳盘（仅日出至日落期间显现）
  float sunVis=smoothstep(-.04,.06,sunDir.y)*(1.-night)*(1.-snow*.68)*(1.-rain);
  sky+=vec3(1.,.75,.45)*(.39*pow(sun,288.)+.84*smoothstep(.99972,.99982,sun))*(1.-.64*cover)*sunVis;
  // 低角度前向散射随云层厚度减弱，水面与天空共用太阳方向。
  float aureole=.014/(1.025-sun);
  vec3 scatter=mix(vec3(1.,.86,.63),vec3(1.,.48,.21),dusk);
  sky+=scatter*aureole*(.42+.58*exp(-4.*h))*(1.-cover*.83)*sunVis;
  if(rain>.001) {
    float sheet=fbm(stratum*.51+vec2(time*.009,0.));
    vec3 over=mix(vec3(.80,.83,.85),vec3(.48,.55,.62),smoothstep(.03,.85,h));
    over=mix(over,over*vec3(.53,.53,.65),dusk);
    over=mix(over,vec3(.07,.095,.15),night);
    over*=.99+(sheet-.5)*.28+.12*(lit-.5)*cover;
    sky=mix(sky,over,rain);
  }
  return sky;
}
`;
const backdrop=/* glsl */`
varying vec3 direction;
`+clouds+`
void main() {
  vec3 d=normalize(direction);
  vec3 tint=skyColor(d);
  // 三层山脊共享角方向，在转动镜头时保持静止。
  float h=d.y*1.51+max(0.,cameraPosition.y)*.00032;
  if(h<.17) {
    vec2 p=d.xz;
    float hi=fbm(p*8.71)*.080+fbm(p*3.56)*.047-.002;
    float mid=fbm(p*13.1+8.)*.068+fbm(p*4.7)*.027-.005;
    float lo=fbm(p*23.6-8.)*.047+.005*noiseP(p*470.);
    vec3 far=mix(mix(vec3(.61,.744,.816),vec3(.51,.369,.493),dusk),vec3(.09,.13,.22),night);
    vec3 near=mix(mix(vec3(.396,.549,.555),vec3(.224,.179,.262),dusk),vec3(.055,.085,.14),night);
    vec3 snowHill=mix(vec3(.80,.86,.93),vec3(.20,.26,.38),night);
    far=mix(far,snowHill,snow*.62);
    near=mix(near,snowHill*.88,snow*.55);
    tint=mix(tint,far,1.-smoothstep(hi-.001,hi+.001,h));
    tint=mix(tint,mix(far,near,.49),1.-smoothstep(mid-.001,mid+.001,h));
    tint=mix(tint,near,1.-smoothstep(lo-.001,lo+.001,h));
    vec3 foot=mix(mix(vec3(.38,.55,.425),vec3(.218,.177,.228),dusk),vec3(.05,.075,.12),night);
    foot=mix(foot,snowHill*.92,snow*.72);
    tint=mix(tint,foot,1.-smoothstep(-.06,.009,h));
  }
  float air=smoothstep(150.,940.,cameraPosition.y)*(1.-smoothstep(-.23,.026,d.y));
  vec3 airCol=mix(mix(vec3(.687,.801,.863),vec3(.822,.569,.645),dusk),vec3(.08,.12,.21),night);
  tint=mix(tint,airCol,air);
  vec3 wetAir=mix(mix(vec3(.765,.798,.822),vec3(.501,.523,.586),dusk),vec3(.11,.14,.21),night);
  tint=mix(tint,wetAir,rain*(1.-smoothstep(.05,.185,h-air))*.88);
  gl_FragColor=vec4(pow(max(tint,vec3(.0)),vec3(2.2)),1.);
  #include <colorspace_fragment>
}`;

// 校界以外只延伸远景植被。复用校内已有林带树种，保留两条校外道路的通视走廊。
function treeLine(scene,model,nav,material) {
  let seed=1703;
  const rand=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296);
  const trees=new Map();
  const marks=document.createElement('canvas');
  marks.width=marks.height=1536;
  const ctx=marks.getContext('2d');
  ctx.fillStyle='#000';ctx.fillRect(0,0,1536,1536);ctx.translate(768,1024);
  const edge=nav.ground.boundary;
  for(let i=0;i<edge.length;i++) {
    const [a,b]=edge[i], [x,z]=edge[(i+1)%edge.length];
    const length=Math.hypot(x-a,z-b);
    for(let j=0;j<length;j+=5.8+rand()*3.9) {
      const u=j/length;
      const X=a+(x-a)*u,Z=b+(z-b)*u;
      const lanes=[8+rand()*5];
      if(rand()<.65) lanes.push(18+rand()*10);
      for(const d of lanes) {
        const px=X+(X+20)*d/295, pz=Z+(Z+265)*d/300;
        if(Math.abs(px-241)<18||Math.abs(pz-33)<14||Math.abs(pz-53)<7||Math.abs(pz+203)<8||Math.abs(pz+380)<8)continue;
        const r=(.88+rand()*.82);
        const mat=new T.Matrix4().makeRotationY(rand()*6.28);
        mat.scale(new T.Vector3(r*1.26,r*(.64+.38*rand()),r*1.26));
        mat.setPosition(px,-.046,pz);
        const i=Math.floor(rand()*model.trees.length);
        const cell=i*1024+Math.floor(px/205)*32+Math.floor(pz/205);
        if(!trees.has(cell))trees.set(cell,{i,placements:[]});
        trees.get(cell).placements.push(mat);
        const rad=5.4*r,g=ctx.createRadialGradient(px,pz,0,px,pz,rad);
        g.addColorStop(0,'#fff');g.addColorStop(1,'#fff0');
        ctx.fillStyle=g;ctx.fillRect(px-rad,pz-rad,2*rad,2*rad);
      }
    }
  }
  trees.forEach(({i,placements})=>{
    const row=new T.InstancedMesh(model.trees[i],material,placements.length);
    placements.forEach((m,j)=>row.setMatrixAt(j,m));
    row.name='校外林带背景';row.receiveShadow=true;
    scene.add(row);
  });
  const shade=new T.CanvasTexture(marks);shade.flipY=false;
  return shade;
}
export function horizon(scene,uniforms,nav,model,material) {
  const ramp=stops=>({value:stops.map(([h,rgb])=>new T.Vector4(...rgb.map(v=>v**(1/2.2)),h))});
  uniforms.daySky=ramp(nav.lighting.sky.day);
  uniforms.lateSky=ramp(nav.lighting.sky.dusk);
  const shade=treeLine(scene,model,nav,material);
  const dome=new T.Mesh(new T.SphereGeometry(1830,48,28),new T.ShaderMaterial({
    side:T.BackSide,depthWrite:false,uniforms,
    vertexShader:`varying vec3 direction;
    void main() {
      direction=position;
      gl_Position=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);
      gl_Position.z=gl_Position.w;
    }`, fragmentShader:backdrop
  }));
  dome.frustumCulled=false;dome.renderOrder=100;
  scene.add(dome);
  return shade;
}

// 远岸看灯槽时，沿原灯带在镜像相机内补一圈柔光（黄昏与夜晚全亮）
function arcGlow(nav,uniforms) {
  const {strip,material}=nav.lakeArc;
  const lamp=nav.lighting.evening[material];
  const geom=new T.BufferGeometry(),points=[],side=[],indices=[];
  for(const [x,y,z] of strip) {
    const i=side.length;
    if(i) indices.push(i-2,i-1,i,i,i-1,i+1);
    points.push(x,y-.44,z,x,y+.44,z);
    side.push(-1,1);
  }
  geom.setAttribute('position',new T.Float32BufferAttribute(points,3));
  geom.setAttribute('edge',new T.Float32BufferAttribute(side,1));
  geom.setIndex(indices);
  const glow=new T.Mesh(geom,new T.ShaderMaterial({
    side:T.DoubleSide,transparent:true,depthWrite:false,blending:T.AdditiveBlending,
    uniforms:{lampGlow:uniforms.lampGlow,tint:{value:new T.Color('#'+lamp.hex).multiplyScalar(lamp.strength*.37)}},
    vertexShader:`attribute float edge;
      varying float height;
      void main(){height=edge;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:`uniform float lampGlow;
      uniform vec3 tint;
      varying float height;
      void main(){gl_FragColor=vec4(tint,lampGlow*exp(-5.*height*height));}`
  }));
  glow.material.forceSinglePass=true;
  glow.layers.set(1);
  return glow;
}

export function lakeSurface(lake,uniforms,nav) {
  const mirror=new T.PerspectiveCamera();
  const glow=arcGlow(nav,uniforms);
  mirror.layers.enable(1);
  const target=new T.WebGLRenderTarget(896,512,{type:T.HalfFloatType});
  const matrix=new T.Matrix4(),reflection={value:0};
  const water=nav.lighting.water;
  const waves=new T.Vector2(...water.waveAxis).multiplyScalar(water.noiseScale/256);
  const tint=new T.Color('#'+water.base).convertLinearToSRGB();
  lake.material=new T.ShaderMaterial({
    uniforms:{...uniforms,reflection,waterImage:{value:target.texture},mirrorVP:{value:matrix},
      waves:{value:waves},lakeTint:{value:tint},bump:{value:water.bumpStrength}},
    vertexShader:`varying vec3 site;
      void main(){
        site=(modelMatrix*vec4(position,1.)).xyz;
        gl_Position=projectionMatrix*viewMatrix*vec4(site,1.);
      }`,
    fragmentShader:clouds+ringGLSL+`
    varying vec3 site;
    uniform sampler2D waterImage;
    uniform mat4 mirrorVP;
    uniform float reflection,bump;
    uniform vec2 waves;
    uniform vec3 lakeTint;
    void main() {
      vec3 ray=normalize(site-cameraPosition);
      vec2 q=site.xz;
      float dist=length(site-cameraPosition);
      // 结冰后水面波纹静止为平整晶莹冰面
      float waveFade=1.-snow*.92;
      vec2 ripple=(texture2D(grainMap,q*waves+vec2(time*.003,-time*.006)).rg-.5)*waveFade;
      ripple+=.55*(texture2D(grainMap,q*waves*2.37+vec2(-time*.006,time*.009)).gb-.5)*waveFade;
      if(rain>.001 && snow<.35 && dist<48.) {
        vec3 rr=rainRing(q*1.65,time)*(1.-smoothstep(18.,48.,dist))*rain*(1.-snow);
        ripple+=rr.xy*.65;
      }
      vec3 N=normalize(vec3(ripple.x*bump,1.,ripple.y*bump*1.64));
      vec3 r=reflect(ray,N);
      float fresnel=.12+.66*pow(1.-clamp(dot(N,-ray),0.,1.),3.);
      vec3 sky=mix(mix(vec3(.59,.72,.81),vec3(.72,.43,.45),dusk),vec3(.08,.12,.22),night);
      if(reflection>.001) {
        vec4 uv=mirrorVP*vec4(site,1.);
        vec2 st=uv.xy/uv.w*.5+.5;
        st+=ripple*vec2(.009,.064)*clamp(70./dist,.39,1.38);
        float edge=smoothstep(.0,.05,min(min(st.x,st.y),min(1.-st.x,1.-st.y)));
        if(edge*reflection<.999)sky=skyColor(r);
        vec3 reflected=texture2D(waterImage,st).rgb;
        sky=mix(sky,pow(max(reflected,vec3(0.)),vec3(.4545)),.96*reflection*edge);
      } else sky=skyColor(r);
      vec3 water=mix(mix(lakeTint,vec3(.184,.152,.279),dusk),vec3(.04,.07,.13),night);
      water*=.91+.19*noiseP(q*.085);
      vec3 c=mix(water,sky,fresnel);
      c+=pow(max(0.,dot(r,sunDir)),710.)*vec3(1.,.828,.607)*(1.-night)*(1.-snow*.7);
      c+=pow(max(0.,dot(r,moonDir)),360.)*vec3(.72,.84,1.)*night*.85;

      // 大雪天气：龙湖结成剔透冰面（冰裂纹 + 雾面霜雪斑 + 冰面微弱镜面倒影）
      if(snow>.001) {
        float n1=fbm(q*.075);
        float n2=fbm(q*.22+vec2(4.1,7.3));
        // 细腻冰裂纹线
        float crackA=1.-smoothstep(0.,.028,abs(fbm(q*.14+vec2(1.7,-2.3))-.5));
        float crackB=1.-smoothstep(0.,.022,abs(fbm(q*.31+vec2(-5.2,3.1))-.49));
        float cracks=clamp(crackA*.75+crackB*.55,0.,1.);
        // 湖面薄雪堆
        float snowPatch=smoothstep(.54,.78,n1*.72+n2*.28);
        vec3 iceDeep=mix(vec3(.50,.72,.84),vec3(.18,.29,.45),night);
        vec3 iceFrost=mix(vec3(.86,.93,.98),vec3(.42,.52,.68),night);
        iceFrost=mix(iceFrost,vec3(.92,.80,.86),dusk*.48*(1.-night));
        vec3 iceCol=mix(iceDeep,iceFrost,.48+.30*n2);
        iceCol=mix(iceCol,mix(vec3(.95,.98,1.),vec3(.65,.76,.92),night),cracks*.58);
        iceCol=mix(iceCol,mix(vec3(.91,.95,.99),vec3(.50,.59,.74),night),snowPatch*.76);
        // 冰面柔和镜面反射（在无雪斑处透出湖岸与灯火倒影）
        float iceRefl=(.28+.35*fresnel)*(1.-snowPatch*.82);
        vec3 frozen=mix(iceCol, mix(iceCol,sky,.72), iceRefl);
        // 冰面清冽高光
        vec3 hiDir=night>.5?moonDir:sunDir;
        float iceSpec=pow(max(0.,dot(r,hiDir)),140.)*(1.-snowPatch*.75);
        frozen+=mix(vec3(.9,.95,1.),vec3(.65,.78,1.),night)*iceSpec*.55;
        c=mix(c,frozen,snow);
      }

      vec3 distFog=mix(mix(vec3(.62,.78,.86),vec3(.795,.55,.63),dusk),vec3(.10,.15,.25),night);
      distFog=mix(distFog,mix(vec3(.80,.86,.93),vec3(.18,.24,.36),night),snow*.7);
      c=mix(c,distFog,smoothstep(95.,740.,dist)*.6);
      gl_FragColor=vec4(pow(max(c,vec3(0.)),vec3(2.2)),1.);
      #include <colorspace_fragment>
    }`
  });
  const h=nav.water.height;
  const plane=new T.Plane(),clip=new T.Vector4(),corner=new T.Vector4();
  const last=new T.Vector3(1e4,0,0),lastDir=new T.Vector3();
  const cells=[],shore=nav.water.polygon;
  const step=16;
  const zs=shore.map(p=>p[1]),end=Math.max(...zs);
  for(let z=Math.min(...zs)+step/2;z<end;z+=step) {
    const cuts=[];
    for(let i=0;i<shore.length;i++) {
      const [a,b]=shore[i],[x,y]=shore[(i+1)%shore.length];
      if((b>z)!==(y>z)) cuts.push(a+(x-a)*(z-b)/(y-b));
    }
    cuts.sort((a,b)=>a-b);
    for(let i=0;i<cuts.length;i+=2) {
      for(let x=cuts[i];x<cuts[i+1];x+=step) {
        const right=Math.min(x+step,cuts[i+1]);
        cells.push(new T.Box3(new T.Vector3(x,h,z-step/2),new T.Vector3(right,h,z+step/2)));
      }
    }
  }
  const frustum=new T.Frustum(),vp=new T.Matrix4();
  let stamp=-1,dark=-1,fov=0;
  return function reflect(renderer,scene,camera,dir,time) {
    const eye=camera.position;
    reflection.value=0;
    if(eye.y>=178 || eye.y<=h)return;
    frustum.setFromProjectionMatrix(vp.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse));
    let nearest=128;
    for(const box of cells) {
      if(!frustum.intersectsBox(box))continue;
      const dx=Math.max(box.min.x-eye.x,eye.x-box.max.x,0);
      const dz=Math.max(box.min.z-eye.z,eye.z-box.max.z,0);
      nearest=Math.min(nearest,Math.sqrt(dx*dx+dz*dz));
      if(nearest<84)break;
    }
    reflection.value=(1.-T.MathUtils.smoothstep(eye.y,90,178))*(1.-T.MathUtils.smoothstep(nearest,84,128));
    if(reflection.value<=.001)return;
    const delta=eye.distanceTo(last),turn=dir.dot(lastDir);
    const jump=delta>2 || turn<.992 || camera.fov!==fov || camera.aspect!==mirror.aspect;
    const curLightKey=uniforms.dusk.value+uniforms.night.value*2+uniforms.snow.value*4+uniforms.rain.value*8;
    if(!jump && (time-stamp<.049 || (delta<.42 && turn>.9985 && Math.abs(dark-curLightKey)<.004 && time-stamp<.62)))return;
    stamp=time;dark=curLightKey;last.copy(eye);lastDir.copy(dir);fov=camera.fov;
    mirror.position.set(eye.x,2*h-eye.y,eye.z);
    mirror.lookAt(eye.x+dir.x,mirror.position.y-dir.y,eye.z+dir.z);
    mirror.aspect=camera.aspect;mirror.fov=fov+9;
    mirror.updateProjectionMatrix();mirror.updateMatrixWorld();
    plane.normal.set(0,1,0);plane.constant=-h;
    plane.applyMatrix4(mirror.matrixWorldInverse);
    clip.set(...plane.normal,plane.constant);
    corner.set(Math.sign(clip.x),Math.sign(clip.y),1,1).applyMatrix4(mirror.projectionMatrixInverse);
    clip.multiplyScalar(2/clip.dot(corner));
    const e=mirror.projectionMatrix.elements;
    e[2]=clip.x;e[6]=clip.y;e[10]=clip.z+1;e[14]=clip.w;
    matrix.multiplyMatrices(mirror.projectionMatrix,mirror.matrixWorldInverse);
    if(!glow.parent)scene.add(glow);
    glow.visible=uniforms.lampGlow.value>.005;
    const savedTarget=renderer.getRenderTarget(),auto=renderer.shadowMap.autoUpdate;
    lake.visible=false;
    renderer.shadowMap.autoUpdate=false;
    try {
      renderer.setRenderTarget(target);
      renderer.render(scene,mirror);
    } finally {
      renderer.setRenderTarget(savedTarget);
      renderer.shadowMap.autoUpdate=auto;
      lake.visible=true;
    }
  };
}

// 将半球积云的密度与受光预积分到经纬纹理，漫游时只查表，天空和湖面共用。
export function cloudsTexture(renderer,uniforms) {
  const sky=new T.WebGLRenderTarget(3072,768,{depthBuffer:false,generateMipmaps:true,
    minFilter:T.LinearMipmapLinearFilter,wrapS:T.RepeatWrapping});
  const mesh=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({
    uniforms:{grainMap:uniforms.grainMap},
    vertexShader:`varying vec2 st;
      void main(){st=uv;gl_Position=vec4(position.xy,0.,1.);}`,
    fragmentShader:/* glsl */`
      varying vec2 st;
      uniform sampler2D grainMap;
      float n3(vec3 p) {
        vec3 b=floor(p),f=fract(p);
        f=f*f*(3.-2.*f);
        vec2 q=b.xz+f.xz+vec2(67.,193.)*b.y+.5;
        return mix(textureLod(grainMap,q/256.,0.).g,
          textureLod(grainMap,(q+vec2(67.,193.))/256.,0.).g,f.y);
      }
      float mist(vec3 p) {
        float n=n3(p)*.56+n3(p*2.27)*.248+n3(p*4.94)*.12;
        return n+n3(p*10.38)*.061+n3(p*23.12)*.034+n3(p*45.1)*.017;
      }
      void main() {
        float a=(st.x-.5)*6.2831853, b=st.y*1.5707963;
        vec3 dir=vec3(cos(b)*cos(a),sin(b),cos(b)*sin(a));
        float v=max(.065,dir.y);
        float coverage=0.,light=0.,volume=0.;
        float jitter=textureLod(grainMap,gl_FragCoord.xy/256.,0.).r;
        for(int i=0;i<26;i++) {
          float u=(float(i)+jitter)/26.;
          vec3 p=dir*((2.4+u*1.16)/v);
          p+=vec3(-9.5,1.69,16.);
          float clump=mist(p*1.34);
          float cap=.105*pow(abs(2.*u-1.),2.)+.078*smoothstep(.57,1.,u);
          float density=smoothstep(.551,.693,clump-cap);
          float opacity=1.-exp(-density*.198/max(.32,v));
          float receive=1.-smoothstep(.46,.69,n3(p*1.34+vec3(.2,.42,.22)));
          float weight=(1.-coverage)*opacity;
          light+=weight*(.22+.65*u+.26*receive);
          coverage+=weight;
          volume+=density*.03846;
          if(coverage>.994)break;
        }
        gl_FragColor=vec4(coverage,light/max(.0001,coverage),volume,1.);
      }`
  }));
  renderer.setRenderTarget(sky);
  renderer.render(mesh,new T.Camera());
  renderer.setRenderTarget(null);
  mesh.geometry.dispose();mesh.material.dispose();
  return sky.texture;
}

// 启动时一次性烘焙本地晴昼 / 晚霞 / 星空夜景三套 PMREM 环境反射贴图
export function skyEnvironment(renderer,uniforms,nav) {
  const pmrem=new T.PMREMGenerator(renderer);
  pmrem.compileEquirectangularShader();
  const envScene=new T.Scene();
  const sunDay=new T.Vector3().fromArray(nav.lighting.sun.east.direction).normalize().negate();
  const sunDusk=new T.Vector3().fromArray(nav.lighting.sun.dusk.direction).normalize().negate();
  const moonN=new T.Vector3(0.3,0.72,-0.45).normalize();
  const envUniforms={
    dusk:{value:0},night:{value:0},lampGlow:{value:0},snow:{value:0},
    time:{value:0},sunDir:{value:sunDay.clone()},moonDir:{value:moonN.clone()},
    daySky:uniforms.daySky,lateSky:uniforms.lateSky,
    grainMap:uniforms.grainMap,cloudsMap:uniforms.cloudsMap
  };
  const dome=new T.Mesh(new T.SphereGeometry(60,32,20),new T.ShaderMaterial({
    side:T.BackSide,uniforms:envUniforms,
    vertexShader:`varying vec3 direction;
      void main(){direction=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader:`varying vec3 direction;`+clouds+`
      void main(){
        vec3 d=normalize(direction);
        vec3 ground=mix(mix(vec3(.34,.36,.34),vec3(.24,.18,.22),dusk),vec3(.06,.08,.14),night);
        vec3 col=d.y>=0.?skyColor(d):mix(ground,skyColor(vec3(d.x,.02,d.z)),smoothstep(-.45,0.,d.y));
        gl_FragColor=vec4(pow(max(col,vec3(0.)),vec3(2.2)),1.);
      }`
  }));
  envScene.add(dome);
  envUniforms.dusk.value=0;envUniforms.night.value=0;
  envUniforms.sunDir.value.copy(sunDay);
  const day=pmrem.fromScene(envScene,.04,.1,120).texture;
  envUniforms.dusk.value=1;envUniforms.night.value=0;
  envUniforms.sunDir.value.copy(sunDusk);
  const dusk=pmrem.fromScene(envScene,.04,.1,120).texture;
  envUniforms.dusk.value=0;envUniforms.night.value=1;
  const night=pmrem.fromScene(envScene,.04,.1,120).texture;
  dome.geometry.dispose();dome.material.dispose();pmrem.dispose();
  return {day,dusk,night};
}
