/*!
 * 云上贵高 · Cloud GuiGao
 * 原创项目主创 / Project Leads: ZYJ & YJY
 * 项目主页: https://guigao.pages.dev/
 * 初始开发年份: 2026
 */
import * as T from 'three';
import {loadOutfitAsset as loadOutfitGLB} from './verified-glb.js';
import {clone as cloneSkeleton} from '../vendor/utils/SkeletonUtils.js';
import {mergeGeometries} from '../vendor/utils/BufferGeometryUtils.js';
import {RoundedBoxGeometry} from '../vendor/geometries/RoundedBoxGeometry.js';

export const OUTFITS=[
  {id:'uniform',name:'蓝白校服外套',short:'校服外套',tag:'贵高经典',accent:'#4e82cc',
   desc:'蓝白校服夹克配红白内搭与靛蓝斜纹长裤，清爽利落的校园日常穿搭',url:'./app/characters/02_uniform.glb?v=731'},
  {id:'gg_summer_polo',name:'贵高夏装 · 淡紫黑 Polo',short:'淡紫Polo',tag:'实拍还原',accent:'#c4a9dc',
   desc:'淡薰衣草紫网眼翻领 Polo 配黑侧拼白弧条、墨绿圆校徽与左袖彩标',url:'./app/characters/04_gg_summer_polo.glb?v=731'},
  {id:'gg_autumn_jacket',name:'贵高春秋装 · 浅绿运动外套',short:'浅绿外套',tag:'实拍还原',accent:'#8ed0b5',
   desc:'浅薄荷绿插肩立领拉链外套拼深墨绿与银灰滚边，配刺绣校徽及后领暗纹',url:'./app/characters/05_gg_autumn_jacket.glb?v=731'},
  {id:'daily',name:'日常休闲',short:'日常衬衣',tag:'轻爽通勤',accent:'#7fb3d5',
   desc:'浅蓝棉质衬衣叠穿白棉 T，搭配米色帆布包、腰带与精致腕表',url:'./app/characters/01_daily.glb?v=731'},
  {id:'summer',name:'橙红夏装',short:'橙红夏装',tag:'盛夏活力',accent:'#e86a48',
   desc:'活力橙红短袖配靛蓝长裤与米白网球鞋，轻盈透气的夏季造型',url:'./app/characters/03_summer.glb?v=731'},
  {id:'xiaonaiwa',name:'小奶蛙',short:'小奶蛙',tag:'趣味动作',accent:'#f6d995',
   desc:'奶黄色的小伙伴。停下脚步，挥挥手、伸个懒腰，或坐下来晃晃腿。',url:'./app/characters/06_xiaonaiwa.glb?v=731'},
  {id:'girl_1',name:'高马尾女生',short:'高马尾女生',tag:'贵高校服',accent:'#b3d2f6',
   desc:'高马尾配浅蓝短袖校服，深色运动裤和白色运动鞋。身高 1.66 米。',
   url:'./app/characters/07_girl_1.glb?v=731',previewUrl:'./app/characters/07_girl_1_preview.glb?v=731'},
  {id:'man_1',name:'半框眼镜男生',short:'眼镜男生',tag:'贵高校服',accent:'#38577e',
   desc:'黑色短发配半框眼镜，浅蓝翻领校服搭配深色运动裤。身高 1.75 米。',
   url:'./app/characters/08_man_1.glb?v=731',previewUrl:'./app/characters/08_man_1_preview.glb?v=731'}
];

// SkeletonUtils 只复制骨架，GLTF 的原材质和贴图仍由资产缓存持有。
// 同一实例内保持共享关系；角色之间只共享几何和纹理，绝不共享上色钩子。
const ownedScenes=new WeakSet();
function instantiateScene(source) {
  const scene=cloneSkeleton(source),materials=new Map();
  const own=m=>{
    if(!m) return m;
    if(!materials.has(m)) materials.set(m,m.clone());
    return materials.get(m);
  };
  scene.traverse(obj=>{
    if(obj.material) obj.material=Array.isArray(obj.material)?obj.material.map(own):own(obj.material);
  });
  ownedScenes.add(scene);
  return scene;
}

function releaseInstance(scene) {
  if(!ownedScenes.delete(scene)) return;
  scene.removeFromParent();
  const materials=new Set(),skeletons=new Set();
  scene.traverse(o=>{
    if(o.material) for(const m of Array.isArray(o.material)?o.material:[o.material]) if(m) materials.add(m);
    if(o.isSkinnedMesh) skeletons.add(o.skeleton);
  });
  for(const m of materials) m.dispose();
  for(const skeleton of skeletons) skeleton.dispose();
}

export function createOutfitPreview(gltf) {
  const scene=instantiateScene(gltf.scene);
  try {
    tuneCharacterMaterials(scene);
    return scene;
  } catch(error) {
    releaseInstance(scene);
    throw error;
  }
}
export function disposeOutfitPreview(scene) { releaseInstance(scene); }

// transformed 已经由蒙皮矩阵变形，袖口、手和鞋在各自的位置取光。
function lightCharacter(m, field, skin, cloth) {
  // 只有着色器源码的变体进入缓存键，uniform 值由各自材质上传。
  m.customProgramCacheKey=()=> 'visitor-731-'+!!field+'-'+skin+'-'+cloth;
  m.onBeforeCompile=s=>{
    if(field) {
      Object.assign(s.uniforms,field);
      s.vertexShader='varying vec3 vFigure;\n'+s.vertexShader.replace('#include <worldpos_vertex>',`
        #include <worldpos_vertex>
        vFigure=(modelMatrix*vec4(transformed,1.)).xyz;`);
      s.fragmentShader=`
        varying vec3 vFigure;
        uniform highp sampler3D fixtureMap;
        uniform sampler2D lightingMap;
        uniform highp sampler2DShadow figureDepth;
        uniform mat4 figureVP;
        uniform vec3 sunDir,moonDir;
        uniform float lampGlow,dusk,night,rain;
      `+s.fragmentShader;
    }
    s.fragmentShader=s.fragmentShader.replace('#include <lights_fragment_end>',`
      #include <lights_fragment_end>
      vec3 Nf=normalize(transformNormalByInverseViewMatrix(normal,viewMatrix));
      vec3 Vf=normalize(vViewPosition);
      float edgeF=pow(1.-clamp(dot(normal,Vf),0.,1.),3.);
      vec3 localFill=vec3(0.);
      float ambientF=1.;
      float wrapF=.6+.4*Nf.y;
      ${field?`
        vec2 roomF=texture(fixtureMap,vec3((vFigure.xz+vec2(320.,600.))/640.,(vFigure.y+1.)/26.)).rg;
        float poolF=texture2D(lightingMap,(vFigure.xz+vec2(320.,632.))/720.).g
                    *(1.-smoothstep(2.,5.,vFigure.y));
        localFill=vec3(1.,.865,.71)*roomF.r*(.37+.86*lampGlow)
                 +lampGlow*(vec3(1.,.55,.24)*roomF.g+vec3(1.,.73,.43)*poolF*.72);
        localFill*=.65+.35*Nf.y;
        vec3 keyF=normalize(mix(sunDir,moonDir,smoothstep(.44,.68,night)));
        float facingF=dot(Nf,keyF);
        vec3 st=(figureVP*vec4(vFigure+Nf*.0028,1.)).xyz*.5+.5;
        float shadeF=0.;
        for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)
          shadeF+=texture(figureDepth,vec3(st.xy+vec2(float(i),float(j))*.0026,st.z-.00065))/9.;
        reflectedLight.directDiffuse*=mix(.32,1.,shadeF);
        reflectedLight.directSpecular*=mix(.26,1.,shadeF);
        ambientF=.16+.84*(1.-night)+localFill.r;
        wrapF=clamp((facingF+.57)/1.57,0.,1.)*shadeF+.38*localFill.r;
        vec3 glowF=mix(mix(vec3(1.,.87,.69),vec3(1.,.43,.2),dusk),vec3(.43,.64,1.),night);
        float rimF=edgeF*smoothstep(.04,.8,dot(-Vf,mat3(viewMatrix)*keyF));
        reflectedLight.indirectDiffuse+=diffuseColor.rgb*localFill+
          glowF*rimF*(.10+.30*max(facingF,0.))*(1.-.65*rain)*(1.-roomF.r)*(.36+.64*shadeF);
      `:''}
      ${skin?`
        // 包裹漫反射及边缘透光近似皮肤暖散射。
        reflectedLight.indirectDiffuse+=diffuseColor.rgb*vec3(1.,.45,.29)*
          (.11*wrapF+.065*ambientF+.14*edgeF*ambientF);
      `:''}
      ${cloth?`
        // 保留原斜纹法线，沿褶面方向抬起靛青及墨绿的暗部。
        reflectedLight.indirectDiffuse+=sqrt(diffuseColor.rgb)*(.064+.056*Nf.y+.049*edgeF)*ambientF;
      `:''}
    `);
  };
}


// 统一校准角色 PBR 材质：消除 glTF 导出自带的纯白 Charlie sheen 泛白发灰与过高天空反光，还原真实织物与肤色质感
export function tuneCharacterMaterials(root,field=null) {
  root.traverse(obj=>{
    if(!obj.isMesh) return;
    obj.castShadow=true;
    obj.receiveShadow=true;
    obj.frustumCulled=false;
    const matsArr=Array.isArray(obj.material)?obj.material:[obj.material];
    for(const m of matsArr) {
      if(!m) continue;
      const name=m.name||'';
      if(m.map) {
        m.map.colorSpace=T.SRGBColorSpace;
        m.map.anisotropy=4;
      }
      const isEye=/瞳|眼/.test(name);
      const isMetal=/五金|表盘|贝壳扣|表带|^(Frame|Wire)$/.test(name);
      const isSkin=/肤色|^(Skin|Warm|Ear|Original face|Face)$/.test(name);
      const isHair=/发|眉|睫|^(Hair|Hair core|Hair light|Top|Shadow)$/.test(name);
      if(name==='Glass'||name==='Pad') {
        // 保留半框眼镜的透光度和粗糙度，避免透明镜片遮挡面部。
        m.depthWrite=false;
        m.envMapIntensity=.28;
        obj.castShadow=false;
      } else if(/软胶|唇 •|眼 •/.test(name)) {
        // 保留奶蛙 ORM 粗糙度和角膜的透明涂层。
        m.envMapIntensity=isEye?.65:.32;
      } else if(isEye) {
        if('envMapIntensity' in m) m.envMapIntensity=.62;
        if('roughness' in m) m.roughness=Math.min(m.roughness,.16);
      } else if(isMetal) {
        if('envMapIntensity' in m) m.envMapIntensity=.60;
      } else if(isSkin) {
        if('sheen' in m) m.sheen=0;
        if('specularIntensity' in m) m.specularIntensity=.22;
        if('envMapIntensity' in m) m.envMapIntensity=.26;
        if('roughness' in m) m.roughness=Math.max(m.roughness,.64);
      } else if(isHair) {
        if('sheen' in m) m.sheen=0;
        if('specularIntensity' in m) m.specularIntensity=.18;
        if('envMapIntensity' in m) m.envMapIntensity=.22;
        if('roughness' in m) m.roughness=Math.max(m.roughness,.68);
      } else {
        // 服装、织物、鞋面：关闭纯白 sheen 泛灰层，降低镜面与环境贴图强度，还原饱和真实的布料色彩
        if('sheen' in m) m.sheen=0;
        if(m.sheenColor) m.sheenColor.setRGB(0,0,0);
        if('specularIntensity' in m) m.specularIntensity=.08;
        if('envMapIntensity' in m) m.envMapIntensity=.16;
        if('roughness' in m) m.roughness=Math.max(m.roughness,.88);
      }
      const cloth=/长裤|斜纹|^(Sports|Trousers)$/.test(name);
      if(field||isSkin||cloth) lightCharacter(m,field,isSkin,cloth);
      m.needsUpdate=true;
    }
  });
}

// 周期性 Catmull-Rom 关键帧采样器：驱动真实生物力学步态曲线（Walk / Jog / Sprint）
function sampleCyclic(keys, u) {
  const n=keys.length;
  const f=((u%1)+1)%1*n;
  const i=Math.floor(f)%n;
  const t=f-Math.floor(f);
  const p0=keys[(i-1+n)%n], p1=keys[i], p2=keys[(i+1)%n], p3=keys[(i+2)%n];
  const t2=t*t, t3=t2*t;
  return .5*(
    (2*p1)+
    (-p0+p2)*t+
    (2*p0-5*p1+4*p2-p3)*t2+
    (-p0+3*p1-3*p2+p3)*t3
  );
}

// 每周期 8 点，u=0 触地。踝的前伸与离地量用米，脚掌俯仰用弧度。
// 支撑段每格后移约 1/8 周期步幅，摆动段先收跟再向前送膝。
const GAIT={
  walk:{
    reach:[ 0.28,  0.115,-0.05, -0.215,-0.36, -0.34, -0.09,  0.18],
    lift: [ 0,     0,     0,     0,     0.008, 0.055, 0.060, 0.042],
    foot: [ 0.14,  0.00,  0.00, -0.12, -0.46, -0.56, -0.20,  0.12],
    arm:  [-0.24, -0.12,  0.04,  0.20,  0.26,  0.14, -0.04, -0.18],
    elbow:[ 0.16,  0.18,  0.22,  0.30,  0.34,  0.28,  0.22,  0.18],
    bob:  [-0.052,-0.022,-0.009,-0.026,-0.052,-0.022,-0.009,-0.026]
  },
  jog:{
    reach:[ 0.255,-0.026,-0.307,-0.50, -0.53, -0.29,  0.12,  0.32],
    lift: [ 0,     0,     0,     0.092, 0.215, 0.133, 0.070, 0.072],
    foot: [ 0.05,  0.00, -0.36, -0.79, -0.94, -0.66, -0.19,  0.10],
    arm:  [-0.56, -0.26,  0.18,  0.52,  0.56,  0.26, -0.18, -0.50],
    elbow:[ 1.18,  1.28,  1.44,  1.56,  1.54,  1.42,  1.26,  1.16],
    bob:  [-0.034,-0.054,-0.030, 0.008,-0.034,-0.054,-0.030, 0.008]
  },
  sprint:{
    reach:[ 0.295,-0.124,-0.525,-0.615,-0.535,-0.245, 0.187, 0.375],
    lift: [ 0,     0,     0.086, 0.19,  0.278, 0.243, 0.159, 0.10],
    foot: [ 0.02, -0.03, -0.58, -0.98, -1.00, -0.66, -0.20,  0.12],
    arm:  [-0.78, -0.36,  0.24,  0.72,  0.78,  0.36, -0.24, -0.70],
    elbow:[ 1.30,  1.42,  1.62,  1.76,  1.74,  1.58,  1.40,  1.28],
    bob:  [-0.020,-0.048,-0.012, 0.030,-0.020,-0.048,-0.012, 0.030]
  }
};

function sampleGait(u, jogW, sprintW) {
  const s=(prop)=>{
    const w=sampleCyclic(GAIT.walk[prop],u);
    const j=sampleCyclic(GAIT.jog[prop],u);
    const sp=sampleCyclic(GAIT.sprint[prop],u);
    const wj=w+(j-w)*jogW;
    return wj+(sp-wj)*sprintW;
  };
  return {
    reach:s('reach'), lift:s('lift'), foot:s('foot'),
    arm:s('arm'), elbow:s('elbow'), bob:s('bob')
  };
}

// ---------------- 离线程序化 PBR 微质感贴图（零外联，内存缓存） ----------------
function makeCanvasTex(size, draw, repeatX=1, repeatY=1) {
  const c=document.createElement('canvas');
  c.width=c.height=size;
  const ctx=c.getContext('2d');
  draw(ctx,size);
  const tex=new T.CanvasTexture(c);
  tex.wrapS=tex.wrapT=T.RepeatWrapping;
  tex.repeat.set(repeatX,repeatY);
  tex.needsUpdate=true;
  return tex;
}

