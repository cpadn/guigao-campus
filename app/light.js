import * as T from 'three';
import {coverGLSL,ringGLSL} from './weather.js';

const smoothstep=(e0,e1,x)=>{
  const t=T.MathUtils.clamp((x-e0)/(e1-e0||1),0,1);
  return t*t*(3-2*t);
};

// 24 小时连续太阳/月亮轨迹与昼夜氛围解算（保留贵高经典 10:00 晴昼与 18:10 紫粉晚霞）
export function evalTimeOfDay(rawHour) {
  const hour=((rawHour%24)+24)%24;
  // 日出 06:00 (+X 偏南) -> 正午 12:15 (高空偏南) -> 日落 18:30 (-X 偏南)
  const daySpan=(hour-6.0)/12.5;
  const sunAngle=daySpan*Math.PI;
  const rawSin=Math.sin(sunAngle);
  const sunElev=rawSin*0.86;
  const sunDir=new T.Vector3(
    Math.cos(sunAngle),
    Math.max(-0.25,sunElev),
    0.42+0.26*Math.max(0,rawSin)
  ).normalize();

  // 月亮在夜间从东偏南升起、午夜高悬、清晨西落
  const nightHour=hour>=18?hour-18:hour+6; // 0..12 对应 18:00..06:00
  const moonAngle=(nightHour/12.0)*Math.PI;
  const moonDir=new T.Vector3(
    Math.cos(moonAngle)*0.92,
    Math.max(0.18,Math.sin(moonAngle)*0.78+0.12),
    -0.36-0.18*Math.sin(moonAngle)
  ).normalize();

  // 朝霞 (05:15~07:45) 与 紫粉晚霞 (16:50~19:35)
  const dawn=Math.exp(-Math.pow((hour-6.25)/0.95,2));
  const sunset=Math.exp(-Math.pow((hour-18.18)/0.98,2));
  const dusk=T.MathUtils.clamp(Math.max(sunset,dawn*0.82),0,1);

  // 深夜权重：18:40 -> 20:10 渐入夜，04:40 -> 06:15 渐破晓
  const nightIn=smoothstep(18.55,20.05,hour);
  const nightOut=1-smoothstep(4.65,6.18,hour);
  const night=hour>=12?nightIn:nightOut;

  // 路灯、建筑窗灯、春节灯笼统一在黄昏至黎明点亮
  const lampGlow=T.MathUtils.clamp(Math.max(
    smoothstep(17.15,18.45,hour),
    1-smoothstep(5.55,6.75,hour)
  ),0,1);

  let periodLabel='晴昼', periodKind='day';
  if(hour<5.0 || hour>=20.5) {periodLabel=hour<4.5||hour>=22.5?'深夜':'夜景';periodKind='night';}
  else if(hour<7.4) {periodLabel='日出';periodKind='dawn';}
  else if(hour<11.2) {periodLabel='上午';periodKind='day';}
  else if(hour<14.2) {periodLabel='正午';periodKind='day';}
  else if(hour<17.1) {periodLabel='午后';periodKind='day';}
  else if(hour<19.4) {periodLabel='晚霞';periodKind='dusk';}
  else {periodLabel='初夜';periodKind='night';}

  return {hour,dusk,dawn,sunset,night,lampGlow,sunDir,moonDir,periodLabel,periodKind};
}

export function formatClock(rawHour) {
  const h=((rawHour%24)+24)%24;
  const hh=Math.floor(h);
  const mm=Math.floor((h-hh)*60);
  return `${String(hh).padStart(2,'0')}:${String(mm).padStart(2,'0')}`;
}

const vertex=/* glsl */`
attribute vec4 paint, surface, lamp;
uniform float roomCode;
varying vec4 vPaint, vSurface, vLamp;
varying vec3 vSite;
`;
const fragment=coverGLSL+ringGLSL+/* glsl */`
varying vec4 vPaint, vSurface, vLamp;
varying vec3 vSite;
uniform float dusk, night, lampGlow, snow, rain, time, detailPower;
uniform sampler2D lightingMap;
uniform sampler2D washMap;
uniform sampler2D grainMap;
uniform sampler2D mineralMap, stoneMap, cloudsMap;
uniform highp sampler3D fixtureMap;
uniform vec4 roomGain,windowGain;
uniform vec3 feet;
uniform vec3 sunDir;
uniform vec3 moonDir;

float randBlock(vec2 p) {
  vec3 t=fract(vec3(p.xyx)*vec3(.1173,.1037,.1215));
  t+=dot(t,t.yzx+19.19);
  return fract((t.x+t.y)*t.z);
}
float joint(vec2 cell,float size) {
  vec2 delta=abs(fract(cell-.5)-.5), aa=max(fwidth(cell),vec2(.00001));
  vec2 line=(1.-smoothstep(vec2(size)-aa*.48,vec2(size)+aa*.56,delta))*min(vec2(1.),vec2(size*1.8)/aa);
  return max(line.x,line.y);
}

// 暮色与夜晚按面与实例共同控制分批点亮。窗框后的竖帘和上亮下暗的暖光保留玻璃反射。
vec3 windowLight(vec3 pos, vec3 N, vec3 dye, float strength, float evening, vec3 ray) {
  float x=mix(pos.z,pos.x,step(abs(N.x),abs(N.z)));
  float rnd=vLamp.a;
  float activeRoom=smoothstep(.13+.68*rnd,.37+.62*rnd,evening);
  float rooms=mix(windowGain.z,windowGain.w,smoothstep(windowGain.x,windowGain.y,rnd));
  float blind=.53+.55*smoothstep(.0,.95,vSurface.w);
  blind*=.916+.061*sin(x*13.)+.038*cos(x*3.75)+.062*sin(x*6.92);
  vec3 refl=reflect(ray,N);
  float fresnel=pow(clamp(1.-abs(dot(ray,N)),0.,1.),3.);
  vec3 sky=mix(vec3(.18,.39,.64),vec3(.29,.109,.177),dusk);
  sky=mix(sky,vec3(.045,.075,.145),night);
  sky=mix(sky,mix(vec3(.51,.58,.64),vec3(.14,.16,.24),max(dusk*.7,night)),rain);
  sky=mix(sky,vec3(.48,.58,.68)*(1.-.65*night),snow*.42);
  float shine=.025+smoothstep(-.14,.5,refl.y)*(.18+.38*fresnel);
  sky+=mix(vec3(.64,.64,.56),vec3(.62,.27,.21),dusk)*(1.-night)*(1.-rain)*pow(max(0.,dot(refl,sunDir)),14.);
  sky+=vec3(.32,.42,.65)*night*(1.-rain)*pow(max(0.,dot(refl,moonDir)),22.);
  vec3 tint=dye*mix(vec3(1.18,.74,.62),vec3(.98,1.06,1.21),fract(rnd*16.));
  return tint*activeRoom*strength*blind*rooms*(1.22+.26*night) + sky*shine + .023*sky*rnd;
}
`;
const shade=/* glsl */`
vec3 pos=vSite;
vec3 V=normalize(pos-cameraPosition);
vec3 N=normalize(transformNormalByInverseViewMatrix(normal,viewMatrix));
float family=floor(vPaint.a*255.+.5);
float distanceXZ=length(pos-cameraPosition);
vec2 uv=(pos.xz+vec2(320.,632.))/720.;
vec3 base=vPaint.rgb*vPaint.rgb;
float intensity=vSurface.z*vSurface.z*20.;
vec3 dye=vLamp.rgb*vLamp.rgb;
vec3 sheet=texture2D(lightingMap,uv).rgb;
float horizontal=smoothstep(.40,.95,N.y);
vec2 fill=texture(fixtureMap,vec3((pos.xz+vec2(320.,600.))/640.,(pos.y+1.)/26.)).rg;
float contact=1.-smoothstep(.25,2.85,abs(pos.y));
float grainFade=1.-smoothstep(27.,126.,distanceXZ);
vec2 grainUV=pos.xz+pos.y*.651;
float broad=texture2D(grainMap,grainUV*.034).g-.5;
float grit=texture2D(grainMap,grainUV*.55).r-.5;
float ao=(1.-.53*sheet.r*contact)*mix(.84,1.,smoothstep(.03,.74,pos.y)+horizontal*contact*.68);
ao*=1.-.30*horizontal*exp(-dot(pos.xz-feet.xz,pos.xz-feet.xz)*4.65-abs(pos.y-feet.y)*2.);
float detailFade=1.-smoothstep(18.,68.,distanceXZ);
float along=mix(pos.z,pos.x,step(abs(N.x),abs(N.z)));
vec2 planeUV=abs(N.y)>.65?pos.xz:vec2(along,pos.y);
float nearGain=detailPower*grainFade;
vec3 fleck=vec3(0.);
if(nearGain>.001 && family!=7. && family!=8. && family!=9.) {
  fleck=texture2D(mineralMap,planeUV*.34).rgb-.495;
  fleck+=.36*(texture2D(mineralMap,planeUV.yx*.123).rgb-.495);
}
if(family==1.) {
  float tufts=texture2D(grainMap,pos.xz*.052).b-.5;
  base*=vec3(.93,1.01,.88)*(1.+.44*broad+.22*tufts+.28*grainFade*grit+nearGain*fleck.g*.34);
} else if(family==3.) {
  float tracks=1.-smoothstep(.48,1.,abs(fract((pos.z<0.?pos.x:pos.z)*.294)-.5)*2.);
  base*=vec3(.82,.84,.84)*(1.+.24*broad+.22*grit*grainFade+.48*fleck.b*nearGain-.038*tracks);
  roughnessFactor=clamp(.85+.12*fleck.b,.58,.98);
} else if(family==2.) {
  vec2 cell=planeUV/(abs(N.y)>.65?vec2(.6):vec2(.86,.38));
  // 亭内铺面围绕原模型圆心转 45 度，保留 GLB 自带的八角形嵌缝和外围红砖。
  vec2 localP=pos.xz-vec2(30.8,-238.9);
  if(N.y>.98&&abs(pos.y-4.089)<.0018&&dot(localP,localP)<22.29){
    cell=vec2(localP.x+localP.y,localP.y-localP.x)/.77;
    float alternate=mod(floor(cell.x)+floor(cell.y),2.);
    base*=mix(vec3(.794,.822,.837),vec3(1.044,1.022,.966),alternate);
  }
  float seam=joint(cell,.006)*detailFade;
  float edge=joint(cell+.009,.009)*detailFade;
  float tile=randBlock(floor(cell))-.5;
  float sand=dot(base,vec3(.3,.59,.11));
  base*=vec3(.98,.978,.964)*(1.+.15*broad+(.14*grit+tile*.095)*grainFade+fleck.g*.30*nearGain);
  base*=1.-.26*seam+.052*edge;
  base+=max(.0,fleck.r)*.018*nearGain*(1.-sand);
  roughnessFactor=clamp(roughnessFactor+seam*.20+tile*.065*detailFade+fleck.g*.09*nearGain,.20,.96);
} else if(family==4.) {
  float brick=1.-smoothstep(.25,.41,base.r);
  vec2 cell=vec2(along,pos.y)*mix(vec2(3.96,11.2),vec2(3.58,8.4),brick);
  cell.x+=.5*mod(floor(cell.y),2.);
  float mortar=joint(cell,.023)*(1.-horizontal)*detailFade;
  float tint=randBlock(floor(cell))-.5;
  base*=vec3(.965,.954,.938)*(1.+.10*broad+.10*grit*grainFade+.18*fleck.r*nearGain+.06*tint*detailFade);
  base*=1.-(.11+.07*brick)*mortar;
  base*=1.-.14*(1.-smoothstep(.03,.75,pos.y));
  roughnessFactor=clamp(roughnessFactor+mortar*.12+grit*.04*grainFade,.26,.98);
} else if(family==5.) {
  float ribAxis=mix(pos.x,pos.z,step(abs(N.z),abs(N.x)));
  float rib=sin(ribAxis*20.)*.5+.5;
  float coursing=joint(vec2(along*5.9,pos.y*11.),.042);
  base*=vec3(1.,.90,.84)*(1.+.12*broad+.16*grit*grainFade)*(.92+(.16*rib-.20*coursing)*detailFade);
} else if(family==6.) {
  float warm=smoothstep(.28,4.8,pos.y)*(.62+.38*abs(N.y));
  base*=mix(vec3(.76,.88,.80),vec3(1.05,1.10,.92),warm)*(.92+.26*broad+.16*grit);
  ao*=mix(.74,1.02,warm);
} else if(family==10.) {
  vec2 st=vec2(.48+pos.x*.092,.047+(pos.y-.45)*.24);
  vec3 plate=texture2D(stoneMap,st).rgb;
  vec3 ore=texture2D(stoneMap,vec2(.155,.48)+.18*sin(vec2(pos.z*1.25,pos.y*1.7)+.55*broad)).rgb;
  float face=smoothstep(-32.4,-31.49,pos.z)*smoothstep(.01,.72,N.z);
  base=mix(ore*vec3(.87,.86,.79),plate,face)*(.86+.18*broad+.25*fleck.r*nearGain);
  base*=mix(.76,1.,smoothstep(.48,1.1,pos.y));
  roughnessFactor=.74+.18*fleck.r;
} else if(family==11.) {
  float vein=sin(planeUV.y*95.+sin(planeUV.x*3.5)+2.4*broad+1.9*grit);
  base*=1.+.16*broad+(.10*vein+.20*fleck.g)*nearGain;
} else if(family==12.) {
  base=vec3(.251,.004,.010)*(.9+.14*fleck.r);
  roughnessFactor=.36;
} else if(family==13.) {
  base*=vec3(.85,.72,.78)*(1.+.08*broad+.11*fleck.r*nearGain);
  roughnessFactor=.41;
}
if(nearGain>.001 && (family==2.||family==3.||family==4.||family==10.||family==11.)) {
  vec3 grainNormal=vec3(fleck.r,fleck.b,fleck.g);
  normal=normalize(normal+mat3(viewMatrix)*(grainNormal-N*dot(grainNormal,N))*nearGain*(family==3.?.22:family==10.?.18:.07));
}
// 细雨天气：屋檐遮雨 + 湿润路面微反光 + 浅洼涟漪 + 暮夜路灯拉长倒影（电影感雨景）
if(rain>.001 && (family==2.||family==3.) && N.y>.82 && pos.y<6.){
  float wet=rain*smoothstep(.82,.98,N.y)*(1.-smoothstep(.34,.64,roofAt(pos.xz)-pos.y));
  float variation=texture2D(grainMap,pos.xz*.00184).g+.29*texture2D(grainMap,pos.xz*.0067).b+.28*fleck.r;
  float pool=smoothstep(.64,.81,variation);
  float grazing=pow(1.-clamp(-dot(V,N),0.,1.),3.);
  vec3 ripple=vec3(0.);
  if(detailPower>.5&&distanceXZ<24.&&wet>.01){
    ripple=rainRing(pos.xz*2.62,time)*(1.-smoothstep(10.,24.,distanceXZ))*pool;
    normal=normalize(normal+mat3(viewMatrix)*vec3(ripple.x,0.,ripple.y)*.14*wet);
  }
  vec3 overcast=mix(vec3(.41,.49,.53),vec3(.105,.114,.168),max(dusk,night));
  float halo=wet*(.025+.23*grazing+.042*pool+.115*max(ripple.z,0.))*(.54+.66*pool);
  totalEmissiveRadiance+=overcast*halo*(.56+.44*ao);
  if(lampGlow>.001&&wet>.01&&distanceXZ<58.&&pos.y<1.&&V.y<-.014){
    vec2 stepXZ=V.xz/max(-V.y,.045);
    float smear=clamp((pos.y+.5)*.3+.36*grit+.47*fleck.g,-.34,.53);
    float shine=0.;
    for(int k=0;k<5;k++){
      float h=3.48+float(k)*.98-pos.y+smear;
      vec2 lampUV=uv+(stepXZ*h+fleck.rb*.44+ripple.xy*.3)/720.;
      shine+=textureLod(lightingMap,lampUV,1.25).b*(1.-abs(float(k)-2.)*.25);
    }
    float hold=wet*lampGlow*(1.-smoothstep(36.,58.,distanceXZ))*(.21+.79*pool);
    totalEmissiveRadiance+=vec3(.52,.263,.098)*min(1.6,shine)*hold*(.66+.66*grit);
  }
  roughnessFactor=mix(roughnessFactor,mix(.48,.175,pool)+.056*grit,wet);
  base*=1.-wet*(.30+.19*pool);
}
diffuseColor.rgb=base*min(1.,ao);

// 大雪天气全校室外积雪覆盖（室内由 fixtureMap.r 自动豁免，屋顶/树冠/草坪/路面厚积雪 + 冰晶微闪）
if(snow>.001 && family!=7. && family!=8. && family!=9.) {
  float indoorMask=smoothstep(.15,.44,fill.r);
  float sNoise=texture2D(grainMap,pos.xz*.021).g*.64+texture2D(grainMap,pos.xz*.115).r*.36;
  float upMask=smoothstep(.30,.76,N.y+(sNoise-.48)*.26);
  float matGain=family==1.?1.15:(family==5.?1.22:(family==6.?1.12:(family==3.?0.92:1.0)));
  float snowCover=clamp(upMask*matGain*snow*(1.-indoorMask*.94),0.,1.);
  float ledgeFrost=(1.-upMask)*smoothstep(.55,.86,sNoise)*snow*.14*(1.-indoorMask);
  float cover=clamp(snowCover+ledgeFrost,0.,1.);
  // 白天微蓝雪白、黄昏暖粉雪韵、夜晚清冷月蓝雪色
  vec3 snowAlb=mix(vec3(.88,.93,.99),vec3(.96,.84,.88),dusk*.62);
  snowAlb=mix(snowAlb,vec3(.56,.66,.84),night*.52);
  float driftShade=.90+.16*sNoise;
  diffuseColor.rgb=mix(diffuseColor.rgb, snowAlb*driftShade*min(1.,ao+.16), cover);
  roughnessFactor=mix(roughnessFactor, .54, cover);
  float spark=pow(max(0.,texture2D(grainMap,pos.xz*3.8+V.xz*.45).r),14.)*grainFade*snowCover;
  totalEmissiveRadiance+=spark*mix(vec3(.55,.68,.88),vec3(.38,.48,.75),night)*.85;
}

float floorLight=sheet.g*lampGlow*(1.-smoothstep(.2,3.55,abs(pos.y)))*(.2+.8*horizontal);
totalEmissiveRadiance+=floorLight*vec3(.58,.43,.22)*sqrt(max(diffuseColor.rgb,vec3(.04)))*(1.+.25*night);
// 层间分离的漫射补光，兼顾吊顶、立面和朝上的桌面。瓷砖、钢面另取掠射高光。
vec3 bounce=fill.r*mix(vec3(.21,.22,.24),vec3(.72,.48,.24),lampGlow)
           +fill.g*lampGlow*vec3(.96,.52,.17);
totalEmissiveRadiance+=base*bounce*(.76+.24*N.y);
if(vSurface.x<.32 && family!=7. && family!=8.) {
  float rim=1.-clamp(dot(-V,N),0.,1.);
  float polish=1.-smoothstep(.19,.32,vSurface.x);
  vec3 environment=mix(vec3(.29,.41,.55),vec3(.20,.12,.25),dusk);
  environment=mix(environment,vec3(.07,.10,.18),night);
  environment=mix(environment,vec3(.47,.45,.42)+bounce*.54,fill.r);
  totalEmissiveRadiance+=environment*(.36*vSurface.y+polish*(.026+.26*rim*rim*rim));
  roughnessFactor+=grit*.034*grainFade;
}
if(family==7.) {
  totalEmissiveRadiance+=windowLight(pos,N,dye,intensity,lampGlow,V);
  diffuseColor.rgb*=1.-lampGlow*.68;
}
if(family==8. || family==9.) {
  float fade=lampGlow;
  if(family==8. && vSurface.w>0.) {
    float r=vSurface.w;
    intensity*=mix(roomGain.z,roomGain.w,smoothstep(roomGain.x,roomGain.y,r));
    fade=smoothstep(.09+.52*r,.45+.54*r,lampGlow);
  }
  totalEmissiveRadiance+=mix(mix(vec3(1.,.96,.87),dye,.35)*vLamp.a,dye*intensity*(1.+.18*night),fade);
}
if(lampGlow>.001 && pos.y>.35 && pos.y<12. && abs(N.y)<.81) {
  vec4 local=texture2D(washMap,uv);
  float y=(pos.y-mod(local.b*255.,128.)*.1)*(local.b>.5?-1.:1.);
  vec2 offset=(local.rg*255.-128.)/32.+(fract(uv*2048.)-.5)*.3515625;
  float radius=.32+.252*clamp(y,.0,5.);
  float blend=exp(-dot(offset,offset)/(radius*radius))*smoothstep(-.24,.35,y)*(1.-smoothstep(.58,4.32,y));
  totalEmissiveRadiance+=lampGlow*blend*local.a*vec3(2.35,1.04,.19)*sqrt(base);
}
`;