function buildMaterials() {
  // 1. 校服斜纹织物微凹凸贴图
  const clothBump=makeCanvasTex(128,(ctx,n)=>{
    ctx.fillStyle='#808080';ctx.fillRect(0,0,n,n);
    for(let y=0;y<n;y+=2) {
      for(let x=0;x<n;x+=2) {
        const twill=((x+y)&6)===0?162:(((x+y)&2)===0?132:110);
        const grain=Math.sin(x*1.7+y*2.3)*6;
        const v=Math.max(76,Math.min(194,Math.round(twill+grain)));
        ctx.fillStyle=`rgb(${v},${v},${v})`;
        ctx.fillRect(x,y,2,2);
      }
    }
  },8,8);

  // 2. 皮肤细腻质感贴图
  const skinBump=makeCanvasTex(128,(ctx,n)=>{
    ctx.fillStyle='#808080';ctx.fillRect(0,0,n,n);
    let seed=1337;
    const rnd=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296);
    for(let i=0;i<3200;i++) {
      const v=120+Math.round(rnd()*16);
      ctx.fillStyle=`rgb(${v},${v},${v})`;
      ctx.fillRect(Math.floor(rnd()*n),Math.floor(rnd()*n),2,2);
    }
  },4,4);

  // 3. 发丝走向条纹贴图（柔和哑光发丝质感，避免塑料高光）
  const hairBump=makeCanvasTex(128,(ctx,n)=>{
    ctx.fillStyle='#808080';ctx.fillRect(0,0,n,n);
    for(let x=0;x<n;x++) {
      const v=104+Math.round(36*(.5+.5*Math.sin(x*2.1)+.25*Math.cos(x*4.7)));
      ctx.fillStyle=`rgb(${v},${v},${v})`;
      ctx.fillRect(x,0,1,n);
    }
  },4,2);

  // 4. 双肩包细帆布纹理
  const packBump=makeCanvasTex(128,(ctx,n)=>{
    ctx.fillStyle='#808080';ctx.fillRect(0,0,n,n);
    for(let y=0;y<n;y+=4) {
      for(let x=0;x<n;x+=4) {
        const v=((x^y)&4)?148:112;
        ctx.fillStyle=`rgb(${v},${v},${v})`;
        ctx.fillRect(x,y,3,3);
      }
    }
  },5,5);

  return {
    fabric:new T.MeshStandardMaterial({
      vertexColors:true,roughness:.88,metalness:.02,bumpMap:clothBump,bumpScale:.003
    }),
    skin:new T.MeshStandardMaterial({
      vertexColors:true,roughness:.60,metalness:.01,bumpMap:skinBump,bumpScale:.0009
    }),
    hair:new T.MeshStandardMaterial({
      vertexColors:true,roughness:.64,metalness:.02,bumpMap:hairBump,bumpScale:.004
    }),
    shoeUpper:new T.MeshStandardMaterial({
      vertexColors:true,roughness:.52,metalness:.03,bumpMap:skinBump,bumpScale:.0015
    }),
    shoeRubber:new T.MeshStandardMaterial({
      vertexColors:true,roughness:.85,metalness:.02,bumpMap:packBump,bumpScale:.0022
    }),
    pack:new T.MeshStandardMaterial({
      vertexColors:true,roughness:.78,metalness:.03,bumpMap:packBump,bumpScale:.0035
    }),
    metal:new T.MeshStandardMaterial({
      vertexColors:true,roughness:.30,metalness:.72
    }),
    eye:new T.MeshStandardMaterial({
      vertexColors:true,roughness:.10,metalness:.04
    })
  };
}