// 红通道保存树根和基座接触暗部，绿通道保存路灯的地面光斑。
function atlases(nav) {
  const W=2048, k=W/720, tex=document.createElement('canvas');
  tex.width=tex.height=W;
  const ctx=tex.getContext('2d');
  ctx.fillStyle='#000'; ctx.fillRect(0,0,W,W);
  ctx.scale(k,k); ctx.translate(320,632);
  const pool=(x,z,r,c)=>{
    const fill=ctx.createRadialGradient(x,z,0,x,z,r);
    fill.addColorStop(0,c); fill.addColorStop(.49,c+'65'); fill.addColorStop(1,c+'00');
    ctx.fillStyle=fill;ctx.fillRect(x-r,z-r,2*r,2*r);
  };
  for(const b of nav.blockers) {
    if(b.maxY<.4||b.minY>.65||b.name.includes('水面')) continue;
    if(b.center) pool(...b.center,b.radius+(/树|荆|柳/.test(b.name)?2.4:.75),'#e90000');
    if(b.polygon) {
      ctx.beginPath();for(const v of b.polygon) ctx.lineTo(...v);ctx.closePath();
      ctx.strokeStyle='#730000';ctx.lineWidth=1.4;ctx.stroke();ctx.fillStyle='#bd0000';ctx.fill();
    }
  }
  ctx.globalCompositeOperation='lighter';
  for(const [x,y,z] of nav.streetLights) pool(x,z,Math.max(4.3,y*1.33),'#00e300');
  // 蓝通道保存夜景路灯与洗墙灯位置，供雨天地面积水倒影使用
  for(const [x,y,z] of nav.streetLights) pool(x,z,1.36,'#0000fc');
  for(const {position:[x,h,z]} of nav.lighting.wash) if(h>2.6&&h<7.7)pool(x,z,1.07,'#0000dc');
  const light=new T.CanvasTexture(tex);
  light.flipY=false;
  const raw=new Uint8Array(W*W*4);
  for(const w of nav.lighting.wash) {
    const [x,h,z]=w.position, [a,aim,b]=w.target;
    const X=(x*.36+a*.64+320)*k, Z=(z*.36+b*.64+632)*k;
    for(let j=Math.floor(Z-10);j<=Z+10;j++) for(let i=Math.floor(X-10);i<=X+10;i++) {
      const q=(j*W+i)*4, dx=i+.5-X,dz=j+.5-Z;
      if(raw[q+3] && Math.hypot(raw[q]-128,raw[q+1]-128)<Math.hypot(dx,dz)*32/k) continue;
      raw[q]=Math.round(128+dx*32/k);raw[q+1]=Math.round(128+dz*32/k);
      raw[q+2]=Math.round(h*10)+(aim<h?128:0);
      raw[q+3]=w.zone==='gate'?255:114;
    }
  }
  const wash=new T.DataTexture(raw,W,W);
  wash.magFilter=wash.minFilter=T.NearestFilter;wash.needsUpdate=true;
  return [light,wash];
}
// 2 × 2 × 1 米单元。R 是室内灯具的间接光，G 是只在暮色/夜间打开的檐下和场地灯。
function fixtures(nav) {
  const W=320,H=26,values=new Uint8Array(W*W*H*2);
  function pool([x,y,z],radius,depth,gain,channel=0) {
    const u=(x+320)/2-.5,v=(z+600)/2-.5,r=radius/2;
    for(let k=Math.max(0,Math.ceil(y+.5-depth));k<=Math.min(H-1,y+1);k++) {
      const dy=(y+.5-k)/depth, power=gain*(1-.68*dy*dy);
      for(let j=Math.ceil(v-r);j<=v+r;j++) for(let i=Math.ceil(u-r);i<=u+r;i++) {
        const t=1-((i-u)**2+(j-v)**2)/(r*r);
        if(t<=0) continue;
        const q=2*((k*W+j)*W+i)+channel;
        values[q]=Math.max(values[q],Math.round(power*t*t));
      }
    }
  }
  for(const p of nav.roomLights['Light.Room']) pool(p,3.25,3.8,206);
  for(const p of nav.roomLights['Light.Hall']) pool(p,6,7,168);
  for(const p of nav.schoolLights) pool(p,3.65,4.5,164);
  for(const p of nav.storeLights) pool(p,3.7,4,232);
  for(const p of nav.hallLights) pool(p,5.4,4,232);
  for(const p of nav.athleticsLights) pool(p,8,12,158);
  for(const {type,position,target,watts,name} of nav.lighting.emitters) {
    if(type==='POINT') pool(position,4.5,4.35,Math.min(255,watts*1.9),1);
    else if(target[1]<position[1] && name!=='分叉路灯' && name!=='弘德楼横匾') {
      const depth=position[1]-target[1]+1.6;
      pool([target[0],position[1],target[2]],depth*.9,depth,Math.min(180,watts*.46),1);
    }
  }
  const texture=new T.Data3DTexture(values,W,W,H);
  texture.format=T.RGFormat;
  texture.minFilter=texture.magFilter=T.LinearFilter;
  texture.needsUpdate=true;
  // 202 的三盏局部灯在 dorm.js 挂载后才有世界坐标。
  function addRoom(group) {
    for(const light of group.children) if(light.isPointLight)
      pool(light.getWorldPosition(new T.Vector3()).toArray(),3.05,3.15,164);
    texture.needsUpdate=true;
  }
  return {texture,addRoom};
}
export function noiseTexture() {
  const size=256, data=new Uint8Array(size*size*4);
  let seed=59631;
  const rand=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)>>>24);
  for(let i=0;i<data.length;i+=4) {
    data[i]=rand();data[i+1]=rand();data[i+2]=rand();data[i+3]=255;
  }
  const t=new T.DataTexture(data,size,size);
  t.magFilter=T.LinearFilter;t.minFilter=T.LinearMipmapLinearFilter;
  t.wrapS=t.wrapT=T.RepeatWrapping;t.generateMipmaps=true;t.needsUpdate=true;
  return t;
}
export function campusMaterial(nav,uniforms) {
  const [light,wash]=atlases(nav);
  uniforms.lightingMap={value:light};
  const {roomVariation,windowVariation,evening}=nav.lighting;
  const roomCode=Math.round(255*Math.sqrt(evening['Light.Room'].strength/20));
  const mat=new T.MeshStandardMaterial({side:T.DoubleSide});
  mat.shadowSide=T.DoubleSide;
  mat.onBeforeCompile=s=>{
    Object.assign(s.uniforms,uniforms,{washMap:{value:wash},
      roomCode:{value:roomCode},
      roomGain:{value:[...roomVariation.random,...roomVariation.gain]},
      windowGain:{value:windowVariation.instance}});
    s.vertexShader=vertex+s.vertexShader.replace('#include <worldpos_vertex>',`
      #include <worldpos_vertex>
      vPaint=paint;vSurface=surface;vLamp=lamp;
      vec4 site=vec4(transformed,1.);
      #ifdef USE_INSTANCING
        site=instanceMatrix*site;
      #endif
      vSite=(modelMatrix*site).xyz;
      vec3 seed=modelMatrix[3].xyz;
      #ifdef USE_INSTANCING
        seed+=instanceMatrix[3].xyz;
      #endif
      float room=fract(dot(seed,vec3(.3721,.154,.187)));
      if(abs(paint.a*255.-7.)<.1) vLamp.a=fract(lamp.a+room);
      if(abs(paint.a*255.-8.)<.1 && abs(surface.z*255.-roomCode)<.1)
        vSurface.w=max(.001,room);`);
    s.fragmentShader=fragment+s.fragmentShader
      .replace('#include <roughnessmap_fragment>','float roughnessFactor=max(.18,vSurface.x);')
      .replace('#include <metalnessmap_fragment>','float metalnessFactor=vSurface.y*.76;')
      .replace('#include <emissivemap_fragment>',shade);
  };
  return mat;
}
export function lighting(scene,renderer,nav) {
  renderer.toneMapping=T.AgXToneMapping;
  renderer.shadowMap.enabled=true;
  renderer.shadowMap.type=T.PCFShadowMap;
  const sky=new T.HemisphereLight(), sun=new T.DirectionalLight();
  scene.add(sky,sun,sun.target);
  scene.fog=new T.FogExp2(0xbad8f0,.002);
  sun.castShadow=true;
  sun.shadow.mapSize.set(3072,3072);
  sun.shadow.normalBias=.045;
  sun.shadow.bias=-.00009;
  sun.shadow.radius=1.45;
  const uniforms={
    grainMap:{value:noiseTexture()},
    coverMap:{value:null},
    mineralMap:{value:null},
    stoneMap:{value:null},
    feet:{value:new T.Vector3()},
    dusk:{value:0},
    night:{value:0},
    lampGlow:{value:0},
    snow:{value:0},
    rain:{value:0},
    detailPower:{value:0.78},
    sunDir:{value:new T.Vector3(0.5,0.6,0.5).normalize()},
    moonDir:{value:new T.Vector3(-0.4,0.7,-0.4).normalize()},
    time:{value:0}
  };
  const {texture,addRoom}=fixtures(nav);
  uniforms.fixtureMap={value:texture};
  const material=campusMaterial(nav,uniforms);
  const bulbs=new T.BufferGeometry();
  bulbs.setAttribute('position',new T.Float32BufferAttribute(nav.streetLights.flat(),3));
  const halos=new T.Points(bulbs,new T.ShaderMaterial({
    transparent:true,depthWrite:false,blending:T.AdditiveBlending,
    uniforms:{lampGlow:uniforms.lampGlow,pixelHeight:{value:1}},
    vertexShader:`uniform float pixelHeight;
      void main(){
        vec4 p=modelViewMatrix*vec4(position,1.);
        gl_PointSize=clamp(pixelHeight*1.84/-p.z,3.,196.);
        p.z+=.16;
        gl_Position=projectionMatrix*p;
      }`,
    fragmentShader:`uniform float lampGlow;
      void main() {
        float d=length(gl_PointCoord-.5);
        float glow=.22*exp(-d*d*28.)+.44*exp(-d*d*249.);
        gl_FragColor=vec4(1.,.84,.61,glow*lampGlow);
      }`
  }));
  halos.renderOrder=4;scene.add(halos);
  const sources=nav.lighting.sun;
  const directions={};
  for(const [key,source] of Object.entries(sources))
    directions[key]=new T.Vector3().fromArray(source.direction).normalize().negate();
  const cDay=new T.Color(), cDusk=new T.Color(), cNight=new T.Color(), cSnow=new T.Color();
  const shadowDir=new T.Vector3();
  const last=new T.Vector3(1e3,0,1e3),lastView=new T.Vector3(),caster=new T.Vector3(),lastDir=new T.Vector3();
  let prevSpan=-1,lastShadow=-1,wasFollow=false;
  let envs=null;
  function setEnv(e) {
    envs=e;
    if(envs?.day) {
      scene.environment=envs.day;
      scene.environmentIntensity=.38;
    }
  }

  function update(view,player,state,time,drone,dirView,day='east',follow=false) {
    // 兼容传入对象 {hour, snow, rain} 或旧版数值 dusk
    const snow=typeof state==='object'?(state.snow||0):0;
    const rain=typeof state==='object'?(state.rain||0):0;
    const tod=typeof state==='object'
      ? evalTimeOfDay(state.hour ?? 10.5)
      : {hour:state>.5?18.2:10.5,dusk:state,dawn:0,sunset:state,night:0,lampGlow:state,
         sunDir:directions[day].clone().lerp(directions.dusk,state).normalize(),
         moonDir:new T.Vector3(-0.3,0.7,-0.4).normalize()};

    uniforms.time.value=time;
    uniforms.dusk.value=tod.dusk;
    uniforms.night.value=tod.night;
    uniforms.lampGlow.value=tod.lampGlow;
    uniforms.snow.value=snow;
    uniforms.rain.value=rain;
    uniforms.sunDir.value.copy(tod.sunDir);
    uniforms.moonDir.value.copy(tod.moonDir);
    uniforms.feet.value.set(player.x,follow && player.grounded?player.y:-1000,player.z);

    if(envs) {
      const want=tod.night>.55 && envs.night ? envs.night : (tod.dusk>.45 ? envs.dusk : envs.day);
      if(scene.environment!==want) scene.environment=want;
      const baseEnv=T.MathUtils.lerp(.38,.26,tod.dusk);
      scene.environmentIntensity=T.MathUtils.lerp(baseEnv,.18,tod.night)*(1+snow*.15);
    }

    halos.visible=tod.lampGlow>.035;
    halos.material.uniforms.pixelHeight.value=renderer.domElement.height;

    // 柔和半球天空与地面补光（白天清朗 -> 朝暮暖粉 -> 深夜清冷月蓝 + 细雨柔漫射 / 大雪反射提亮）
    cDay.set(0xe1efff); cDusk.set(0xbfb1ec); cNight.set(0x283a62); cSnow.set(0xdde8f5);
    sky.color.copy(cDay).lerp(cDusk,tod.dusk).lerp(cNight,tod.night);
    if(rain>.01) sky.color.lerp(cSnow.set(tod.night>.5?0x26324c:0xccd7e0),rain*.58);
    if(snow>.01) sky.color.lerp(cSnow.set(tod.night>.5?0x3a4d78:0xdbe7f6),snow*.36);

    cDay.set(0xe3cfbb); cDusk.set(0xe29785); cNight.set(0x1f263b);
    sky.groundColor.copy(cDay).lerp(cDusk,tod.dusk).lerp(cNight,tod.night);
    if(rain>.01) sky.groundColor.lerp(cSnow.set(tod.night>.5?0x1b2232:0x9ea9b2),rain*.55);
    if(snow>.01) sky.groundColor.lerp(cSnow.set(tod.night>.5?0x384664:0xd5e3f2),snow*.52);

    const daySkyI=T.MathUtils.lerp(1.91,1.04,tod.dusk);
    sky.intensity=T.MathUtils.lerp(daySkyI,.62+.22*snow,tod.night)*(1-snow*.06*(1-tod.night))*(1-rain*.18*(1-tod.night));

    // 主方向光：白天太阳 -> 朝暮金橙 -> 夜晚月光（保证阴影始终清晰连贯）
    const sunUp=smoothstep(-0.04,0.16,tod.sunDir.y);
    cDay.fromArray(sources[day].linearRGB);
    cDusk.fromArray(sources.dusk.linearRGB);
    if(tod.dawn>tod.sunset && tod.dawn>.15) cDusk.setRGB(1.0,0.58,0.28);
    cNight.setRGB(0.46,0.62,0.96);

    if(tod.night>.55) {
      shadowDir.copy(tod.moonDir);
      sun.color.copy(cNight);
      sun.intensity=(0.48+0.12*snow)*smoothstep(0.45,0.85,tod.night)*(1-rain*.45);
    } else {
      shadowDir.copy(tod.sunDir);
      if(shadowDir.y<0.10) {shadowDir.y=0.10;shadowDir.normalize();}
      sun.color.copy(cDay).lerp(cDusk,tod.dusk);
      const baseEnergy=T.MathUtils.lerp(.76*sources[day].energy,sources.dusk.energy*1.25,tod.dusk);
      sun.intensity=baseEnergy*Math.max(.18,sunUp)*(1-snow*.34)*(1-rain*.52);
    }

    renderer.toneMappingExposure=T.MathUtils.lerp(1.49+.07*tod.dusk-.23*snow, 1.48+.06*snow, tod.night);

    // 唯美大气雾效：晴天淡蓝 -> 晚霞玫瑰粉 -> 深夜静谧黛蓝 -> 细雨青灰薄雾 -> 大雪浪漫银雾
    cDay.set(0x9abfd7); cDusk.set(0xd895a5); cNight.set(0x10192b);
    scene.fog.color.copy(cDay).lerp(cDusk,tod.dusk).lerp(cNight,tod.night);
    if(rain>.01) {
      cSnow.set(0xc2ccd4).lerp(new T.Color(0x808796),tod.dusk*.7).lerp(new T.Color(0x131926),tod.night);
      scene.fog.color.lerp(cSnow,rain*.78);
    }
    if(snow>.01) {
      cSnow.set(0xcfdce9).lerp(new T.Color(0xcfa8b8),tod.dusk*.6).lerp(new T.Color(0x1c2840),tod.night);
      scene.fog.color.lerp(cSnow,snow*.72);
    }
    const baseDens=.00132+.00022*tod.dusk+.00029*tod.night+.00135*rain+.00192*snow;
    scene.fog.density=baseDens/(1+Math.max(0,view.y-6)*.0048);

    const span=drone?Math.max(154,Math.min(495,Math.ceil(view.y/35)*88)):125;
    const dirMoved=lastDir.distanceToSquared(shadowDir)>.00018;
    const refresh=dirMoved || last.distanceTo(view)>span*.21 || span!==prevSpan || (drone && lastView.dot(dirView)<.958);
    if(refresh) {
      const cam=sun.shadow.camera;
      cam.left=cam.bottom=-span;cam.right=cam.top=span;
      cam.near=1;cam.far=1600;cam.updateProjectionMatrix();
      sun.target.position.set(view.x,0,view.z);
      if(drone) {
        const aim=Math.min(620,view.y/Math.max(.36,-dirView.y));
        const center=sun.target.position;
        center.x=T.MathUtils.clamp(center.x+dirView.x*aim,-269,232);
        center.z=T.MathUtils.clamp(center.z+dirView.z*aim,-565,24);
      }
      sun.position.copy(sun.target.position).addScaledVector(shadowDir,740);
      sun.shadow.normalBias=span/2500;
      sun.shadow.bias=-.000055*span/100;
      last.copy(view);lastView.copy(dirView);lastDir.copy(shadowDir);prevSpan=span;
    }
    const moved=caster.distanceToSquared(player)>.0025;
    sun.shadow.autoUpdate=false;
    if(refresh || follow!==wasFollow || (follow && moved && time-lastShadow>=1/30)) {
      caster.copy(player);
      sun.shadow.needsUpdate=true;
      lastShadow=time;
    }
    wasFollow=follow;
    return tod;
  }
  return {uniforms,material,update,sun,setEnv,addRoom};
}