// 写实成人/高中生比例角色（总高 ~1.69 m，1:7.6 头身比，光滑法线解剖放样 + 完整人体生物力学关节链）
export function visitor(options={}) {
  const remote=!!options.remote;
  // 低饱和素雅校服配色（米白外套 + 深藏青肩拼与长裤 + 灰青细镶边 + 自然肤色）
  const jacket=0xe7eaee, jacketShade=0xd7dde5, navy=0x1e324e, navyDark=0x162439, accent=0x2d6e78;
  const shirt=0xf3f5f7, pants=0x1b2636, pantsShade=0x141d2a, seamCol=0xc8d0dc;
  const skin=0xdba789, skinWarm=0xd1987a, skinShadow=0xc28669, lipCol=0xbc7f72;
  const hairBase=0x1f1c1c, hairTip=0x292524;
  const packDark=0x252b34, packPanel=0x333c48, packMesh=0x1b2028, metalCol=0x8d97a5;
  const shoeMain=0xe6e7e3, shoeTrim=0x283e5d, shoeMid=0xf0f1ed, shoeSole=0x262c34;
  const mats=buildMaterials();

  const joints=[];
  function joint(parent,x,y,z) {
    const node=new T.Group();
    node.position.set(x,y,z);
    if(parent) parent.add(node);
    node.buckets={};
    joints.push(node);
    return node;
  }

  function addGeo(parent,matKey,g,x,y,z,col,rx=0,ry=0,rz=0,shadeGrad=0) {
    // 关键：必须在 toNonIndexed() 之前变换并计算平滑顶点法线，确保球面/圆角光滑无棱面！
    g.rotateX(rx);g.rotateY(ry);g.rotateZ(rz);g.translate(x,y,z);
    g.computeVertexNormals();
    if(g.index) g=g.toNonIndexed();
    const pos=g.attributes.position, nor=g.attributes.normal;
    const base=new T.Color(col), a=new Float32Array(pos.count*3);
    for(let i=0;i<pos.count;i++) {
      const ny=nor.getY(i);
      const ao=1+shadeGrad*(ny*.45-.12);
      a[i*3]=Math.min(1,Math.max(0,base.r*ao));
      a[i*3+1]=Math.min(1,Math.max(0,base.g*ao));
      a[i*3+2]=Math.min(1,Math.max(0,base.b*ao));
    }
    g.setAttribute('color',new T.BufferAttribute(a,3));
    if(!g.attributes.uv) {
      const uv=new Float32Array(pos.count*2);
      for(let i=0;i<pos.count;i++) {
        const px=pos.getX(i), py=pos.getY(i), pz=pos.getZ(i);
        uv[i*2]=Math.atan2(px,pz)/(Math.PI*2)+.5;
        uv[i*2+1]=py*2.4;
      }
      g.setAttribute('uv',new T.BufferAttribute(uv,2));
    }
    (parent.buckets[matKey]??=[]).push(g);
  }

  // 光滑法线解剖放样网格（先基于共享索引求平滑法线，再展开合批，彻底消除多面体棱角！）
  function loft(parent,matKey,rings,segs=28,capBot=true,capTop=true) {
    const pos=[], uvs=[], cols=[], idx=[];
    const ringCount=rings.length;
    const tmpCol=new T.Color();
    for(let r=0;r<ringCount;r++) {
      const rg=rings[r];
      const y=rg.y, rx=rg.rx;
      const rzF=rg.rzF??rg.rz??rx, rzB=rg.rzB??rg.rz??rx;
      const xOff=rg.xOff||0, zOff=rg.zOff||0;
      const sq=rg.sq||0;
      const ao=rg.ao??1;
      tmpCol.set(rg.col);
      const v=r/(ringCount-1||1);
      for(let s=0;s<=segs;s++) {
        const u=s/segs;
        const ang=u*Math.PI*2;
        const cs=Math.cos(ang), sn=Math.sin(ang);
        const rz=sn<0?rzF:rzB;
        const shaped=sq?(1+sq*.16*(Math.cos(ang*4)-1)):1;
        pos.push(xOff+cs*rx*shaped, y, zOff+sn*rz*shaped);
        uvs.push(u,v*(rg.uvScale||2.2));
        const crease=1-(rg.spineGroove||0)*Math.max(0,sn)*Math.pow(Math.max(0,1-Math.abs(cs)*3.2),2);
        const f=ao*crease;
        cols.push(Math.min(1,tmpCol.r*f),Math.min(1,tmpCol.g*f),Math.min(1,tmpCol.b*f));
      }
    }
    const stride=segs+1;
    for(let r=0;r<ringCount-1;r++) {
      for(let s=0;s<segs;s++) {
        const a=r*stride+s, b=a+1, c=(r+1)*stride+s, d=c+1;
        idx.push(a,c,b, b,c,d);
      }
    }
    if(capBot) {
      const rg=rings[0], ci=pos.length/3;
      tmpCol.set(rg.col);
      const f=(rg.ao??1)*.94;
      pos.push(rg.xOff||0,rg.y,rg.zOff||0);uvs.push(.5,0);
      cols.push(tmpCol.r*f,tmpCol.g*f,tmpCol.b*f);
      for(let s=0;s<segs;s++) idx.push(ci,s,s+1);
    }
    if(capTop) {
      const rg=rings[ringCount-1], ci=pos.length/3, base=(ringCount-1)*stride;
      tmpCol.set(rg.col);
      const f=rg.ao??1;
      pos.push(rg.xOff||0,rg.y,rg.zOff||0);uvs.push(.5,1);
      cols.push(tmpCol.r*f,tmpCol.g*f,tmpCol.b*f);
      for(let s=0;s<segs;s++) idx.push(ci,base+s+1,base+s);
    }
    const g=new T.BufferGeometry();
    g.setAttribute('position',new T.Float32BufferAttribute(pos,3));
    g.setAttribute('uv',new T.Float32BufferAttribute(uvs,2));
    g.setAttribute('color',new T.Float32BufferAttribute(cols,3));
    g.setIndex(idx);
    // 先算平滑法线，再缝合 u=0 与 u=1 接缝法线，最后转非索引合批！
    g.computeVertexNormals();
    const nArr=g.attributes.normal.array;
    for(let r=0;r<ringCount;r++) {
      const i0=(r*stride)*3, i1=(r*stride+segs)*3;
      const nx=nArr[i0]+nArr[i1], ny=nArr[i0+1]+nArr[i1+1], nz=nArr[i0+2]+nArr[i1+2];
      const inv=1/(Math.hypot(nx,ny,nz)||1);
      nArr[i0]=nArr[i1]=nx*inv;
      nArr[i0+1]=nArr[i1+1]=ny*inv;
      nArr[i0+2]=nArr[i1+2]=nz*inv;
    }
    const nonIdx=g.toNonIndexed();
    (parent.buckets[matKey]??=[]).push(nonIdx);
  }

  function ellip(p,matKey,x,y,z,a,b,c,col,rx=0,ry=0,rz=0,shade=.06) {
    addGeo(p,matKey,new T.SphereGeometry(1,22,16).scale(a,b,c),x,y,z,col,rx,ry,rz,shade);
  }
  function box(p,matKey,x,y,z,a,b,c,r,col,rx=0,ry=0,rz=0,shade=.05) {
    addGeo(p,matKey,new RoundedBoxGeometry(a,b,c,3,r),x,y,z,col,rx,ry,rz,shade);
  }
  function seam(p,matKey,points,r,col,radial=8) {
    const line=new T.CatmullRomCurve3(points.map(v=>new T.Vector3(...v)));
    addGeo(p,matKey,new T.TubeGeometry(line,Math.max(10,points.length*4),r,radial,false),0,0,0,col,0,0,0,.03);
  }

  // ==================== 完整人体层次骨架（总高 ~1.69 m，作为极速首帧占位与兜底） ====================
  // y=0 脚底 -> 踝 0.072 -> 膝 0.482 -> 髋 0.912 -> 腰 0.980 -> 胸 1.125 -> 颈 1.425 -> 头 1.505 -> 头顶 1.690
  const model=new T.Group();
  const procRoot=joint(model,0,0,0);
  const hips=joint(procRoot,0,.912,0);
  const spine=joint(hips,0,.068,0);
  const chest=joint(spine,0,.145,0);
  const neck=joint(chest,0,.300,-.004);
  const head=joint(neck,0,.080,-.004);

  // ---- 1. 骨盆与臀部（自然解剖轮廓） ----
  loft(hips,'fabric',[
    {y:-.078,rx:.140,rzF:.095,rzB:.112,zOff:.006,col:pantsShade,ao:.92,sq:.14},
    {y:-.035,rx:.152,rzF:.103,rzB:.122,zOff:.007,col:pants,ao:.97,sq:.16,spineGroove:.04},
    {y:.018,rx:.150,rzF:.101,rzB:.113,zOff:.004,col:pants,ao:1.0,sq:.18},
    {y:.068,rx:.144,rzF:.098,rzB:.104,zOff:.002,col:navyDark,ao:.95,sq:.18}
  ],28,true,true);
  ellip(hips,'fabric',0,-.028,.006,.145,.074,.108,pants,0,0,0,.04);

  // ---- 2. 腰腹（spine：利落罗纹下摆 + 清晰拼色接缝） ----
  loft(spine,'fabric',[
    {y:-.022,rx:.147,rzF:.101,rzB:.107,zOff:.002,col:navy,ao:.95,sq:.20},
    {y:.022,rx:.146,rzF:.101,rzB:.105,zOff:.001,col:navy,ao:.99,sq:.20},
    {y:.025,rx:.150,rzF:.105,rzB:.108,zOff:0,col:jacketShade,ao:.97,sq:.20},
    {y:.088,rx:.152,rzF:.106,rzB:.109,zOff:-.002,col:jacket,ao:.99,sq:.20},
    {y:.156,rx:.159,rzF:.111,rzB:.111,zOff:-.003,col:jacket,ao:1.0,sq:.22}
  ],28,true,true);
  for(const s of [-1,1]) seam(spine,'fabric',[[s*.075,.046,-.101],[s*.126,.092,-.084]],.0038,navyDark,6);
  seam(spine,'fabric',[[0,-.016,-.104],[0,.072,-.108],[0,.156,-.112]],.0036,navyDark,6);

  // ---- 3. 胸廓与自然溜肩斜方肌（chest：紧邻 2mm 拼色缝，无模糊渐变，无鼓包肩甲！） ----
  loft(chest,'fabric',[
    {y:-.014,rx:.157,rzF:.110,rzB:.110,zOff:-.003,col:jacket,ao:.99,sq:.22},
    {y:.072,rx:.170,rzF:.120,rzB:.115,zOff:-.004,col:jacket,ao:1.0,sq:.24,spineGroove:.04},
    {y:.186,rx:.182,rzF:.124,rzB:.116,zOff:-.003,col:jacket,ao:1.0,sq:.26,spineGroove:.05},
    // 利落青色装饰细条（上下 2mm 紧邻圈保证缝线锐利清晰）
    {y:.189,rx:.183,rzF:.124,rzB:.116,zOff:-.003,col:accent,ao:.98,sq:.26},
    {y:.201,rx:.184,rzF:.124,rzB:.116,zOff:-.003,col:accent,ao:.98,sq:.26},
    {y:.204,rx:.184,rzF:.123,rzB:.115,zOff:-.003,col:navy,ao:.98,sq:.26},
    // 自然肩部高度 y=0.252 -> 斜方肌平缓收向领口 y=0.304（不再突兀鼓出）
    {y:.248,rx:.180,rzF:.113,rzB:.109,zOff:-.002,col:navy,ao:1.0,sq:.24},
    {y:.274,rx:.148,rzF:.096,rzB:.095,zOff:-.002,col:navy,ao:.98,sq:.20},
    {y:.296,rx:.096,rzF:.076,rzB:.078,zOff:-.003,col:navy,ao:.96,sq:.14},
    {y:.314,rx:.072,rzF:.065,rzB:.069,zOff:-.004,col:navyDark,ao:.92,sq:.08}
  ],30,true,true);

  // 运动立领与内搭白领口
  loft(chest,'fabric',[
    {y:.296,rx:.073,rzF:.067,rzB:.070,zOff:-.004,col:navy,ao:.96},
    {y:.330,rx:.068,rzF:.063,rzB:.067,zOff:-.003,col:navy,ao:1.0},
    {y:.340,rx:.062,rzF:.058,rzB:.062,zOff:-.003,col:navyDark,ao:.93}
  ],24,false,true);
  loft(chest,'fabric',[
    {y:.282,rx:.057,rzF:.060,rzB:.055,zOff:-.007,col:shirt,ao:.96},
    {y:.314,rx:.055,rzF:.057,rzB:.053,zOff:-.006,col:shirt,ao:1.0}
  ],20,false,false);
  // 拉链、金属拉头与左胸校徽
  seam(chest,'fabric',[[0,-.012,-.112],[0,.145,-.125],[0,.284,-.102]],.0036,navyDark,6);
  box(chest,'metal',0,.270,-.104,.007,.016,.005,.002,metalCol,.12,0,0,.08);
  box(chest,'fabric',.082,.152,-.122,.032,.038,.004,.002,navy,0,-.18,0,.04);
  box(chest,'fabric',.082,.152,-.124,.022,.026,.003,.001,accent,0,-.18,0,.03);
  box(chest,'metal',.082,.153,-.126,.010,.012,.002,.001,0xdcc380,0,-.18,0,.06);

  // ---- 4. 写实修长脖颈 ----
  loft(neck,'skin',[
    {y:-.018,rx:.058,rzF:.056,rzB:.056,zOff:.002,col:skinShadow,ao:.93},
    {y:.022,rx:.051,rzF:.051,rzB:.052,zOff:.001,col:skinWarm,ao:.97},
    {y:.058,rx:.049,rzF:.050,rzB:.051,zOff:0,col:skin,ao:.99},
    {y:.096,rx:.051,rzF:.053,rzB:.052,zOff:-.002,col:skin,ao:1.0}
  ],24,true,true);

  // ---- 5. 光滑解剖头部与写实克制五官（32 段光滑法线，无棱角，无卡通感） ----
  loft(head,'skin',[
    {y:-.034,rx:.022,rzF:.030,rzB:.022,zOff:-.038,col:skinShadow,ao:.92},
    {y:-.018,rx:.048,rzF:.060,rzB:.050,zOff:-.020,col:skinWarm,ao:.96},
    {y:.008,rx:.064,rzF:.076,rzB:.068,zOff:-.009,col:skin,ao:.99},
    {y:.040,rx:.072,rzF:.084,rzB:.081,zOff:-.003,col:skin,ao:1.0},
    {y:.072,rx:.074,rzF:.086,rzB:.090,zOff:.002,col:skin,ao:1.0},
    {y:.108,rx:.077,rzF:.086,rzB:.095,zOff:.006,col:skin,ao:.99},
    {y:.144,rx:.070,rzF:.078,rzB:.086,zOff:.008,col:skin,ao:.98},
    {y:.172,rx:.046,rzF:.052,rzB:.058,zOff:.008,col:skin,ao:.97}
  ],32,true,true);
  // 温和下巴弧线
  ellip(head,'skin',0,-.022,-.049,.022,.015,.020,skin,0,0,0,.04);
  // 写实秀挺鼻梁与鼻翼
  loft(head,'skin',[
    {y:.030,rx:.0095,rzF:.011,rzB:.007,zOff:-.084,col:skinWarm,ao:.97},
    {y:.044,rx:.0085,rzF:.014,rzB:.008,zOff:-.085,col:skin,ao:1.0},
    {y:.072,rx:.007,rzF:.009,rzB:.007,zOff:-.084,col:skin,ao:.99}
  ],16,true,true);
  for(const s of [-1,1]) ellip(head,'skin',s*.0088,.033,-.085,.0055,.005,.006,skinWarm,0,0,0,.03);
  // 精致自然嘴唇（细薄克制，不厚重突兀）
  seam(head,'skin',[[-.016,.009,-.080],[-.006,.0105,-.0845],[0,.0096,-.085],[.006,.0105,-.0845],[.016,.009,-.080]],.0022,lipCol,8);
  seam(head,'skin',[[-.013,.0045,-.080],[0,.0034,-.0848],[.013,.0045,-.080]],.0024,lipCol,8);

  // 自然写实眼部与立耳（距离协调、柔和上眼睑线、非夸张大眼）
  for(const s of [-1,1]) {
    // 贴合眉弓的自然平直眉
    seam(head,'hair',[[s*.012,.081,-.082],[s*.027,.085,-.081],[s*.042,.081,-.075]],.0026,hairBase,7);
    // 微凹眼窝柔影
    ellip(head,'skin',s*.026,.066,-.079,.0135,.006,.006,skinShadow,0,-s*.16,0,.02);
    // 眼球（写实小巧比例 + 温润高光）
    ellip(head,'eye',s*.026,.065,-.080,.0095,.0046,.0045,0xebeae6,0,-s*.16,0,.02);
    ellip(head,'eye',s*.026,.065,-.0832,.0046,.0043,.0022,0x241a15,0,-s*.16,0,.01);
    ellip(head,'eye',s*.026,.065,-.0845,.0022,.0022,.0010,0x090707,0,-s*.16,0,0);
    // 上睫毛线
    seam(head,'hair',[[s*.016,.066,-.081],[s*.026,.069,-.083],[s*.036,.066,-.078]],.0014,hairBase,6);
    // 贴合双耳
    ellip(head,'skin',s*.074,.056,.002,.010,.023,.014,skinWarm,0,s*.16,-s*.08,.04);
    ellip(head,'skin',s*.076,.056,.005,.006,.017,.010,skinShadow,0,s*.16,-s*.08,.03);
  }

  // 哑光自然短发（32 段光滑贴颅发冠 + 细腻斜分刘海碎发 + 利落鬓角与后颈）
  loft(head,'hair',[
    {y:.026,rx:.060,rzF:.016,rzB:.079,zOff:.024,col:hairBase,ao:.90},
    {y:.064,rx:.076,rzF:.044,rzB:.094,zOff:.016,col:hairBase,ao:.95},
    {y:.104,rx:.082,rzF:.082,rzB:.102,zOff:.008,col:hairBase,ao:1.0},
    {y:.142,rx:.081,rzF:.087,rzB:.099,zOff:.005,col:hairTip,ao:1.0},
    {y:.172,rx:.062,rzF:.068,rzB:.076,zOff:.005,col:hairTip,ao:1.01},
    {y:.186,rx:.024,rzF:.028,rzB:.032,zOff:.005,col:hairTip,ao:1.01}
  ],32,true,true);
  // 贴合额头的柔和偏分碎发（纤细自然，不粗笨）
  const strands=[
    [[-.046,.144,-.060],[-.056,.116,-.075],[-.062,.092,-.073]],
    [[-.022,.156,-.058],[-.032,.126,-.081],[-.040,.100,-.083]],
    [[-.002,.160,-.056],[-.010,.130,-.084],[-.018,.102,-.086]],
    [[.018,.158,-.056],[.016,.128,-.084],[.008,.102,-.086]],
    [[.038,.152,-.058],[.044,.124,-.080],[.042,.098,-.080]],
    [[.054,.140,-.060],[.062,.112,-.072],[.066,.088,-.068]]
  ];
  for(const pts of strands) seam(head,'hair',pts,.0105,hairTip,8);
  for(const s of [-1,1]) {
    seam(head,'hair',[[s*.073,.102,-.014],[s*.072,.072,-.011],[s*.069,.048,-.007]],.0085,hairBase,8);
    seam(head,'hair',[[s*.038,.134,.076],[s*.042,.082,.086],[s*.032,.034,.070]],.013,hairBase,8);
  }

  // ---- 6. 人体工学轻薄双肩包（紧贴肩背曲线） ----
  const pack=joint(chest,0,.118,.120);
  box(pack,'pack',0,0,.032,.256,.348,.094,.032,packDark,0,0,0,.06);
  for(const s of [-1,1]) box(pack,'pack',s*.070,0,-.015,.090,.288,.016,.008,packMesh,0,0,0,.04);
  box(pack,'pack',0,-.072,.080,.216,.142,.036,.014,packPanel,0,0,0,.05);
  box(pack,'fabric',0,.044,.078,.208,.013,.009,.003,accent,0,0,0,.03);
  box(pack,'metal',.034,.004,.099,.007,.018,.005,.002,metalCol);
  for(const s of [-1,1]) box(pack,'pack',s*.128,-.084,.032,.015,.118,.072,.007,packMesh,0,0,0,.04);
  seam(pack,'pack',[[-.042,.168,.018],[-.028,.204,.018],[.028,.204,.018],[.042,.168,.018]],.007,packPanel,8);
  // 顺着自然斜肩线贴合的背包肩带
  for(const s of [-1,1]) {
    seam(chest,'pack',[
      [s*.120,.004,.092],[s*.136,.086,-.094],[s*.138,.196,-.104],
      [s*.126,.264,-.044],[s*.104,.266,.066],[s*.084,.208,.112]
    ],.0145,packDark,8);
    box(chest,'metal',s*.135,.126,-.110,.016,.011,.007,.002,metalCol);
  }

  // ---- 7. 完整解剖四肢（平滑溜肩衔接，杜绝球形肩甲突兀！） ----
  const sides=[];
  for(const side of [-1,1]) {
    // 锁骨与肩关节降低至真实人体溜肩位（chest.y = 0.242，无缝融入深蓝肩线！）
    const clavicle=joint(chest,side*.052,.242,-.004);
    const arm=joint(clavicle,side*.120,-.006,.004);

    // 柔和三角肌过渡球（半径略收并微下沉，与肩部轮廓丝滑一体）
    ellip(arm,'fabric',-side*.006,-.008,0,.048,.049,.050,navy,0,0,0,.05);
    // 上臂放样（肩部深藏青 -> 2mm 清晰缝线 -> 米白袖身，告别模糊渐变！）
    loft(arm,'fabric',[
      {y:-.284,rx:.039,rzF:.039,rzB:.040,col:jacketShade,ao:.95},
      {y:-.198,rx:.043,rzF:.044,rzB:.044,col:jacket,ao:.99},
      {y:-.076,rx:.047,rzF:.048,rzB:.048,col:jacket,ao:1.0},
      {y:-.073,rx:.047,rzF:.048,rzB:.048,col:navy,ao:.99},
      {y:-.022,rx:.049,rzF:.050,rzB:.050,col:navy,ao:.98},
      {y:.002,rx:.046,rzF:.047,rzB:.047,col:navy,ao:.96}
    ],22,true,true);
    seam(arm,'fabric',[[side*.047,-.074,0],[side*.044,-.175,0],[side*.039,-.278,0]],.0046,navy,6);
    ellip(arm,'fabric',0,-.284,0,.040,.040,.040,jacket,0,0,0,.04);

    // 肘关节与前臂
    const elbow=joint(arm,0,-.284,0);
    loft(elbow,'fabric',[
      {y:-.250,rx:.029,rzF:.027,rzB:.027,col:navy,ao:.95},
      {y:-.222,rx:.032,rzF:.030,rzB:.030,col:navy,ao:.99},
      {y:-.219,rx:.034,rzF:.032,rzB:.032,col:jacketShade,ao:.97},
      {y:-.115,rx:.038,rzF:.038,rzB:.037,col:jacket,ao:.99},
      {y:-.030,rx:.041,rzF:.041,rzB:.040,col:jacket,ao:1.0},
      {y:0,rx:.040,rzF:.040,rzB:.040,col:jacket,ao:.98}
    ],22,true,true);

    // 腕关节 + 写实修长手掌与自然微曲五指
    const wrist=joint(elbow,0,-.254,0);
    loft(wrist,'skin',[
      {y:-.015,rx:.022,rzF:.019,rzB:.019,col:skinWarm,ao:.96},
      {y:.008,rx:.024,rzF:.020,rzB:.020,col:skinShadow,ao:.93}
    ],16,true,true);
    box(wrist,'skin',0,-.050,-.004,.020,.068,.060,.008,skin,0,0,side*.04,.05);
    seam(wrist,'skin',[[-side*.007,-.034,-.024],[-side*.014,-.058,-.038],[-side*.012,-.078,-.044]],.0074,skinWarm,7);
    const fingerZ=[-.022,-.007,.008,.021], fingerLen=[.052,.060,.054,.044];
    for(let f=0;f<4;f++) {
      const z0=fingerZ[f], fl=fingerLen[f];
      seam(wrist,'skin',[
        [0,-.080,z0],[-side*.006,-.080-fl*.55,z0-.003],[-side*.016,-.080-fl,z0-.006]
      ],f===3?.0055:.0062,skin,7);
    }

    // 大腿（股四头肌与腘绳肌自然曲线）
    const thigh=joint(hips,side*.092,-.020,0);
    ellip(thigh,'fabric',0,-.006,0,.074,.068,.078,pants,0,0,0,.04);
    loft(thigh,'fabric',[
      {y:-.410,rx:.055,rzF:.059,rzB:.057,col:pants,ao:.96},
      {y:-.310,rx:.061,rzF:.066,rzB:.062,col:pants,ao:.98},
      {y:-.175,rx:.070,rzF:.077,rzB:.074,col:pants,ao:1.0},
      {y:-.045,rx:.076,rzF:.082,rzB:.082,col:pants,ao:.99},
      {y:0,rx:.074,rzF:.078,rzB:.078,col:pantsShade,ao:.95}
    ],24,true,true);
    ellip(thigh,'fabric',0,-.410,-.004,.056,.056,.059,pants,0,0,0,.04);

    // 小腿（腓肠肌后侧自然饱满 -> 裤脚微收）
    const leg=joint(thigh,0,-.410,0);
    loft(leg,'fabric',[
      {y:-.404,rx:.043,rzF:.045,rzB:.046,col:pantsShade,ao:.93},
      {y:-.372,rx:.042,rzF:.043,rzB:.043,col:pants,ao:.97},
      {y:-.268,rx:.046,rzF:.046,rzB:.051,col:pants,ao:.99},
      {y:-.145,rx:.054,rzF:.054,rzB:.066,col:pants,ao:1.0},
      {y:-.048,rx:.056,rzF:.058,rzB:.059,col:pants,ao:.99},
      {y:0,rx:.055,rzF:.058,rzB:.056,col:pants,ao:.96}
    ],24,true,true);
    seam(thigh,'fabric',[[side*.074,-.02,0],[side*.068,-.20,0],[side*.055,-.405,0]],.005,seamCol,6);
    seam(leg,'fabric',[[side*.055,-.01,0],[side*.052,-.16,0],[side*.043,-.385,0]],.0048,seamCol,6);
    loft(leg,'fabric',[
      {y:-.420,rx:.035,rzF:.037,rzB:.037,col:0xe4e6e9,ao:.95},
      {y:-.386,rx:.037,rzF:.039,rzB:.039,col:0xe4e6e9,ao:.99}
    ],18,true,true);

    // 踝关节 + 写实低帮运动鞋 + 独立前脚掌折弯关节（toe）
    const ankle=joint(leg,0,-.410,0);
    box(ankle,'shoeRubber',0,-.060,-.016,.092,.024,.154,.010,shoeSole,0,0,0,.04);
    box(ankle,'shoeRubber',0,-.042,-.018,.094,.024,.156,.010,shoeMid,0,0,0,.04);
    box(ankle,'shoeUpper',0,-.012,-.014,.088,.048,.146,.020,shoeMain,0,0,0,.06);
    box(ankle,'shoeUpper',0,-.006,.048,.084,.042,.042,.014,shoeTrim,0,0,0,.05);
    box(ankle,'shoeUpper',0,.012,-.048,.060,.024,.046,.010,shoeMain,-.32,0,0,.04);
    for(let l=0;l<3;l++) box(ankle,'fabric',0,.008-l*.007,-.058-l*.016,.046,.005,.008,.002,shirt);

    const toe=joint(ankle,0,-.044,-.092);
    box(toe,'shoeRubber',0,-.016,-.042,.090,.024,.094,.010,shoeSole,0,0,0,.04);
    box(toe,'shoeRubber',0,.001,-.044,.092,.022,.096,.010,shoeMid,0,0,0,.04);
    ellip(toe,'shoeUpper',0,.016,-.042,.044,.023,.050,shoeMain,.08,0,0,.06);
    box(toe,'shoeUpper',0,.012,-.016,.084,.026,.042,.010,shoeTrim,0,0,0,.04);

    sides.push({side,clavicle,arm,elbow,wrist,thigh,leg,ankle,toe,floor:0});
  }

  for(const part of joints) {
    for(const [matKey,list] of Object.entries(part.buckets)) {
      if(!list.length) continue;
      const merged=mergeGeometries(list,false);
      const mesh=new T.Mesh(merged,mats[matKey]);
      mesh.castShadow=mesh.receiveShadow=true;
      part.add(mesh);
    }
    delete part.buckets;
  }

  // ==================== 极限国度风 3D 街头双翘滑板（平时隐藏，切滑板秒出） ====================
  const boardPivot=new T.Group();
  boardPivot.visible=false;
  model.add(boardPivot);

  const boardMeshRoot=new T.Group();
  boardPivot.add(boardMeshRoot);

  // 滑板砂纸表面精确双脚锚点（y = 0.081 为黑砂纸顶面，跟随板面全部俯仰/侧倾/抬头矩阵变换）
  const DECK_TOP_Y=.081;
  const frontFootAnchor=new T.Object3D();
  frontFootAnchor.position.set(0,DECK_TOP_Y,-.175);
  boardMeshRoot.add(frontFootAnchor);
  const rearFootAnchor=new T.Object3D();
  rearFootAnchor.position.set(0,DECK_TOP_Y,.165);
  boardMeshRoot.add(rearFootAnchor);

  // 1. 双翘枫木板面（黑砂纸顶面 + 潮流涂鸦底面 + 枫木板边）
  const deckMatTop=new T.MeshStandardMaterial({color:0x1b2028,roughness:.92,metalness:.04});
  const deckMatBot=new T.MeshStandardMaterial({color:0x1c7a82,roughness:.40,metalness:.08});
  const deckMatEdge=new T.MeshStandardMaterial({color:0xd8b17e,roughness:.76,metalness:.02});
  const deckMid=new T.Mesh(new RoundedBoxGeometry(.232,.014,.56,3,.005),[deckMatEdge,deckMatEdge,deckMatTop,deckMatBot,deckMatEdge,deckMatEdge]);
  deckMid.position.set(0,.074,0);
  deckMid.castShadow=deckMid.receiveShadow=true;
  boardMeshRoot.add(deckMid);

  // 板头与板尾 18° 翘起（Nose & Tail Kicks）
  const kickGeo=new RoundedBoxGeometry(.224,.013,.158,3,.005);
  for(const s of [-1,1]) {
    const kick=new T.Mesh(kickGeo,[deckMatEdge,deckMatEdge,deckMatTop,deckMatBot,deckMatEdge,deckMatEdge]);
    kick.position.set(0,.095,s*.336);
    kick.rotation.x=-s*.31;
    kick.castShadow=kick.receiveShadow=true;
    boardMeshRoot.add(kick);
  }
  const stripeA=new T.Mesh(new T.BoxGeometry(.16,.003,.46),new T.MeshStandardMaterial({color:0xe1f3a8,roughness:.36}));
  stripeA.position.set(0,.066,0);boardMeshRoot.add(stripeA);
  const stripeB=new T.Mesh(new T.BoxGeometry(.055,.0035,.48),new T.MeshStandardMaterial({color:0xe85d4a,roughness:.38}));
  stripeB.position.set(.042,.0655,0);boardMeshRoot.add(stripeB);

  // 2. 铝合金桥架（Trucks）与 4 颗高速旋转聚氨酯彩色轮
  const truckMat=new T.MeshStandardMaterial({color:0xcad2dc,roughness:.28,metalness:.82});
  const wheelMat=new T.MeshStandardMaterial({color:0xf3f6df,roughness:.46,metalness:.05});
  const hubMat=new T.MeshStandardMaterial({color:0xe85d4a,roughness:.35,metalness:.2});
  const skateWheels=[];
  for(const zPos of [-.21,.21]) {
    const base=new T.Mesh(new T.BoxGeometry(.058,.012,.075),truckMat);
    base.position.set(0,.061,zPos);boardMeshRoot.add(base);
    const hanger=new T.Mesh(new T.CylinderGeometry(.012,.012,.198,10).rotateZ(Math.PI/2),truckMat);
    hanger.position.set(0,.034,zPos);boardMeshRoot.add(hanger);
    for(const xSide of [-1,1]) {
      const wg=new T.Group();
      wg.position.set(xSide*.104,.034,zPos);
      const tire=new T.Mesh(new T.CylinderGeometry(.034,.034,.032,14).rotateZ(Math.PI/2),wheelMat);
      const hub=new T.Mesh(new T.CylinderGeometry(.014,.014,.034,10).rotateZ(Math.PI/2),hubMat);
      tire.castShadow=true;
      wg.add(tire,hub);
      boardMeshRoot.add(wg);
      skateWheels.push(wg);
    }
  }

  // 3. 漂移磨轮白烟微粒池（Powerslide 甩尾专属视觉效果）
  const puffGroup=new T.Group();
  model.add(puffGroup);
  const puffMat=new T.MeshBasicMaterial({color:0xeef4f8,transparent:true,opacity:.46,depthWrite:false});
  const puffGeo=new T.SphereGeometry(.056,8,6);
  const puffs=Array.from({length:16},()=>{
    const m=new T.Mesh(puffGeo,puffMat.clone());
    m.visible=false;
    puffGroup.add(m);
    return {m,life:0,max:.40,vx:0,vy:0,vz:0};
  });
  let puffIdx=0, puffCooldown=0, wheelSpin=0;

  // ==================== 角色光影与骨骼驱动 ====================
  // 只绘制当前蒙皮的 2.5 m 局部深度图，补足校园大范围阴影的近景精度。
  const glbRoot=new T.Scene();
  model.add(glbRoot);
  const depth=new T.DepthTexture(512,512);
  depth.compareFunction=T.LessEqualCompare;
  depth.minFilter=depth.magFilter=T.LinearFilter;
  const target=new T.WebGLRenderTarget(512,512,{depthTexture:depth});
  const depthMat=new T.MeshDepthMaterial({colorWrite:false});
  const keyCam=new T.OrthographicCamera(-1.25,1.25,1.25,-1.25,.1,5);
  // 每个角色独立的比较深度贴图、矩阵和 uniform 容器。只读校园灯光图可共享。
  const field={
    figureDepth:{value:depth},figureVP:{value:new T.Matrix4()},
    fixtureMap:{value:null},lightingMap:{value:null},
    sunDir:{value:new T.Vector3()},moonDir:{value:new T.Vector3()},
    night:{value:0},dusk:{value:0},rain:{value:0},lampGlow:{value:0}
  };
  const scalars=['night','dusk','rain','lampGlow'];
  let lighting=null,lightError=null,depthReady=false;
  function copyLight() {
    field.fixtureMap.value=lighting.fixtureMap.value;
    field.lightingMap.value=lighting.lightingMap.value;
    field.sunDir.value.copy(lighting.sunDir.value);
    field.moonDir.value.copy(lighting.moonDir.value);
    for(const k of scalars) field[k].value=lighting[k].value;
  }
  function connectLight(uniforms) {
    if(!uniforms?.fixtureMap?.value?.isData3DTexture || !uniforms.lightingMap?.value?.isTexture ||
       !uniforms.sunDir?.value?.isVector3 || !uniforms.moonDir?.value?.isVector3 ||
       !scalars.every(k=>Number.isFinite(uniforms[k]?.value))) {
      lightError='invalid-scene-light';
      return false;
    }
    const first=!lighting;
    lighting=uniforms;
    copyLight();
    // 启动时本地模型可能早于校园完成。完整接入后再启用含采样器的变体。
    if(first && activeRig) tuneCharacterMaterials(activeRig.wrap,field);
    lightError=null;
    return true;
  }
  const focus=new T.Vector3(),lightDir=new T.Vector3();
  const footprint=new T.PlaneGeometry(.32,.49).rotateX(-Math.PI/2);
  const feet=['Foot_L','Foot_R'].map(name=>{
    const m=new T.ShaderMaterial({
      uniforms:{strength:{value:0}},transparent:true,depthWrite:false,
      vertexShader:'varying vec2 p;void main(){p=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader:'varying vec2 p;uniform float strength;void main(){gl_FragColor=vec4(0.,0.,0.,strength*exp(-4.8*dot(p,p)));}'
    });
    const o=new T.Mesh(footprint,m);
    o.name='接触影_'+name;
    model.add(o);
    return o;
  });
  function updateLight(renderer,player) {
    drawPass++;
    if(!model.visible||!activeRig||!lighting)return;
    copyLight();
    model.updateMatrixWorld(true);
    const {bones,ankleH}=activeRig;
    const pivot=activeRig.mixer?_eA.setFromQuaternion(bones.Hips.quaternion,'YXZ').y:0;
    for(const [i,foot] of feet.entries()){
      foot.visible=player.grounded&&!player.skating&&!player.flying&&!player.parkour;
      if(!foot.visible)continue;
      const b=i?bones.Foot_R:bones.Foot_L;
      const w=b.getWorldPosition(foot.position);
      const ground=player.ground.height(w.x,w.z,player.y,.28,player.interactive);
      const lift=Math.max(0,w.y-ground-ankleH);
      foot.material.uniforms.strength.value=.57*Math.exp(-16*lift);
      w.y=ground+.006;
      model.worldToLocal(w);
      if(activeRig.mixer) {
        foot.rotation.y=pivot;
        w.x-=.039*Math.sin(pivot);
        w.z-=.039*Math.cos(pivot);
      } else w.z-=.043;
    }
    focus.copy(model.position);focus.y+=.9;
    if(activeRig.mixer) {
      // 自影范围随转圈、坐姿和滑板偏移。
      bones.Hips.getWorldPosition(focus);
      focus.y+=.42;
    }
    lightDir.copy(field.sunDir.value).lerp(field.moonDir.value,T.MathUtils.smoothstep(field.night.value,.44,.68)).normalize();
    keyCam.position.copy(focus).addScaledVector(lightDir,2.5);
    keyCam.lookAt(focus);
    keyCam.updateMatrixWorld();
    field.figureVP.value.multiplyMatrices(keyCam.projectionMatrix,keyCam.matrixWorldInverse);
    const old=renderer.getRenderTarget(),override=glbRoot.overrideMaterial;
    try {
      glbRoot.overrideMaterial=depthMat;
      renderer.setRenderTarget(target);
      renderer.render(glbRoot,keyCam);
      depthReady=true;
    } catch(error) {
      depthReady=false;
      lightError='depth-pass-failed';
      throw error;
    } finally {
      glbRoot.overrideMaterial=override;
      renderer.setRenderTarget(old);
    }
  }

  let activeRig=null,currentOutfitId=null,pending=null,disposed=false,lastError=null;

  // 仅统计主相机提交过的身体网格，排除名牌、道具、镜面与自影深度通道。
  let observedCamera=null,drawPass=0;
  const drawn=new WeakMap();
  function observeMesh(o) {
    if(!o.isMesh) return;
    o.onAfterRender=(_renderer,_scene,camera)=>{
      if(camera===observedCamera) drawn.set(o,drawPass);
    };
  }
  function observeCamera(camera) {
    observedCamera=camera;
    procRoot.traverse(observeMesh);
    activeRig?.wrap.traverse(observeMesh);
  }
  function diagnostics() {
    const body=activeRig?.wrap||procRoot;
    let visibleMeshes=0,submittedMeshes=0;
    if(model.visible && (!activeRig||glbRoot.visible)) body.traverseVisible(o=>{
      if(!o.isMesh) return;
      const materials=Array.isArray(o.material)?o.material:[o.material];
      if(!materials.some(m=>m?.visible && (!m.transparent||m.opacity>0))) return;
      visibleMeshes++;
      if(drawn.get(o)===drawPass) submittedMeshes++;
    });
    return {outfit:currentOutfitId,pending:pending?.id??null,rig:!!activeRig,visible:model.visible,
      visibleMeshes,submittedMeshes,depthReady,lightReady:!!lighting&&!lightError,error:lastError,lightError};
  }

  // 预分配临时向量与四元数（零每帧 GC 抖动）
  const _vA=new T.Vector3(), _vB=new T.Vector3(), _vC=new T.Vector3(), _vD=new T.Vector3();
  const _vE=new T.Vector3(), _vF=new T.Vector3(), _vG=new T.Vector3(), _vH=new T.Vector3();
  const _vI=new T.Vector3(), _vJ=new T.Vector3(), _vUp=new T.Vector3(0,1,0);
  const _qA=new T.Quaternion(), _qB=new T.Quaternion();
  const thighQ=new T.Quaternion(), shinQ=new T.Quaternion();
  const _eA=new T.Euler(0,0,0,'XYZ');
  const _mA=new T.Matrix4();
  const pelvisQ=new T.Quaternion(), pelvisPos=new T.Vector3();
  const stepAnkle=new T.Vector3(), stepPole=new T.Vector3(), soleQ=new T.Quaternion();

  // 在角色根空间（+X=右, +Y=上, -Z=前）对任意骨骼施加增量旋转，自动共轭屏蔽 Blender 导出初始轴向
  function setBoneQuatDelta(bone,deltaQ) {
    if(!bone) return;
    _qB.copy(bone.userData.restModelInvQ).multiply(deltaQ).multiply(bone.userData.restModelQ);
    bone.quaternion.copy(bone.userData.restLocalQ).multiply(_qB);
  }
  function setBoneDelta(bone,rx,ry,rz) {
    if(!bone) return;
    _eA.set(rx,ry,rz,'XYZ');
    _qA.setFromEuler(_eA);
    setBoneQuatDelta(bone,_qA);
  }

  // 根据期望朝向（downDir = 肢体向下方向, fwdDir = 膝盖/脚尖朝向）生成角色空间目标四元数
  function basisFromDownAndFwd(downDir,fwdDir,outQ) {
    const yCol=_vH.copy(downDir).negate().normalize();
    const zCol=_vI.copy(fwdDir).addScaledVector(yCol,-fwdDir.dot(yCol));
    if(zCol.lengthSq()<1e-6) zCol.set(0,0,1);
    zCol.normalize().negate(); // -Z 为前，故 +Z 为后
    const xCol=_vJ.crossVectors(yCol,zCol).normalize();
    zCol.crossVectors(xCol,yCol).normalize();
    _mA.makeBasis(xCol,yCol,zCol);
    outQ.setFromRotationMatrix(_mA);
    return outQ;
  }

  function basisFromUpAndFwd(upDir,fwdDir,outQ) {
    const yCol=_vH.copy(upDir).normalize();
    const zCol=_vI.copy(fwdDir).addScaledVector(yCol,-fwdDir.dot(yCol));
    if(zCol.lengthSq()<1e-6) zCol.set(0,0,1);
    zCol.normalize().negate();
    const xCol=_vJ.crossVectors(yCol,zCol).normalize();
    zCol.crossVectors(xCol,yCol).normalize();
    _mA.makeBasis(xCol,yCol,zCol);
    outQ.setFromRotationMatrix(_mA);
    return outQ;
  }

  function gaitHeight(g,jog,sprint) {
    const sink=(.018*jog+.034*sprint)*(1-crouchW);
    return moveW*(g.bob*(1-.5*crouchW)-sink);
  }

  // 角色空间的两条落脚线不跟随骨盆偏航、侧倾。膝盖略向外，鞋底独立滚动。
  function groundStep(g,side,ankleH,halfWidth,toeYaw) {
    const pitch=g.foot*moveW*(1-.65*crouchW);
    const rollUp=Math.max(-pitch*.14,pitch*.045);
    const lift=Math.max(0,g.lift)*moveW*(1-.35*crouchW);
    const reach=g.reach*moveW*(1-.18*crouchW);
    stepAnkle.set(side*(halfWidth+.016*(1-moveW)+.026*crouchW),ankleH+lift+rollUp,-reach);
    stepPole.set(side*(.045+.075*crouchW-.075*lift),0,-1);
    soleQ.setFromEuler(_eA.set(pitch,side*toeYaw,0,'XYZ'));
  }

  // 先向板外抬脚，再沿 +Z 向后蹬，避免后腿横穿前腿。
  function pushOff(target,phase,kick,height) {
    const out=T.MathUtils.smoothstep(kick,0,.75);
    target.x+=(.265-target.x)*out;
    target.z+=(.22-.14*Math.cos(phase)-target.z)*out;
    target.y+=(height-target.y)*out+.09*Math.sin(kick*Math.PI);
  }

  // 从髋到踝用余弦定理解出膝盖，得到角色空间的大腿、小腿朝向。
  function solveLegAxes(H,ankleTarget,poleDir,L1,L2) {
    const toTarget=_vB.subVectors(ankleTarget,H);
    const rawD=toTarget.length();
    const d=T.MathUtils.clamp(rawD,Math.abs(L1-L2)+.02,(L1+L2)*.999);
    const u=_vC.copy(toTarget).multiplyScalar(1/(rawD||1));

    const cosA=T.MathUtils.clamp((L1*L1+d*d-L2*L2)/(2*L1*d),-1,1);
    const sinA=Math.sqrt(Math.max(0,1-cosA*cosA));
    const bend=_vD.copy(poleDir).addScaledVector(u,-poleDir.dot(u));
    if(bend.lengthSq()<1e-6) bend.set(1,0,0);
    bend.normalize();

    const K=_vE.copy(H).addScaledVector(u,L1*cosA).addScaledVector(bend,L1*sinA);
    const d1=_vF.subVectors(K,H).normalize();
    const d2=_vG.copy(u).multiplyScalar(d).addScaledVector(d1,-L1).normalize();
    basisFromDownAndFwd(d1,bend,thighQ);
    basisFromDownAndFwd(d2,bend,shinQ);
  }

  function solveRigLegIK(rig,isLeft,hipsModelQ,hipsModelPos,ankleTarget,poleDir,footTargetQ) {
    const thigh=isLeft?rig.bones.Thigh_L:rig.bones.Thigh_R;
    const shin=isLeft?rig.bones.Shin_L:rig.bones.Shin_R;
    const foot=isLeft?rig.bones.Foot_L:rig.bones.Foot_R;
    const hipOff=isLeft?rig.hipOffL:rig.hipOffR;
    const H=_vA.copy(hipOff).applyQuaternion(hipsModelQ).add(hipsModelPos);
    solveLegAxes(H,ankleTarget,poleDir,isLeft?rig.L1_L:rig.L1_R,isLeft?rig.L2_L:rig.L2_R);

    // 逐层左乘父骨实际朝向的逆，消除 Hips 偏航和侧倾对摆腿平面的影响。
    thighQ.multiply(thigh.userData.downRestQ);
    shinQ.multiply(shin.userData.downRestQ);
    thigh.quaternion.copy(hipsModelQ).multiply(rig.bones.Hips.userData.restModelQ).invert().multiply(thighQ);
    shin.quaternion.copy(thighQ).invert().multiply(shinQ);
    foot.quaternion.copy(shinQ).invert().multiply(footTargetQ).multiply(foot.userData.restModelQ);
  }

  // 程序化骨架的静止骨段已沿 -Y。
  function solveProcLegIK(limb,hipsQ,hipsPos,ankleTarget,poleDir,footWorldQ) {
    const H=_vA.copy(limb.thigh.position).applyQuaternion(hipsQ).add(hipsPos);
    solveLegAxes(H,ankleTarget,poleDir,.410,.410);
    limb.thigh.quaternion.copy(hipsQ).invert().multiply(thighQ);
    limb.leg.quaternion.copy(thighQ).invert().multiply(shinQ);
    limb.ankle.quaternion.copy(shinQ).invert().multiply(footWorldQ);
    limb.toe.rotation.set(0,0,0);
  }

  function prepareRig(gltf) {
    const wrap=new T.Group();
    const root=gltf.scene;
    root.rotation.y=Math.PI; // glTF 原面朝 +Z -> 转为面朝 -Z，与校园镜头及滑板一致
    wrap.add(root);

    const bones={};
    tuneCharacterMaterials(root,lighting?field:null);
    root.traverse(obj=>{
      if(!obj.isBone) return;
      // GLTFLoader 会移除节点名中的点，从原名将 Thigh.L 等映射为动作系统的 Thigh_L。
      const name=(obj.userData.name||obj.name).replace(/\.([LR])$/, '_$1');
      bones[name]=obj;
    });

    // 两套新骨架在 Hips 上方多一层带轴向旋转的静态 Root。
    // 保持绑定姿势的世界变换，让骨盆位移继续使用原动作系统的 Y 向上坐标。
    if(bones.Root && bones.Hips.parent===bones.Root) {
      bones.Root.parent.attach(bones.Hips);
    }
    wrap.updateMatrixWorld(true);
    const wPos=b=>b.getWorldPosition(new T.Vector3());
    const wQuat=b=>b.getWorldQuaternion(new T.Quaternion());
    for(const b of Object.values(bones)) {
      const rq=wQuat(b);
      b.userData.restLocalQ=b.quaternion.clone();
      b.userData.restPos=b.position.clone();
      b.userData.restModelQ=rq.clone();
      b.userData.restModelInvQ=rq.clone().invert();
    }

    // 统一使用已映射的骨骼表。握点存于右手局部空间，随手腕一起转动。
    const middle=bones['Middle.01_R'];
    const gripOffset=middle
      ? new T.Vector3(-.024,middle.position.y*.79,0)
      : new T.Vector3(0,-.074,0).applyQuaternion(bones.Hand_R.userData.restModelInvQ);
    const fingers=[], fingersL=[];
    if(middle) {
      for(const digit of ['Index','Middle','Ring','Little']) {
        for(const [i,bend] of [.60,.57,.43].entries()) {
          const joint=bones[digit+'.0'+(i+1)+'_R'];
          if(joint) fingers.push({joint,bend});
          const jointL=bones[digit+'.0'+(i+1)+'_L'];
          if(jointL) fingersL.push({joint:jointL,bend:-bend});
        }
      }
    }
    const pHips=wPos(bones.Hips);
    const pTL=wPos(bones.Thigh_L), pSL=wPos(bones.Shin_L), pFL=wPos(bones.Foot_L);
    const pTR=wPos(bones.Thigh_R), pSR=wPos(bones.Shin_R), pFR=wPos(bones.Foot_R);
    // 静止骨段略向前后倾斜。先将实际髋膝、膝踝轴对正 -Y，再应用 IK 基底。
    const down=new T.Vector3(0,-1,0);
    for(const b of [bones.Thigh_L,bones.Thigh_R,bones.Shin_L,bones.Shin_R]) {
      const axis=wPos(b.children[0]).sub(wPos(b)).normalize();
      b.userData.downRestQ=new T.Quaternion().setFromUnitVectors(axis,down).multiply(b.userData.restModelQ);
    }
    return {
      wrap,bones,gripOffset,fingers,fingersL,
      hipsRestY:pHips.y,
      hipOffL:pTL.clone().sub(pHips),
      hipOffR:pTR.clone().sub(pHips),
      L1_L:pTL.distanceTo(pSL),
      L2_L:pSL.distanceTo(pFL),
      L1_R:pTR.distanceTo(pSR),
      L2_R:pSR.distanceTo(pFR),
      ankleH:Math.max(.082,(pFL.y+pFR.y)*.5)
    };
  }

  function prepareFrog({scene:wrap,animations}) {
    tuneCharacterMaterials(wrap,lighting?field:null);
    const bones={};
    wrap.traverse(o=>{if(o.isBone) bones[o.name]=o;});
    if(!bones.Hips||!bones.Foot_R||!bones.Foot_L||!bones.Forearm_R) throw Error('角色骨骼数据不完整');
    const mixer=new T.AnimationMixer(wrap);
    const clips=Object.fromEntries(animations.map(c=>[c.name,mixer.clipAction(c)]));
    clips.idle.play();
    clips.walk.setEffectiveWeight(0).play();
    clips.run.setEffectiveWeight(0).play();
    const gestures=[clips.wave,clips.stretch_yawn,clips.sit_swing,clips.spin_cute];
    for(const action of gestures) action.setLoop(T.LoopOnce,1).setEffectiveWeight(0);
    return {wrap,bones,ankleH:.11648,mixer,clips,gestures,gesture:null};
  }

  function poseFrog(rig,p,speed,dt,deckCenter) {
    const {wrap,mixer,clips:{idle,walk,run}}=rig;
    if(p.skating) {
      // 双足沿板长侧站，脚垫中心在根前 116 mm。板的俯仰与压弯一同传给角色。
      wrap.position.set(-.115976,0,0).applyQuaternion(boardPivot.quaternion).add(deckCenter);
      wrap.quaternion.copy(boardPivot.quaternion);
      wrap.rotateY(Math.PI/2);
    } else {
      wrap.position.set(0,p.grounded?p.y-p.viewY:0,0);
      wrap.rotation.set(0,Math.PI,0);
    }
    wrap.scale.y=p.skating?1:1-.42*crouchW;
    const pace=p.grounded&&!p.skating&&!p.parkour&&!p.flying?speed:0;
    const moving=T.MathUtils.smoothstep(pace,.03,.8);
    const fast=T.MathUtils.smoothstep(pace,1.75,3.5);
    // 两段同为左脚先落地，按实走距离推进同一相位。
    const cycles=pace/T.MathUtils.lerp(.815370,1.512439,fast);
    walk.timeScale=cycles*walk.getClip().duration;
    run.timeScale=cycles*run.getClip().duration;
    // 单次动作占用的权重在起收、切换和迈步时交还给基础步态。
    if(speed>.03||!p.grounded||p.skating||p.flying||p.parkour) rig.gesture=null;
    let base=1;
    for(const action of rig.gestures) {
      if(!action.isRunning()) continue;
      if(p.skating) {action.stop().setEffectiveWeight(0);continue;}
      const current=action===rig.gesture;
      const remaining=action.getClip().duration-action.time-dt;
      const weight=Math.max(0,Math.min(1,remaining/.16,action.weight+(current?dt:-dt)/.16));
      action.setEffectiveWeight(weight);
      if(!current&&!weight) action.stop();
      base-=weight;
    }
    idle.setEffectiveWeight(base*(1-moving));
    walk.setEffectiveWeight(base*moving*(1-fast));
    run.setEffectiveWeight(base*moving*fast);
    mixer.update(dt);
    if(rig.gesture&&!rig.gesture.isRunning()) rig.gesture=null;
  }

  function buildRig(gltf,frog) {
    const scene=instantiateScene(gltf.scene);
    try {
      let hasBody=false;
      scene.traverseVisible(o=>{ if(o.isSkinnedMesh&&o.geometry?.attributes?.position?.count) hasBody=true; });
      if(!hasBody) throw Error('角色模型缺少可用的蒙皮网格');
      const copy={scene,animations:gltf.animations};
      const rig=frog?prepareFrog(copy):prepareRig(copy);
      if(observedCamera) scene.traverse(observeMesh);
      rig.dispose=()=>{
        rig.wrap.removeFromParent();
        rig.mixer?.stopAllAction();
        rig.mixer?.uncacheRoot(rig.wrap);
        releaseInstance(scene);
      };
      return rig;
    } catch(error) {
      releaseInstance(scene);
      throw error;
    }
  }
  function cancelOutfit() {
    const old=pending;
    pending=null;
    old?.controller.abort();
  }
  const cancelled=()=>new DOMException('造型请求已取消','AbortError');
  async function setOutfit(id,{signal,onProgress}={}) {
    if(disposed || signal?.aborted) throw cancelled();
    const spec=OUTFITS.find(o=>o.id===id);
    if(!spec) throw new Error('未知造型');
    cancelOutfit();
    lastError=null;
    if(activeRig && currentOutfitId===spec.id) return spec;
    const job={id:spec.id,controller:new AbortController()};
    pending=job;
    const live=()=>pending===job&&!disposed&&!job.controller.signal.aborted;
    const abort=()=>{if(live()) cancelOutfit();};
    signal?.addEventListener('abort',abort,{once:true});
    let stage='asset',next=null;
    try {
      const gltf=await loadOutfitGLB(spec.url,{
        priority:remote?1:0,signal:job.controller.signal,
        onProgress:onProgress?(e=>{if(live()) onProgress(e);}):undefined
      });
      if(!live()) throw cancelled();
      stage='rig';
      next=buildRig(gltf,spec.id==='xiaonaiwa');
      if(!live()) throw cancelled();
      // 完整新骨架准备好后同步提交。当前帧始终保留旧身体或程序化保底。
      const previous=activeRig;
      glbRoot.add(next.wrap);
      activeRig=next;
      depthReady=false;
      currentOutfitId=spec.id;
      pending=null;
      procRoot.visible=false;
      for(const foot of feet) {
        foot.rotation.y=0;
        foot.scale.set(next.mixer?1.8:1,1,next.mixer?1.36:1);
      }
      if(!remote) try{localStorage.setItem('guigao_outfit',spec.id);}catch{}
      try{previous?.dispose();}catch{lastError='release-failed';}
      return spec;
    } catch(error) {
      if(next && next!==activeRig) next.dispose();
      if(!live()) throw cancelled();
      lastError=stage+'-failed';
      throw error;
    } finally {
      signal?.removeEventListener('abort',abort);
      if(pending===job) pending=null;
    }
  }

  function disposeRemote() {
    if(!remote||disposed) return;
    disposed=true;
    cancelOutfit();
    model.removeFromParent();
    activeRig?.dispose();
    activeRig=null;
    lighting=null;
    observedCamera=null;
    target.dispose();
    depthMat.dispose();
    // 只回收 visitor 自建的模型与贴图。挂在 model 上的名牌和雪球由联机层释放。
    const geometries=new Set(),materials=new Set([puffMat,...Object.values(mats)]),textures=new Set();
    for(const root of [procRoot,boardPivot,puffGroup,...feet]) root.traverse(o=>{
      if(o.geometry) geometries.add(o.geometry);
      if(o.material) for(const m of Array.isArray(o.material)?o.material:[o.material]) materials.add(m);
    });
    for(const g of geometries) g.dispose();
    for(const m of materials) {
      if(m.bumpMap) textures.add(m.bumpMap);
      m.dispose();
    }
    for(const t of textures) t.dispose();
  }

  let saved=options.outfit;
  if(!remote && !saved) try{saved=localStorage.getItem('guigao_outfit');}catch{}
  const initialOutfit=OUTFITS.find(o=>o.id===saved)||OUTFITS[0];
  const initialReady=setOutfit(initialOutfit.id,{onProgress:options.onProgress,signal:options.signal});
  // 等待方仍会收到原始拒绝；独立使用 visitor 时也可查询 diagnostics 并重试。
  initialReady.catch(error=>{
    if(!disposed&&!pending&&!currentOutfitId&&error?.name!=='AbortError') lastError??='initial-failed';
  });

  // ==================== 驱动高精骨骼人物的全身动画状态机 ====================
  function poseRig(rig,p,speed,time,dt,reset,boardState) {
    const B=rig.bones;
    const HIPS_Y=rig.hipsRestY;

    // 0. 滑板模式：双脚 100% 锁定黑砂纸表面（精确 3D 二骨解析 IK + 脚掌法线贴合，零穿模！）
    if(p.skating && boardState) {
      const {frontAnchor,rearAnchor,deckUp,deckFwd,boostW,driftW,manPitch,carveRoll,pushKick}=boardState;
      const mid=_vA.addVectors(frontAnchor,rearAnchor).multiplyScalar(.5);
      const maxLeg=Math.min(rig.L1_L+rig.L2_L,rig.L1_R+rig.L2_R);
      const ankleH=rig.ankleH+.005; // +5mm 鞋底安全余量，杜绝大倾角边沿穿入砂纸

      // 计算两只脚踝在 model 空间的精确目标坐标
      const frontTarget=frontAnchor.clone().addScaledVector(deckUp,ankleH);
      const rearTarget=rearAnchor.clone().addScaledVector(deckUp,ankleH);
      if(pushKick>0) pushOff(rearTarget,p.pushPhase,pushKick,ankleH);

      // 动态计算骨盆位置并严格限幅在双腿可达半径内，保持修长利落的运动滑手微曲膝姿态（22°~38°），任何抬头/压弯双脚绝不脱板或穿模
      const crouchLow=.028+.048*boostW+.092*driftW+.05*(p.landImpact||0)+(!p.grounded?.075:0);
      const desiredHipY=mid.y+ankleH+maxLeg*.945-crouchLow;
      const hipX=mid.x+carveRoll*.08;
      const hipZ=mid.z+manPitch*.05;
      const hipPos=new T.Vector3(hipX,desiredHipY,hipZ);

      // 姿态：Regular Stance 侧身站位（左脚前、右脚后，躯干朝右 +X，头自然转向正前方看路）
      const stanceYaw=-1.14+(p.pushing?Math.max(0,pushKick)*.42:0);
      const leanFwd=-.08-.14*boostW-.15*driftW+manPitch*.14;
      _eA.set(leanFwd*.28,stanceYaw,carveRoll*.38-manPitch*.15,'YXZ');
      const hipsQ=new T.Quaternion().setFromEuler(_eA);

      // 二次校验：若抬头或下蹲后某侧腿距超限，自动微调骨盆高度保贴合
      const hipL=rig.hipOffL.clone().applyQuaternion(hipsQ).add(hipPos);
      const hipR=rig.hipOffR.clone().applyQuaternion(hipsQ).add(hipPos);
      const maxReach=maxLeg*.965;
      const overL=hipL.distanceTo(frontTarget)-maxReach;
      const overR=hipR.distanceTo(rearTarget)-maxReach;
      const dropFix=Math.max(0,overL,overR);
      if(dropFix>0) hipPos.y-=dropFix*1.02;

      // 应用 Hips 位移与四元数（Hips 的父节点 root 绕 Y 转了 PI，故局部位移取 (-x, y, -z)，四元数由 setBoneQuatDelta 自动共轭）
      B.Hips.position.set(-hipPos.x,hipPos.y,-hipPos.z);
      setBoneQuatDelta(B.Hips,hipsQ);
      // 驱动上身平衡与头部看向前方
      setBoneDelta(B.Spine,leanFwd*.35,.26+.16*driftW,carveRoll*.20);
      setBoneDelta(B.Chest,leanFwd*.35,.40+.20*driftW,carveRoll*.12);
      setBoneDelta(B.Neck,-leanFwd*.35,-.32,0);
      setBoneDelta(B.Head,-leanFwd*.30,-.45,0);

      // 双臂自然打开找平衡（抬头/漂移/腾空时大幅张臂，控制自然肩关节幅度）
      const spread=.24+.28*(manPitch*2.0)+.26*driftW+(!p.grounded?.32:0)-.08*boostW;
      const balWave=Math.sin(time*5.2)*.06;
      setBoneDelta(B.UpperArm_L,.18+balWave+.18*boostW,0,-(spread+Math.abs(balWave)));
      setBoneDelta(B.Forearm_L,.32+.26*boostW+.20*driftW,0,0);
      setBoneDelta(B.Hand_L,-.05,0,0);
      setBoneDelta(B.UpperArm_R,-.16-balWave-(p.pushing&&pushKick>0?pushKick*.38:0)+.18*boostW,0,spread+Math.abs(balWave));
      setBoneDelta(B.Forearm_R,.32+.26*boostW+.20*driftW,0,0);
      setBoneDelta(B.Hand_R,-.05,0,0);

      // 膝盖极向量与脚尖方向均在 model/wrap 空间，直接传入精确 3D 二骨解析 IK
      const poleL=new T.Vector3(.92,.12,-.36).normalize();
      const poleR=new T.Vector3(.94,.12,.28).normalize();
      const frontFwd=new T.Vector3(.78,0,-.62).applyQuaternion(boardPivot.quaternion).normalize();
      const rearFwd=new T.Vector3(.96,0,.22).applyQuaternion(boardPivot.quaternion).normalize();

      solveRigLegIK(rig,true,hipsQ,hipPos,frontTarget,poleL,basisFromUpAndFwd(deckUp,frontFwd,soleQ));
      solveRigLegIK(rig,false,hipsQ,hipPos,rearTarget,poleR,basisFromUpAndFwd(deckUp,rearFwd,soleQ));
      return;
    }

    // 1. 翻越 / 攀爬
    if(p.parkour) {
      const u=p.parkour.t, bell=Math.sin(u*Math.PI);
      const isClimb=p.parkour.kind==='climb';
      B.Hips.position.set(0,HIPS_Y+(isClimb?.04*bell:-.05*bell),B.Hips.userData.restPos.z);
      setBoneDelta(B.Hips,0,isClimb?0:.18*bell,0);
      setBoneDelta(B.Spine,isClimb?(-.16*bell-.06):(-.22*bell-.06),isClimb?0:.14*bell,0);
      setBoneDelta(B.Chest,isClimb?(-.20*bell-.06):(-.24*bell-.04),isClimb?0:.14*bell,0);
      setBoneDelta(B.Neck,.16*bell,0,0);
      setBoneDelta(B.Head,.12*bell,-.12*bell,0);
      setBoneDelta(B.UpperArm_R,isClimb?(1.45*(1-u*.6)+.3):(1.05*bell+.3),0,.14);
      setBoneDelta(B.Forearm_R,.48+.52*bell,0,0);
      setBoneDelta(B.UpperArm_L,isClimb?(1.45*(1-u*.6)+.3):(-.28*bell+.12),0,-.14);
      setBoneDelta(B.Forearm_L,.48+.52*bell,0,0);
      setBoneDelta(B.Thigh_R,(isClimb?1.08:1.15)*bell+.2,0,0);
      setBoneDelta(B.Shin_R,-(isClimb?1.3:1.35)*bell-.2,0,0);
      setBoneDelta(B.Foot_R,.14,0,0);
      setBoneDelta(B.Thigh_L,(isClimb?.54:.82)*bell+.18,0,0);
      setBoneDelta(B.Shin_L,-(isClimb?.82:1.05)*bell-.2,0,0);
      setBoneDelta(B.Foot_L,.14,0,0);
      return;
    }

    // 2. 单人飞行姿态
    if(flyW>.02 && p.flying) {
      const hSpeed=Math.hypot(p.vx||0,p.vz||0);
      const forwardRatio=T.MathUtils.clamp(hSpeed/13,0,1);
      const boostRatio=T.MathUtils.smoothstep(hSpeed,13,36);
      const hoverBob=Math.sin(time*2.3)*(.035*(1-forwardRatio*.6));
      B.Hips.position.set(0,HIPS_Y+hoverBob,B.Hips.userData.restPos.z);
      setBoneDelta(B.Hips,flyPitch*.82,0,flyRoll);
      setBoneDelta(B.Spine,flyPitch*.16+.08*forwardRatio,0,flyRoll*.22);
      setBoneDelta(B.Chest,flyPitch*.10+.16*forwardRatio,0,flyRoll*.18);
      setBoneDelta(B.Neck,-flyPitch*.42,0,0);
      setBoneDelta(B.Head,-flyPitch*.38,-flyRoll*.4,0);
      setBoneDelta(B.UpperArm_L,-.08-forwardRatio*.45-boostRatio*.25,0,-.22);
      setBoneDelta(B.Forearm_L,.38-.15*boostRatio,0,0);
      setBoneDelta(B.UpperArm_R,-.08-forwardRatio*.45-boostRatio*.25,0,.22);
      setBoneDelta(B.Forearm_R,.38-.15*boostRatio,0,0);
      setBoneDelta(B.Thigh_R,.30*(1-forwardRatio)+.12*forwardRatio,0,.04);
      setBoneDelta(B.Shin_R,-.54*(1-forwardRatio)-.42*forwardRatio,0,0);
      setBoneDelta(B.Foot_R,-.26-.28*forwardRatio,0,0);
      setBoneDelta(B.Thigh_L,.08*(1-forwardRatio)-.16*forwardRatio,0,-.04);
      setBoneDelta(B.Shin_L,-.18,0,0);
      setBoneDelta(B.Foot_L,-.26-.28*forwardRatio,0,0);
      return;
    }

    // 3. 地面待机 / 步行 / 慢跑 / 冲刺 / 下蹲 / 跳跃
    const uCycle=((phase/(Math.PI*2))%1+1)%1;
    const rad=uCycle*Math.PI*2;
    const sin=Math.sin(rad), cos=Math.cos(rad);
    const impact=p.landImpact||0;
    const breath=Math.sin(time*2.1);
    const crouchDrop=.28*crouchW;
    const impactDrop=.14*impact;
    const effJog=jogW*(1-crouchW);
    const effSprint=sprintW*(1-crouchW);

    // 真实质心起伏：步行在单腿支撑中段略升，慢跑/冲刺在触地缓冲最低、蹬离腾空最高
    const rightGait=sampleGait(uCycle,effJog,effSprint);
    const baseBob=gaitHeight(rightGait,effJog,effSprint);
    const latSway=(.005*Math.sin(time*1.35)*(1-moveW)+.014*sin*moveW*(1-.45*effJog)*(1-.35*crouchW));
    B.Hips.position.set(
      -latSway,
      HIPS_Y-crouchDrop-impactDrop+baseBob+(1-moveW)*(.003*breath-.005),
      B.Hips.userData.restPos.z-.070*crouchW
    );

    // 骨盆与脊柱反向扭转（右腿前迈时骨盆右前扭 +ry，胸廓左前逆转 -ry，自然流畅！）
    const pelvisYaw=cos*moveW*(.055+.055*effJog+.055*effSprint)*(1-.4*crouchW);
    const pelvisRoll=-sin*moveW*(.032+.014*effJog)*(1-.4*crouchW)+turnBank*(.42+.24*effSprint);
    // 速度越大前倾越舒展（步行 ~2° / 慢跑 ~8° / 冲刺 ~14°），绝不僵硬笔直
    const forwardLean=-.015-.035*moveW-.105*effJog-.135*effSprint-.32*crouchW-.12*impact;
    const runPitchBob=sin*sin*moveW*(.025*effJog+.035*effSprint);
    pelvisQ.setFromEuler(_eA.set(forwardLean*.25-runPitchBob*.4,pelvisYaw,pelvisRoll,'XYZ'));
    pelvisPos.set(latSway,B.Hips.position.y,-B.Hips.position.z);
    setBoneQuatDelta(B.Hips,pelvisQ);
    setBoneDelta(B.Spine,forwardLean*.38,-pelvisYaw*.65,-pelvisRoll*.45+turnBank*.22);
    setBoneDelta(B.Chest,forwardLean*.37+.012*breath*(1-moveW),-pelvisYaw*1.12,-pelvisRoll*.35+turnBank*.12);
    const torsoPitch=forwardLean;
    // 颈部与头部自动补偿俯仰和水平晃动，跑动时视线始终稳定平视前方
    setBoneDelta(B.Neck,-torsoPitch*.48,pelvisYaw*.32,0);
    setBoneDelta(B.Head,-torsoPitch*.44+.010*Math.sin(time*1.9)*(1-moveW),pelvisYaw*.45-.028*Math.sin(time*.95)*(1-moveW),-turnBank*.18);

    for(const isLeft of [true,false]) {
      const side=isLeft?-1:1; // -1=左, +1=右
      const ua=isLeft?B.UpperArm_L:B.UpperArm_R;
      const fa=isLeft?B.Forearm_L:B.Forearm_R;
      const ha=isLeft?B.Hand_L:B.Hand_R;
      const th=isLeft?B.Thigh_L:B.Thigh_R;
      const sh=isLeft?B.Shin_L:B.Shin_R;
      const ft=isLeft?B.Foot_L:B.Foot_R;

      if(!p.grounded) {
        const rising=p.vy>1.6?1:0, falling=p.vy<-1.6?1:0;
        setBoneDelta(ua,rising?(side*.32+.24):(falling?(side*.16-.22):side*.20),0,side*(.24+.14*falling));
        setBoneDelta(fa,.56+.22*rising,0,0);
        setBoneDelta(ha,.05,0,0);
        setBoneDelta(th,rising?(side>0?.66:.14):(falling?(side*.20+.36):(side*.30+.28)),0,side*.03);
        setBoneDelta(sh,rising?(side>0?-.96:-.36):(falling?-.62:-.72),0,0);
        setBoneDelta(ft,rising?-.22:-.08,0,0);
        continue;
      }

      // 左右腿严格相差半个周期（uLeg），手臂与同侧腿严格反相
      const g=isLeft?sampleGait(uCycle+.5,effJog,effSprint):rightGait;

      // 1) 手臂自然摆动：曲肘贴近躯干、前摆微向胸前内收，绝不僵硬垂臂或外撇
      const armFwd=g.arm*moveW*(1-.35*crouchW);
      const fwdFactor=T.MathUtils.clamp((armFwd+.35)/.95,0,1);
      const idleArmOut=side*(.032+.008*breath);
      const runArmIn=-side*(.055*effJog+.095*effSprint)*fwdFactor*moveW;
      const armOut=side*(.045+.06*crouchW+.045*effJog+.055*effSprint)*(1-.45*fwdFactor);
      const uaX=armFwd+.025*(1-moveW)+.16*crouchW;
      const uaY=-side*(.06+(.14*effJog+.20*effSprint)*fwdFactor)*moveW;
      const uaZ=(1-moveW)*idleArmOut + moveW*(armOut+runArmIn);
      const faX=.10*(1-moveW) + g.elbow*moveW*(1-.25*crouchW) + .42*crouchW;
      setBoneDelta(ua,uaX,uaY,uaZ);
      setBoneDelta(fa,T.MathUtils.clamp(faX,.08,1.95),0,-side*.05*moveW*effJog);
      setBoneDelta(ha,-.06*moveW,0,-side*.04*moveW);

      // 鞋底长轴在静止网格上分别外转约 6°，以鞋底而非骨头朝向校正脚尖。
      groundStep(g,side,rig.ankleH,.112,isLeft?.11:.092);
      solveRigLegIK(rig,isLeft,pelvisQ,pelvisPos,stepAnkle,stepPole,soleQ);
    }

    // 4. NBA 2K 写实 GLB 骨骼篮球姿态（精确前臂旋前/旋后使手掌平压/包住篮球 + 上篮/暴扣专属动作！）
    const bb=p.bball;
    if(bb) {
      const dribSide=bb.handSide||1;
      const dribUA=dribSide>0?B.UpperArm_R:B.UpperArm_L;
      const dribFA=dribSide>0?B.Forearm_R:B.Forearm_L;
      const dribHA=dribSide>0?B.Hand_R:B.Hand_L;
      const offUA=dribSide>0?B.UpperArm_L:B.UpperArm_R;
      const offFA=dribSide>0?B.Forearm_L:B.Forearm_R;
      const offHA=dribSide>0?B.Hand_L:B.Hand_R;

      // 持球/投篮/上篮/扣篮时让十指自然微曲张开，贴合篮球弧面包球
      if(bb.holding || bb.charging || bb.pump || bb.dunk || bb.layup) {
        const cupScale=bb.dunk?.55:.38;
        for(const {joint,bend} of rig.fingers) {
          joint.quaternion.copy(joint.userData.restLocalQ);
          joint.rotateZ(bend*cupScale);
        }
        for(const {joint,bend} of rig.fingersL||[]) {
          joint.quaternion.copy(joint.userData.restLocalQ);
          joint.rotateZ(bend*cupScale);
        }
        rig.gripping=true;
      }

      if(bb.dunk) {
        // 战斧暴扣：单腿屈膝凌空腾跃，右手高举抓球蓄力劈扣砸筐！
        const u=T.MathUtils.clamp(bb.dunkProgress||0,0,1);
        const slam=T.MathUtils.smoothstep(u,.58,.86);
        setBoneDelta(B.Spine,-.18+.32*slam,-.12,0);
        setBoneDelta(B.Chest,-.20+.34*slam,-.24,0);
        setBoneDelta(B.UpperArm_R,2.75-1.35*slam,-.12,.14);
        setBoneDelta(B.Forearm_R,.32+.28*(1-slam),1.35,0);
        setBoneDelta(B.Hand_R,.28-1.08*slam,.18,0);
        setBoneDelta(B.UpperArm_L,.48,.22,-.62);
        setBoneDelta(B.Forearm_L,.68,-.8,0);
        setBoneDelta(B.Thigh_R,.95,-.05,.06);
        setBoneDelta(B.Shin_R,-1.35,0,0);
        setBoneDelta(B.Thigh_L,-.25,.05,-.06);
        setBoneDelta(B.Shin_L,-.55,0,0);
      } else if(bb.layup) {
        // 2K 三步飞身上篮 / 欧洲步上篮（Euro-Step / Finger Roll）
        const u=T.MathUtils.clamp(bb.layupProgress||0,0,1);
        const ext=T.MathUtils.smoothstep(u,.20,.76);
        const sway=bb.euro?Math.sin(u*Math.PI*2)*.26:0;
        setBoneDelta(B.Spine,-.10,sway*.5,sway);
        setBoneDelta(B.Chest,-.12,-.16+sway*.6,.08+sway);
        setBoneDelta(B.UpperArm_R,1.65+ext*.92,-.12,.06);
        setBoneDelta(B.Forearm_R,.92-ext*.72,-1.38,0);
        setBoneDelta(B.Hand_R,.45-ext*.58,-.12,0);
        setBoneDelta(B.UpperArm_L,.78,.28,-.36);
        setBoneDelta(B.Forearm_L,.95,-.45,0);
        setBoneDelta(B.Thigh_R,1.12,-.04,.04);
        setBoneDelta(B.Shin_R,-1.48,0,0);
        setBoneDelta(B.Thigh_L,-.18,.04,-.04);
        setBoneDelta(B.Shin_L,-.28,0,0);
      } else if(bb.charging || bb.pump) {
        // 2K 标准双手包球跳投 / 后撤步后仰跳投 / 假动作
        const u=bb.pump?Math.sin(T.MathUtils.clamp(bb.pumpU||.5,0,1)*Math.PI)*.82:T.MathUtils.clamp(bb.chargeVal*1.25,.18,1);
        const fade=bb.stepback?.26*u:0;
        setBoneDelta(B.Spine,-.06*(1-u)+fade,-.06,0);
        setBoneDelta(B.Chest,-.05*(1-u)+fade,-.10,0);
        setBoneDelta(B.UpperArm_R,.82+u*1.08,-.14,-.22);
        setBoneDelta(B.Forearm_R,1.52-u*.42,-1.45,-.12);
        setBoneDelta(B.Hand_R,-.42-.24*u,-.12,0);
        setBoneDelta(B.UpperArm_L,.80+u*1.02,.28,.30);
        setBoneDelta(B.Forearm_L,1.44-u*.38,-.22,.16);
        setBoneDelta(B.Hand_L,.08,.12,0);
        if(bb.stepback && !p.grounded) {
          setBoneDelta(B.Thigh_R,.48,0,.04);setBoneDelta(B.Shin_R,-.32,0,0);
          setBoneDelta(B.Thigh_L,.38,0,-.04);setBoneDelta(B.Shin_L,-.44,0,0);
        }
      } else if(bb.followThrough) {
        // 出手后经典 NBA 鹅颈压腕跟随手型（掌心朝下向前压腕）
        setBoneDelta(B.UpperArm_R,2.08,-.08,-.12);
        setBoneDelta(B.Forearm_R,.18,1.42,0);
        setBoneDelta(B.Hand_R,-.92,0,0);
        setBoneDelta(B.UpperArm_L,1.62,.18,.18);
        setBoneDelta(B.Forearm_L,.38,-.25,0);
        setBoneDelta(B.Hand_L,-.10,0,0);
      } else if(bb.block) {
        setBoneDelta(B.UpperArm_R,2.78,-.06,.12);
        setBoneDelta(B.Forearm_R,.10,1.35,0);
        setBoneDelta(B.UpperArm_L,2.70,.06,-.12);
        setBoneDelta(B.Forearm_L,.12,-1.35,0);
      } else if(bb.steal) {
        setBoneDelta(B.Spine,-.16,.14,0);
        setBoneDelta(B.Chest,-.16,.24,0);
        setBoneDelta(B.UpperArm_R,1.28,-.22,-.08);
        setBoneDelta(B.Forearm_R,.26,1.25,0);
        setBoneDelta(B.Hand_R,-.32,0,0);
        setBoneDelta(B.UpperArm_L,.32,.14,-.46);
        setBoneDelta(B.Forearm_L,.62,0,0);
      } else if(bb.defending) {
        B.Hips.position.y-=.11;
        setBoneDelta(B.Spine,-.14,0,0);
        setBoneDelta(B.Chest,-.12,0,0);
        setBoneDelta(B.UpperArm_R,.62,-.18,.74);
        setBoneDelta(B.Forearm_R,.68,1.15,0);
        setBoneDelta(B.Hand_R,.18,0,0);
        setBoneDelta(B.UpperArm_L,.62,.18,-.74);
        setBoneDelta(B.Forearm_L,.68,-1.15,0);
        setBoneDelta(B.Hand_L,.18,0,0);
      } else if(bb.holding) {
        // 持球运球：前臂旋前 (ry = dribSide * 1.45) 使掌心完全平平朝下盖在篮球顶部拍打！
        const w=bb.dribbleU??0;
        const press=Math.sin(w*Math.PI); // 0=贴掌迎球, 0.5=发力下压最深
        setBoneDelta(B.Spine,-.09-moveW*.04,dribSide*.06,0);
        setBoneDelta(B.Chest,-.08-moveW*.04,dribSide*.08,0);
        if(bb.moveKind==='behind') {
          // 背后运球急停回拉：重心压低、手臂绕向腰后拍球换手
          const cu=T.MathUtils.clamp(bb.moveU||0,0,1);
          const dip=Math.sin(cu*Math.PI);
          B.Hips.position.y-=.12*dip;
          setBoneDelta(B.Spine,-.18*dip,dribSide*.28*dip,0);
          setBoneDelta(B.Chest,-.16*dip,dribSide*.36*dip,0);
          setBoneDelta(offUA,-.42*dip,-dribSide*.22,-dribSide*.26);
          setBoneDelta(offFA,1.25,-dribSide*1.35,0);
          setBoneDelta(dribUA,.52,.18*dribSide,dribSide*.26);
          setBoneDelta(dribFA,1.15,dribSide*1.42,0);
        } else if(bb.moveKind==='spin') {
          // 360° 背转身过人：紧贴护球低重心高速旋转
          const cu=T.MathUtils.clamp(bb.moveU||0,0,1);
          B.Hips.position.y-=.10*Math.sin(cu*Math.PI);
          setBoneDelta(B.Spine,-.14,0,0);
          setBoneDelta(B.Chest,-.14,-dribSide*.25,0);
          setBoneDelta(dribUA,.68,-dribSide*.25,dribSide*.22);
          setBoneDelta(dribFA,1.35,dribSide*1.42,0);
          setBoneDelta(offUA,.56,dribSide*.32,-dribSide*.42);
          setBoneDelta(offFA,1.12,0,0);
        } else if(bb.moveKind==='cross') {
          // 体前大幅度变向过人（Killer Crossover）：先沉肩虚晃再猛烈横向切步
          const cu=T.MathUtils.clamp(bb.moveU||0,0,1);
          const dip=Math.sin(cu*Math.PI);
          const jab=cu<.35?-1:1;
          B.Hips.position.y-=.14*dip;
          setBoneDelta(B.Spine,-.22*dip,dribSide*jab*.24*dip,-dribSide*jab*.16*dip);
          setBoneDelta(B.Chest,-.20*dip,dribSide*jab*.32*dip,-dribSide*jab*.14*dip);
          setBoneDelta(dribUA,.72+.36*dip,-dribSide*.32,-dribSide*.18);
          setBoneDelta(dribFA,1.18-.44*dip,dribSide*1.45,0);
          setBoneDelta(dribHA,-.45*dip,0,0);
          setBoneDelta(offUA,.76+.28*dip,dribSide*.32,dribSide*.18);
          setBoneDelta(offFA,1.12-.28*dip,-dribSide*1.45,0);
          setBoneDelta(offHA,-.22*dip,0,0);
        } else {
          setBoneDelta(dribUA,.50+.24*press,-dribSide*.06,dribSide*.18);
          setBoneDelta(dribFA,1.32-.68*press,dribSide*1.45,0);
          setBoneDelta(dribHA,.18-.65*press,0,0);
          // 非运球护球手：自然微屈张掌护球
          setBoneDelta(offUA,.44+.12*moveW,dribSide*.18,-dribSide*.36);
          setBoneDelta(offFA,1.02,-dribSide*.95,0);
          setBoneDelta(offHA,.05,0,0);
        }
      }
    }
  }

  // 外部视角在本帧步态与后坐量确定后抬臂，再取实际掌心世界坐标。
  const palmWorld=new T.Vector3();
  function handGrip(pitch,recoil,wand) {
    if(!activeRig || activeRig.mixer) return;
    const {bones,gripOffset,fingers}=activeRig;
    setBoneDelta(bones.UpperArm_R,.52+T.MathUtils.clamp(pitch,-.65,1)*.52-.10*recoil,0,.16);
    setBoneDelta(bones.Forearm_R,1.04+.18*recoil,0,0);
    setBoneDelta(bones.Hand_R,0,0,0);
    palmWorld.copy(gripOffset);
    if(fingers.length) {
      if(wand) palmWorld.x+=.007;
      for(const {joint,bend} of fingers) {
        joint.quaternion.copy(joint.userData.restLocalQ);
        joint.rotateZ(bend*(wand?1.35:1));
      }
      activeRig.gripping=true;
    }
    return bones.Hand_R.localToWorld(palmWorld);
  }

  // ==================== 生物力学驱动动画状态机 ====================
  let phase=0, moveW=0, crouchW=0, jogW=0, sprintW=0, flyW=0;
  let yaw=0, turnBank=0, flyPitch=0, flyRoll=0;
  const HIPS_BASE=.912;

  return {
    model,
    OUTFITS,
    updateLight,
    connectLight,observeCamera,diagnostics,disposeRemote,
    initialOutfit,initialReady,cancelOutfit,
    get pendingOutfit(){return pending?.id??null;},
    get readyRig(){return !!activeRig;},
    get currentOutfit(){return currentOutfitId;},
    get isFrog(){return !!activeRig?.mixer;},
    get frogAction(){return activeRig?.gesture?.getClip().name;},
    handGrip,
    getHandWorld(side=1,out=new T.Vector3()) {
      model.updateMatrixWorld(true);
      if(activeRig?.mixer) {
        const bone=side>=0?activeRig.bones.Forearm_R:activeRig.bones.Forearm_L;
        if(bone) return bone.localToWorld(out.set(0,.208,0));
      }
      if(activeRig && !activeRig.mixer) {
        const bone=side>=0?activeRig.bones.Hand_R:activeRig.bones.Hand_L;
        if(bone) {
          if(side>=0) out.copy(activeRig.gripOffset);
          else out.set(0,-.074,0).applyQuaternion(bone.userData.restModelInvQ);
          return bone.localToWorld(out);
        }
      }
      const limb=side>=0?sides[1]:sides[0];
      if(limb?.wrist) return limb.wrist.localToWorld(out.set(0,-.055,0));
      return out.copy(model.position).add(new T.Vector3(0,1.0,0));
    },
    frogGrip() {
      // 奶蛙没有 Hand_R，握点取右前臂末端，不覆盖剪辑里的手臂旋转。
      return activeRig.bones.Forearm_R.localToWorld(new T.Vector3(0,.208,0));
    },
    playFrogAction(name) {
      if(!activeRig?.mixer||!activeRig.clips[name])return;
      activeRig.gesture=activeRig.clips[name].reset().setEffectiveWeight(0).play();
    },
    setOutfit,
    loadOutfitGLB,
    prepareRig(gltf){return buildRig(gltf,false);},
    pose(p,heading,speed,time,dt,reset=false) {
    // 松手或切换视角时恢复指节，持物时由 handGrip 在步态之后重新握紧。
    if(activeRig?.gripping) {
      for(const {joint} of activeRig.fingers) joint.quaternion.copy(joint.userData.restLocalQ);
      for(const {joint} of activeRig.fingersL||[]) joint.quaternion.copy(joint.userData.restLocalQ);
      activeRig.gripping=false;
    }
    model.position.set(p.x,p.viewY,p.z);
    const a=1-Math.exp(-dt*14);
    const targetHeading=p.parkour?p.parkour.heading:heading;
    const dYaw=Math.atan2(Math.sin(targetHeading-yaw),Math.cos(targetHeading-yaw));
    yaw=reset?targetHeading:yaw+dYaw*a;
    model.rotation.y=-yaw;

    const rawTurn=reset?0:T.MathUtils.clamp((dYaw/Math.max(dt,.008))*.065,-.28,.28);
    turnBank=reset?0:T.MathUtils.damp(turnBank,rawTurn*(p.flying?1.35:Math.min(1,speed/3.2)),9,dt);

    crouchW=reset?(p.crouching?1:0):T.MathUtils.damp(crouchW,p.crouching&&!p.flying?1:0,12,dt);
    const jogTarget=T.MathUtils.smoothstep(speed,2.05,3.45);
    const fast=T.MathUtils.smoothstep(speed,4.55,7.1);
    jogW=reset?jogTarget:T.MathUtils.damp(jogW,p.flying?0:jogTarget,10,dt);
    sprintW=reset?fast:T.MathUtils.damp(sprintW,p.flying?0:fast,9,dt);
    flyW=reset?(p.flying?1:0):T.MathUtils.damp(flyW,p.flying?1:0,10,dt);
    boardPivot.visible=!!p.skating;
    for(const pf of puffs) {
      if(pf.life>0) {
        pf.life-=dt;
        if(pf.life<=0) {pf.m.visible=false;continue;}
        const u=1-pf.life/pf.max;
        pf.m.position.x+=pf.vx*dt;pf.m.position.y+=pf.vy*dt;pf.m.position.z+=pf.vz*dt;
        const sc=.7+u*2.4;
        pf.m.scale.set(sc,sc*.62,sc);
        pf.m.material.opacity=.44*(1-u)*(1-u);
      }
    }

    // 0. 极限国度风滑板动作（精确二骨 IK 锁死黑砂纸表面：抬头/漂移/压弯/豚跳全程零穿模！）
    if(p.skating) {
      const boardYaw=(p.skateHeading||yaw)+(p.driftAngle||0)+(p.spinYaw||0);
      model.rotation.y=-boardYaw;
      const spd=Math.hypot(p.vx||0,p.vz||0);
      const boostW=p.sprinting?1:0;
      const driftW=p.drifting?1:0;
      const manPitch=p.manualPitch||0;
      const olliePitch=p.grounded?0:T.MathUtils.clamp((p.vy||0)*.075,-.22,.42)+(p.olliePop||0)*.26;
      const totalBoardPitch=(p.slopePitch||0)+manPitch+olliePitch;
      const carveRoll=-T.MathUtils.clamp((p.skateSteer||0)*(.22+spd*.012)+driftW*(p.driftSide||1)*.18,-.36,.36);

      // 绕后桥轴心抬头（抬头时后轮稳稳贴地，板头高高昂起！）
      boardPivot.position.set(0,0,.21);
      boardMeshRoot.position.set(0,0,-.21);
      // 扩宽板面容纳圆脚垫，按两脚间距定位。只改变当前滑板，不影响第一人称的原人物副本。
      const frog=!!activeRig?.mixer;
      boardMeshRoot.scale.set(frog?1.65:1,1,frog?1.32:1);
      frontFootAnchor.position.z=frog?-.2093/boardMeshRoot.scale.z:-.175;
      rearFootAnchor.position.z=frog?.2093/boardMeshRoot.scale.z:.165;
      boardPivot.rotation.set(totalBoardPitch,0,carveRoll);
      boardPivot.updateMatrix();
      boardMeshRoot.updateMatrix();
      const boardM=_mA.multiplyMatrices(boardPivot.matrix,boardMeshRoot.matrix);
      const frontAnchor=frontFootAnchor.position.clone().applyMatrix4(boardM);
      const rearAnchor=rearFootAnchor.position.clone().applyMatrix4(boardM);
      const deckUp=new T.Vector3(0,1,0).applyQuaternion(boardPivot.quaternion).normalize();
      const deckFwd=new T.Vector3(0,0,-1).applyQuaternion(boardPivot.quaternion).normalize();

      wheelSpin+=spd*dt/0.034;
      for(const w of skateWheels) w.rotation.x=-wheelSpin;

      if(p.drifting && spd>4.0) {
        puffCooldown-=dt;
        if(puffCooldown<=0) {
          puffCooldown=.026;
          const pf=puffs[puffIdx++%puffs.length];
          pf.life=pf.max=.34+Math.random()*.14;
          pf.m.visible=true;
          pf.m.position.set((Math.random()-.5)*.18,.045,.20+(Math.random()-.5)*.12);
          pf.vx=-(p.driftSide||1)*(.5+Math.random()*.5);
          pf.vy=.42+Math.random()*.32;
          pf.vz=.85+Math.random()*.6;
          pf.m.scale.setScalar(.75);
          pf.m.material.opacity=.46;
        }
      }

      const pushKick=p.pushing?Math.sin(p.pushPhase):0;
      if(frog) return poseFrog(activeRig,p,0,dt,_vA.addVectors(frontAnchor,rearAnchor).multiplyScalar(.5));
      if(activeRig) {
        poseRig(activeRig,p,speed,time,dt,reset,{frontAnchor,rearAnchor,deckUp,deckFwd,boostW,driftW,manPitch,carveRoll,pushKick});
        return;
      }

      // 兜底程序化人物同步使用精确 3D 二骨解析 IK 贴合板面
      const mid=_vA.addVectors(frontAnchor,rearAnchor).multiplyScalar(.5);
      const ankleH=.077;
      const frontTarget=frontAnchor.clone().addScaledVector(deckUp,ankleH);
      const rearTarget=rearAnchor.clone().addScaledVector(deckUp,ankleH);
      if(pushKick>0) pushOff(rearTarget,p.pushPhase,pushKick,ankleH);

      const crouchLow=.08+.095*boostW+.145*driftW+.08*(p.landImpact||0)+(!p.grounded?.11:0);
      const hipPos=new T.Vector3(mid.x+carveRoll*.09,mid.y+ankleH+.73-crouchLow,mid.z+manPitch*.06);
      const stanceYaw=-1.12+(p.pushing?Math.max(0,pushKick)*.42:0);
      const leanFwd=-.12-.20*boostW-.20*driftW+manPitch*.20;
      _eA.set(leanFwd*.30,stanceYaw,carveRoll*.45-manPitch*.18,'YXZ');
      const hipsQ=new T.Quaternion().setFromEuler(_eA);

      // 保证两腿可达不脱板
      const maxReach=.82*.965;
      const hL=new T.Vector3(-.092,-.020,0).applyQuaternion(hipsQ).add(hipPos);
      const hR=new T.Vector3(.092,-.020,0).applyQuaternion(hipsQ).add(hipPos);
      const dropFix=Math.max(0,hL.distanceTo(frontTarget)-maxReach,hR.distanceTo(rearTarget)-maxReach);
      if(dropFix>0) hipPos.y-=dropFix*1.02;

      hips.position.copy(hipPos);
      hips.quaternion.copy(hipsQ);
      spine.rotation.set(leanFwd*.35,.26+.16*driftW,carveRoll*.24);
      chest.rotation.set(leanFwd*.35,.40+.20*driftW,carveRoll*.16);
      neck.rotation.set(-leanFwd*.35,-.32,0);
      head.rotation.set(-leanFwd*.30,-.45,0);
      pack.position.y=.118+.005*Math.sin(time*4);

      const balWave=Math.sin(time*5.2)*.08;
      const poleL=new T.Vector3(.92,.12,-.36).normalize();
      const poleR=new T.Vector3(.94,.12,.28).normalize();
      const frontFwd=new T.Vector3(.78,0,-.62).applyQuaternion(boardPivot.quaternion).normalize();
      const rearFwd=new T.Vector3(.96,0,.22).applyQuaternion(boardPivot.quaternion).normalize();

      for(const limb of sides) {
        const {side,clavicle,arm,elbow,wrist}=limb;
        const isFront=side<0;
        const spread=.32+.30*(manPitch*2.2)+.34*driftW+(!p.grounded?.38:0)-.16*boostW;
        clavicle.rotation.set(0,0,side*(.06+spread*.16));
        arm.rotation.set((isFront?.22:-.18)+balWave*side+(p.pushing&&!isFront?-pushKick*.45:0)+boostW*.28,0,side*(spread+Math.abs(balWave)));
        elbow.rotation.set(.42+.32*boostW+.24*driftW,0,0);
        wrist.rotation.set(-.08,0,0);
        basisFromUpAndFwd(deckUp,isFront?frontFwd:rearFwd,soleQ);
        solveProcLegIK(limb,hipsQ,hipPos,isFront?frontTarget:rearTarget,isFront?poleL:poleR,soleQ);
      }
      return;
    }

    if(activeRig?.mixer) return poseFrog(activeRig,p,speed,dt);

    // 步态相位推进（真实步幅配比：步行 1.32m / 慢跑 2.25m / 冲刺 3.35m，拒绝鬼畜倒腾腿）
    const fullStride=crouchW>.5?1.15:(1.32+.93*jogW+1.10*sprintW);
    phase+=dt*speed*(Math.PI*2)/fullStride;
    moveW+=((p.grounded?Math.min(1,speed/.85):0)-moveW)*a;
    if(flyW>.02 && p.flying) {
      const hSpeed=Math.hypot(p.vx||0,p.vz||0), vSpeed=p.vy||0;
      const forwardRatio=T.MathUtils.clamp(hSpeed/13,0,1);
      const boostRatio=T.MathUtils.smoothstep(hSpeed,13,36);
      const targetPitch=-(.14+forwardRatio*.54+boostRatio*.30)+T.MathUtils.clamp(vSpeed*.008,-.10,.12);
      flyPitch=reset?targetPitch:T.MathUtils.damp(flyPitch,targetPitch,7.5,dt);
      flyRoll=reset?0:T.MathUtils.damp(flyRoll,-turnBank*1.25,8,dt);
    }

    if(activeRig) {
      poseRig(activeRig,p,speed,time,dt,reset,null);
      return;
    }

    // 1. 翻越 / 攀爬专属全身协调动作
    if(p.parkour) {
      const u=p.parkour.t, bell=Math.sin(u*Math.PI);
      const isClimb=p.parkour.kind==='climb';
      hips.position.set(0,HIPS_BASE+(isClimb?.04*bell:-.05*bell),0);
      hips.rotation.set(0,isClimb?0:.18*bell,0);
      spine.rotation.set(isClimb?(-.16*bell-.06):(-.22*bell-.06),isClimb?0:.14*bell,0);
      chest.rotation.set(isClimb?(-.20*bell-.06):(-.24*bell-.04),isClimb?0:.14*bell,0);
      neck.rotation.set(-(spine.rotation.x+chest.rotation.x)*.45,0,0);
      head.rotation.set(-(spine.rotation.x+chest.rotation.x)*.35,-(spine.rotation.y+chest.rotation.y)*.5,0);
      pack.position.y=.118;
      for(const {side,clavicle,arm,elbow,wrist,thigh,leg,ankle,toe} of sides) {
        clavicle.rotation.set(0,0,side*(isClimb?.14*bell:.06*bell));
        if(isClimb) {
          arm.rotation.set(1.75*(1-u*.68)+.32,0,side*.15);
          elbow.rotation.set(.52+.68*bell,0,0);
          wrist.rotation.set(-.22*bell,0,0);
          thigh.rotation.set((side>0?1.18:.56)*bell+.24,-side*.04,0);
          leg.rotation.set(-(side>0?1.40:.88)*bell-.22,0,0);
          ankle.rotation.set(.18,0,0);
          toe.rotation.set(.12,0,0);
        } else {
          arm.rotation.set(side>0?(1.15*bell+.34):(-.30*bell+.12),0,side*(.10+.14*bell));
          elbow.rotation.set(side>0?(.26+.34*bell):.66,0,0);
          wrist.rotation.set(side>0?-.32*bell:0,0,0);
          thigh.rotation.set((side>0?1.24:.86)*bell+.20,-side*.04,0);
          leg.rotation.set(-(side>0?1.42:1.12)*bell-.24,0,0);
          ankle.rotation.set(-.16,0,0);
          toe.rotation.set(.10,0,0);
        }
      }
      return;
    }

    // 2. 单人飞行姿态（悬停舒展微曲 <-> 前飞优雅流线前倾与压弯）
    if(flyW>.02 && p.flying) {
      const hSpeed=Math.hypot(p.vx||0,p.vz||0);
      const vSpeed=p.vy||0;
      const forwardRatio=T.MathUtils.clamp(hSpeed/13,0,1);
      const boostRatio=T.MathUtils.smoothstep(hSpeed,13,36);
      // 无论是否同时爬升，前飞始终保持优雅前倾流线感（约 30°~52°）
      const targetPitch=-(.14+forwardRatio*.54+boostRatio*.30)+T.MathUtils.clamp(vSpeed*.008,-.10,.12);
      flyPitch=reset?targetPitch:T.MathUtils.damp(flyPitch,targetPitch,7.5,dt);
      flyRoll=reset?0:T.MathUtils.damp(flyRoll,-turnBank*1.25,8,dt);

      const hoverBob=Math.sin(time*2.3)*(.036*(1-forwardRatio*.6));
      hips.position.set(0,HIPS_BASE+hoverBob,0);
      hips.rotation.set(flyPitch*.82,0,flyRoll);
      spine.rotation.set(flyPitch*.16+.08*forwardRatio,0,flyRoll*.25);
      chest.rotation.set(flyPitch*.10+.18*forwardRatio+.08*boostRatio,0,flyRoll*.2);
      const totalTilt=hips.rotation.x+spine.rotation.x+chest.rotation.x;
      neck.rotation.set(-totalTilt*.46,0,0);
      head.rotation.set(-totalTilt*.44,-flyRoll*.45,0);
      pack.position.y=.118+.004*Math.sin(time*2.3);

      for(const {side,clavicle,arm,elbow,wrist,thigh,leg,ankle,toe} of sides) {
        const isRight=side>0;
        clavicle.rotation.set(0,-forwardRatio*.08,side*(.05-.06*forwardRatio));
        arm.rotation.set(
          -.08-forwardRatio*.48-boostRatio*.28+.04*Math.sin(time*2.3+side),
          0,
          side*(.26-.08*boostRatio+.05*Math.sin(time*2.1))
        );
        elbow.rotation.set(.44-.18*boostRatio,0,0);
        wrist.rotation.set(.10*forwardRatio,0,0);

        // 错落有致的飞行腿姿（右腿微曲、左腿舒展后掠），极具真实凌空动感
        const kneeBend=isRight?(.58*(1-forwardRatio)+.46*forwardRatio):(.20*(1-forwardRatio)+.16*forwardRatio);
        thigh.rotation.set(
          (isRight?.34:.08)*(1-forwardRatio)+(isRight?.14:-.18-.10*boostRatio)*forwardRatio+.025*Math.sin(time*2.3+side),
          -side*.05,
          side*(.05*(1-forwardRatio)+.02)
        );
        leg.rotation.set(-kneeBend,0,0);
        ankle.rotation.set(-.28-.32*forwardRatio,0,0);
        toe.rotation.set(.08*forwardRatio,0,0);
      }
      return;
    }

    // 3. 地面步行 / 慢跑 / 无限冲刺 / 下蹲潜行 / 跳跃落地缓冲
    const sin=Math.sin(phase), cos=Math.cos(phase);
    const impact=p.landImpact||0;
    const breath=Math.sin(time*2.1);
    const crouchDrop=.30*crouchW;
    const impactDrop=.16*impact;

    const effJog=jogW*(1-crouchW),effSprint=sprintW*(1-crouchW);
    const uCycle=phase/(2*Math.PI);
    const rightGait=sampleGait(uCycle,effJog,effSprint);
    const walkBounce=gaitHeight(rightGait,effJog,effSprint);
    hips.position.y=HIPS_BASE-crouchDrop-impactDrop+walkBounce+(1-moveW)*(.003*breath);
    hips.position.x=.007*Math.sin(time*1.35)*(1-moveW)+.014*sin*moveW*(1-.35*crouchW);
    hips.position.z=.07*crouchW;

    const pelvisYaw=cos*moveW*(.055+.055*effJog+.055*effSprint)*(1-.4*crouchW);
    const pelvisRoll=-sin*moveW*(.032+.014*effJog)*(1-.4*crouchW)+turnBank*(.42+.24*effSprint);
    const forwardLean=-.015-.045*moveW-.175*sprintW-.34*crouchW-.14*impact;
    hips.rotation.set(forwardLean*.22,pelvisYaw,pelvisRoll);

    spine.rotation.set(forwardLean*.40,-pelvisYaw*.65,-pelvisRoll*.45+turnBank*.22);
    chest.rotation.set(forwardLean*.44+.012*breath*(1-moveW),-pelvisYaw*.92+sin*moveW*(.065+.05*sprintW),-pelvisRoll*.35);

    const torsoPitch=hips.rotation.x+spine.rotation.x+chest.rotation.x;
    const torsoYaw=hips.rotation.y+spine.rotation.y+chest.rotation.y;
    neck.rotation.set(-torsoPitch*.44,-torsoYaw*.38,-pelvisRoll*.2);
    head.rotation.set(-torsoPitch*.40+.014*Math.sin(time*1.9),-torsoYaw*.48+.035*Math.sin(time*.95)*(1-moveW),0);
    pack.position.y=.118+Math.sin(phase*2)*moveW*.007+.0018*breath;

    const fx=Math.sin(yaw), fz=-Math.cos(yaw);

    for(const limb of sides) {
      const {side,clavicle,arm,elbow,wrist,thigh,leg,ankle,toe}=limb;
      const g=side<0?sampleGait(uCycle+.5,effJog,effSprint):rightGait;
      const armSwing=g.arm*moveW;
      clavicle.rotation.set(
        .015*breath*(1-moveW),
        armSwing*(.055+.045*sprintW),
        side*(.014*breath*(1-moveW)+.025*crouchW)
      );
      arm.rotation.set(
        armSwing*(1-.35*crouchW)+.04+.10*sprintW+.24*crouchW,
        side*(.04-.06*sprintW),
        side*(.045+.010*breath+.10*crouchW+.035*sprintW)
      );
      elbow.rotation.set(.16*(1-moveW)+g.elbow*moveW+.42*crouchW,0,0);
      wrist.rotation.set(-.06-.08*Math.max(0,armSwing),0,-side*.04);

      if(!p.grounded) {
        const rising=p.vy>1.6?1:0;
        const falling=p.vy<-1.6?1:0;
        clavicle.rotation.set(0,0,side*(.09+.05*falling));
        arm.rotation.set(rising?(side*.36+.26):(falling?(side*.20-.24):side*.26),0,side*(.32+.20*falling));
        elbow.rotation.set(.56+.18*rising,0,0);
        wrist.rotation.set(.08,0,0);
        thigh.rotation.set(
          rising?(side>0?.72:.18):(falling?(side*.26+.44):(side*.38+.36)),
          -side*.05,side*.04
        );
        leg.rotation.set(rising?(side>0?-.98:-.36):(falling?-.64:-.76),0,0);
        ankle.rotation.set(rising?-.24:-.10,0,0);
        toe.rotation.set(.10,0,0);
        continue;
      }

      groundStep(g,side,.072,.092,0);
      const footX=p.x-fx*stepAnkle.z-fz*stepAnkle.x;
      const footZ=p.z-fz*stepAnkle.z+fx*stepAnkle.x;
      const rawGround=p.ground.height(footX,footZ,p.y,.35,p.interactive)-p.y;
      const clampedG=T.MathUtils.clamp(rawGround,-.20,.20);
      limb.floor=reset?clampedG:T.MathUtils.damp(limb.floor,clampedG,30,dt);

      stepAnkle.y+=limb.floor;
      solveProcLegIK(limb,hips.quaternion,hips.position,stepAnkle,stepPole,soleQ);
      toe.rotation.x=Math.max(0,-g.foot)*moveW*.55;
    }

    // 4. NBA 2K 篮球姿态叠加（运球、变向、跳投蓄力、出手压腕跟随、暴扣、防守滑步、抢断、盖帽）
    const bb=p.bball;
    if(bb) {
      const rightArm=sides[1], leftArm=sides[0];
      const dribSide=bb.handSide||1;
      const dribLimb=dribSide>0?rightArm:leftArm;
      const offLimb=dribSide>0?leftArm:rightArm;
      if(bb.dunk) {
        hips.rotation.x-=.18;
        chest.rotation.x-=.14;
        rightArm.arm.rotation.set(2.55,-.12,.22);
        rightArm.elbow.rotation.set(.18,0,0);
        rightArm.wrist.rotation.set(-.35,0,0);
        leftArm.arm.rotation.set(.45,.18,-.58);
        leftArm.elbow.rotation.set(.62,0,0);
      } else if(bb.charging || bb.pump) {
        const u=bb.pump?.82:T.MathUtils.clamp(bb.chargeVal*1.25,.25,1);
        hips.position.y-=.06*(1-u);
        chest.rotation.x-=.08*u;
        rightArm.arm.rotation.set(1.35+u*1.02,-.18,.12);
        rightArm.elbow.rotation.set(1.55-u*.45,0,0);
        rightArm.wrist.rotation.set(.52*u,0,0);
        leftArm.arm.rotation.set(1.30+u*.92,.26,-.14);
        leftArm.elbow.rotation.set(1.38-u*.38,0,0);
        leftArm.wrist.rotation.set(.25*u,0,0);
      } else if(bb.followThrough) {
        rightArm.arm.rotation.set(2.15,-.10,.08);
        rightArm.elbow.rotation.set(.14,0,0);
        rightArm.wrist.rotation.set(-.72,0,0);
        leftArm.arm.rotation.set(1.75,.18,-.16);
        leftArm.elbow.rotation.set(.32,0,0);
      } else if(bb.block) {
        rightArm.arm.rotation.set(2.75,-.06,.16);
        rightArm.elbow.rotation.set(.10,0,0);
        leftArm.arm.rotation.set(2.68,.06,-.16);
        leftArm.elbow.rotation.set(.12,0,0);
      } else if(bb.steal) {
        chest.rotation.x-=.18;
        chest.rotation.y+=.22;
        rightArm.arm.rotation.set(1.32,-.28,.18);
        rightArm.elbow.rotation.set(.22,0,0);
        leftArm.arm.rotation.set(.35,.16,-.42);
        leftArm.elbow.rotation.set(.55,0,0);
      } else if(bb.defending) {
        // 2K 招牌 Intense-D 压低重心张臂滑步防守
        hips.position.y-=.14;
        hips.rotation.x-=.14;
        chest.rotation.x-=.10;
        for(const limb of sides) {
          limb.arm.rotation.set(.68,-limb.side*.22,limb.side*.82);
          limb.elbow.rotation.set(.74,0,0);
          limb.wrist.rotation.set(.15,0,0);
        }
      } else if(bb.holding) {
        const push=Math.abs(Math.sin(bb.dribblePhase||0));
        hips.position.y-=.06;
        chest.rotation.x-=.08;
        if(bb.cross) {
          dribLimb.arm.rotation.set(.95,-dribSide*.38,dribSide*.22);
          dribLimb.elbow.rotation.set(1.12,0,0);
          offLimb.arm.rotation.set(.85,dribSide*.28,-dribSide*.34);
          offLimb.elbow.rotation.set(.95,0,0);
        } else {
          dribLimb.arm.rotation.set(.55+.42*(1-push),-dribSide*.12,dribSide*.28);
          dribLimb.elbow.rotation.set(.62+.65*push,0,0);
          dribLimb.wrist.rotation.set(-.35*(1-push),0,0);
          offLimb.arm.rotation.set(.62,dribSide*.24,-dribSide*.42);
          offLimb.elbow.rotation.set(.92,0,0);
        }
      }
    }
  }};
}
