import {icon} from './icons.js';

const $=s=>document.querySelector(s);
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
// 下标仅用于和 tour.js 交换落点。地图与检索均按地名关联，允许调用方追加梯口。
const sections=[
  ['中轴','校门与广场',/^(南门|中轴|旗台|东门)/],
  ['中轴','汇德楼与小卖部',/^(汇德楼(?!北观景廊)|小卖部)/],
  ['教学','启德楼',/^启德楼/],['教学','明德楼',/^明德楼/],['教学','立德楼',/^立德楼/],
  ['教学','弘德楼',/^弘德楼/],
  ['龙湖','龙湖与三桥',/^(龙湖|北支桥|大将亭|二桥南亲水台|西岸|汇德楼北观景廊|荷花|临湖)/],
  ['运动','体育馆与田径场',/田径场|体育馆|综合球馆|游泳馆|舞台|两馆|LED上方/],
  ['运动','球场',/球场/],
  ['生活','东苑食堂',/^东苑/],['生活','南苑食堂',/^南苑/],['生活','北苑食堂',/^北苑/],
  ['生活','培训楼',/^培训楼/],
  ['生活','四德园宿舍',/^[尚坤厚乾]德园/],['生活','生活配套',/.*/]
];
const aliases=[
  [/中轴题名石/,'校名石 南门题名石'],[/南门石球路肩/,'石球 路肩 南门内路'],
  [/汇德楼前/,'汇德楼大台阶 24级'],[/坡道/,'弧坡'],
  [/小卖部/,'汇德楼西侧 商店 红砖广场'],[/汇德楼北观景廊/,'半圆廊架 金色倒影'],
  [/荷花/,'荷花坪 高台 亭坪'],[/弘德楼/,'多功能厅 报告厅'],[/弘德楼报告厅$/,'正门 四塔'],
  [/^[启明立]德楼/,'教学楼'],[/教室/,'样板教室 课堂 空教室'],[/卫生间/,'厕所 洗手间 红旗侧'],
  [/跨楼连廊/,'教学楼连廊 天桥 开放露台'],[/寝室/,'样板宿舍 1栋202'],[/双厕镜台/,'寝室厕所 洗漱台 镜子'],
  [/就餐/,'食堂 餐厅 打菜台 堂口 打饭 档口 取餐'],[/沿街铺面/,'普通铺面 店面 商铺'],
  [/东侧洗手台/,'洗手槽 水池 水龙头'],[/西侧玻璃墙/,'西面 玻璃门 露台'],[/西门露台|二层西门/,'东苑露台 露台绕南梯'],
  [/培训楼/,'五层角塔 跨院连廊 研修'],[/梯.*入口|大楼梯|西梯$|双梯/,'楼梯'],
  [/综合球馆|游泳馆|两馆室内通道|LED上方/,'体育馆 南北馆通道 屏上通道'],
  [/舞台|体育馆主席台/,'表演舞台 大舞台'],[/田径场/,'400米 跑道 足球场'],
  [/露天球场/,'露天篮球场 篮球场'],[/排球场/,'围网球场'],[/观景点/,'观景台'],
  [/尚德园南步行广场/,'尚德园空地 无马路 羽毛球场']
];

function floorOf(name) {
  if(/二层|二楼|2层|样板寝室|双厕镜台|西门露台/.test(name))return 2;
  if(/教室|外廊|跨楼连廊|连桥|门厅|卫生间/.test(name))return Number(name.match(/(\d)(?:\d\d教室|层)/)?.[1])||0;
  if(/一楼|大楼梯|架空层|中翼踏步|中翼小坡|梯入口|就餐大厅|报告厅中道|小卖部|西梯$/.test(name))return 1;
  return 0;
}
function locationName(name) {
  if(name==='南门')return '南门广场';
  return name==='东苑西门露台'?'东苑西门外廊':name;
}
function displayName(name) {
  if(name==='弘德楼报告厅')return '弘德楼报告厅正门';
  if(name==='田径场')return '400 米田径场';
  const floor=floorOf(name);
  return (floor&&!/二层|\d层/.test(name)?floor+'层 · ':'')+locationName(name);
}
function normalize(s) {
  return s.normalize('NFKC').toLowerCase().replace(/[\s·]/g,'')
    .replace(/([一二三四五六首])(?=[楼层])/g,m=>m==='首'?'1':String('一二三四五六'.indexOf(m)+1))
    .replace(/([1-6])[楼f]/g,'$1层').replace(/寝室/g,'宿舍');
}
function catalog(spots) {
  const groups=sections.map(([group,title,test])=>({group,title,test,items:[]}));
  spots.forEach(({name},i)=>{
    const section=groups.find(s=>s.test.test(name));
    const title=displayName(name),floor=floorOf(name);
    const tags=[section.group,section.title.includes('与')?'':section.title,name,title,
      ...aliases.filter(([re])=>re.test(name)).map(([,tag])=>tag)];
    section.items.push({i,title,floor,key:normalize(name),tags:normalize(tags.join('|'))});
  });
  return groups;
}
function search(groups,group,val) {
  const result=[];
  for(const section of groups) {
    if(group!=='全部'&&section.group!==group)continue;
    for(const item of section.items) {
      if(matches(item.tags,val))result.push({...item,section});
    }
  }
  if(val) {
    const rank=item=>item.key===val?0:normalize(item.section.title).includes(val)?1:
      item.key.includes(val)?2:3;
    result.sort((a,b)=>rank(a)-rank(b));
  }
  return result;
}
function matches(tags,query) {
  if(!query||tags.includes(query))return true;
  return query.split(/([启明立弘汇]德楼|[尚坤厚乾]德园|四德园|[东南北]苑|培训楼|食堂|卫生间|连廊|露台|[1-6]层|样板)/)
    .every(part=>tags.includes(part));
}
function landmarks(nav,spots) {
  const ids=new Map(spots.map((s,i)=>[s.name,i]));
  const labels=[];
  function add(text,name,point=spots[ids.get(name)]?.position) {
    if(point&&ids.has(name))labels.push([ids.get(name),point[0],point.at(-1),text]);
  }
  function zoneCenter(title) {
    const z=nav.zones.find(s=>s.title===title);
    if(!z) return null;
    const pts=z.polygon;
    let x=0,y=0;
    for(const p of pts){x+=p[0];y+=p[1];}
    return [x/pts.length,y/pts.length];
  }
  add('南门','南门',nav.calibration.gate);
  add('汇德楼','汇德楼前',[0,-174]);
  add('弘德楼','弘德楼报告厅',nav.hongde.balcony);
  add('题名石','中轴题名石',nav.stone.center);
  add('荷花亭','荷花亭',nav.lotus.pavilion);
  add('小卖部','汇德楼西侧小卖部');
  add('中轴广场','中轴广场',[0,-67]);
  for(const t of nav.teaching)if(t.name.endsWith('中翼')) {
    const [[x,z],,[a,b]]=t.outline,name=t.name.split(' ')[0];
    add(name,name+'南院',[(x+a)/2,(z+b)/2]);
  }
  for(const hall of nav.refectories) {
    const name=hall.name.slice(0,2)+'食堂';
    if(labels.some(l=>l[3]===name))continue;
    add(name,name,zoneCenter(name)||undefined);
  }
  add('培训楼','培训楼',zoneCenter('培训楼')||undefined);
  for(const s of nav.surfaces)if(/德园庭院$/.test(s.name)) {
    const name=s.name.slice(0,3),[a,,b]=s.triangles[0];
    add(name,name,[(a[0]+b[0])/2,(a[2]+b[2])/2]);
  }
  for(const b of nav.bridges)add(b.role==='main'?b.name:'北支桥',
    b.role==='main'?b.name+'观景点':'北支桥',b.centerline[Math.floor(b.centerline.length/2)]);
  add('龙湖','龙湖红砖路',[-39,-296]);
  add('观景廊','汇德楼北观景廊',nav.lakeArc.center);
  add('孤树挑台','西岸孤树挑台',nav.westDeck.center);
  add('田径场','田径场',nav.track.center);
  add('综合球馆','木地板综合球馆');
  add('游泳馆','蓝砖游泳馆');
  add('体育馆','体育馆主席台');
  add('篮球场','十片篮球场');
  add('露天球场','露天球场');
  add('排球场','湖东北排球场');
  add('周转房','教职工周转房');
  add('东门','东门');
  return labels;
}

// 绘制两套底图：light 纸质总平图用于大地图弹窗，dark 3A 开放世界高清战术底图用于左下角雷达。
function cartography(nav,dark=false) {
  const paper=document.createElement('canvas');
  const k=3;
  paper.width=paper.height=720*k;
  const c=paper.getContext('2d');
  const pal=dark?{
    bg:'#141d26', ground:'#213c31', fence:'#4f7a68', water:'#1d688a', waterEdge:'#59c1e6',
    paving:'#3b4a59', path:'#526272', court:'#8b5d4e', pitch:'#2d6847', arcade:'#4c5c6d',
    road:'#76899c', roadEdge:'#25313e', plaza:'#485869', garden:'#2a5640', bridge:'#a8bacb',
    tree:'rgba(42,102,64,0.62)', building:'#8d7a6c', buildEdge:'#cbb8a8',
    teaching:'#c49c78', teachEdge:'#f3dfc4', hall:'#b68d6c',
    track:'#974d46', trackIn:'#2e6a47', trackLine:'#e6f0e8', pool:'#2ea0cb', gate:'#d9865c'
  }:{
    bg:'#d9e9db', ground:'#c1daba', fence:'#86a891', water:'#86c7d4', waterEdge:'#acdbe0',
    paving:'#f3eedc', path:'#f1dfc2', court:'#cb957b', pitch:'#83ba8b', arcade:'#d6ad83',
    road:'#fff9e9', plaza:'#f4e4c7', garden:'#93bb84', bridge:'#fffcf2', tree:'#92bd8e',
    building:'#b58566', buildEdge:'#e2cbb5', teaching:'#db9a77', teachEdge:'#fff2da', hall:'#d89878',
    track:'#c37862', trackIn:'#97c088', trackLine:'#f4f0d6', pool:'#6cbacb', gate:'#ba6748'
  };
  c.fillStyle=pal.bg;c.fillRect(0,0,paper.width,paper.height);
  c.scale(k,k);c.translate(380,632);c.lineJoin='round';c.lineCap='round';
  function path(points,fill,line,w) {
    c.beginPath();for(const p of points)c.lineTo(p[0],p.at(-1));
    if(fill){ c.closePath();c.fillStyle=fill;c.fill(); }
    if(line){c.strokeStyle=line;c.lineWidth=w;c.stroke();}
  }
  function buildingPath(points,fill,edge,w=.9) {
    if(dark) {
      c.save();c.translate(1.4,1.6);
      path(points,'rgba(6,10,16,0.44)');
      c.restore();
    }
    path(points,fill,edge,w);
  }
  function rect(x,z,w,h,fill) {
    c.fillStyle=fill;c.fillRect(x-w*.5,z-h*.5,w,h);
  }
  function disk(x,z,r,fill) {
    c.beginPath();c.arc(x,z,r,0,2*Math.PI);c.fillStyle=fill;c.fill();
  }
  path(nav.ground.boundary,pal.ground);
  path(nav.ground.fence,null,pal.fence,dark?2.0:1.65);
  path(nav.water.polygon,pal.water,pal.waterEdge,dark?3.4:6);
  for(const s of nav.surfaces) {
    const color={paving:pal.paving,path:pal.path,landing:pal.paving,court:pal.court,courtPaving:pal.path,
      platform:pal.paving,stand:pal.arcade,pitch:pal.pitch,arcade:pal.arcade,stairs:pal.path,ramp:pal.path}[s.kind];
    if(color)for(const t of s.triangles)path(t,color,color,.42);
  }
  if(dark) {
    for(const r of nav.roads)path(r.centerline,null,pal.roadEdge,r.width+1.8);
  }
  for(const r of nav.roads)path(r.centerline,null,pal.road,r.width);
  if(dark) {
    c.save();c.setLineDash([4.5,4.5]);
    for(const r of nav.roads) if(r.width>=5.5) path(r.centerline,null,'rgba(232,240,248,0.28)',.65);
    c.restore();
  }
  rect(0,-76,38,117,pal.plaza);disk(0,-65.5,14,pal.garden);disk(0,-65.5,7,pal.paving);
  for(const b of nav.bridges) {
    if(dark) path(b.centerline,null,'rgba(5,10,16,0.5)',b.width+2.2);
    path(b.centerline,null,pal.bridge,b.width);
  }
  for(const b of nav.blockers) {
    if(b.center&&/树|荆|柳/.test(b.name))disk(...b.center,2.6,pal.tree);
    if(!b.polygon||b.name.includes('水面')||b.maxY<2.9||b.minY>2.2)continue;
    buildingPath(b.polygon,pal.building,pal.buildEdge,.75);
  }
  for(const t of nav.teaching)buildingPath(t.outline,pal.teaching,pal.teachEdge,dark?1.15:1.1);
  function paint(s,color) {
    for(const t of s.triangles)path(t,color,color,.36);
  }
  for(const b of nav.blockers)if(/^汇德楼(裙房侧翼|主墙|内厅北墙)$/.test(b.name))
    buildingPath(b.polygon,pal.hall,pal.teachEdge,1.1);
  for(const s of nav.surfaces) {
    if(/^(弘德楼门廊与前厅|内厅|门廊平台|南苑通廊和餐厅|东苑大厅|北苑首层大厅|培训楼)|周转房架空门厅|配套低翼门廊/.test(s.name))
      paint(s,pal.hall);
    if(s.kind==='arcade'&&!s.name.endsWith('桥下'))paint(s,pal.hall);
    if(s.name==='汇德楼西侧小卖部地砖')paint(s,dark?'#a97663':'#a85d42');
    if(s.name==='南馆综合球场')paint(s,pal.court);
    if(/^篮球场十片 · \d/.test(s.name))paint(s,pal.pitch);
  }
  for(const s of nav.upperSurfaces) {
    if(/连桥|跨楼连廊|跨院连廊/.test(s.name))paint(s,dark?'#b89b82':pal.building);
    if(s.kind==='step'&&/苑|培训楼/.test(s.name))paint(s,pal.road);
  }
  for(const r of nav.ramps)path(r.centerline,null,pal.road,r.width);
  for(const r of nav.hillPaths)path(r.centerline,null,dark?'#a86e56':'#cb7659',r.width);
  path(nav.lotus.plateau,pal.plaza,pal.teachEdge,1);
  const {pavilion,mosaic}=nav.lotus;
  disk(pavilion[0],pavilion[2],5.2,pal.gate);
  disk(mosaic[0],mosaic[2],3.1,pal.building);
  for(const [x,,z] of nav.lotus.stones)disk(x,z,.32,pal.fence);
  path(nav.zones.find(s=>s.name==='中轴题名石').polygon,pal.gate,pal.teachEdge,.9);
  for(const s of [-1,1])for(const x of [16.48,34.65]) {
    if(dark) rect(s*x+1.2,1.4,9,10,'rgba(6,10,16,0.44)');
    rect(s*x,0,9,10,pal.gate);
  }
  c.save();c.translate(nav.track.center[0],nav.track.center[2]);c.rotate(-nav.track.rotationY);
  for(const [r,color] of [[47,pal.track],[44,pal.plaza],[43,pal.track],[37,pal.trackIn]]) {
    c.beginPath();c.roundRect(-r,-42.19-r,r*2,84.38+2*r,r);c.fillStyle=color;c.fill();
  }
  c.strokeStyle=pal.trackLine;c.lineWidth=1.25;c.strokeRect(-33,-52.5,66,105);
  c.beginPath();c.arc(0,0,9,0,2*Math.PI);c.stroke();
  path([[-33,0],[33,0]],null,pal.trackLine,1.05);
  rect(-76,-52,32,65,pal.court);
  rect(-65,0,13,36,pal.building);c.restore();
  path(nav.blockers.find(b=>b.name==='北馆泳池水面').polygon,pal.pool,pal.teachEdge,1.2);
  return paper;
}

function marker(c,x,z,yaw,flying,gta=false) {
  c.save();c.translate(x,z);c.rotate(yaw);
  if(gta) {
    // 现代 3A 战术雷达：柔和视野锥 + 微光定位环 + 立体高对比玩家箭头
    const accent=flying?'72,208,255':'225,243,168';
    const cone=c.createRadialGradient(0,0,3,0,0,72);
    cone.addColorStop(0,`rgba(${accent},0.36)`);
    cone.addColorStop(.55,`rgba(${accent},0.12)`);
    cone.addColorStop(1,`rgba(${accent},0)`);
    c.beginPath();c.moveTo(0,0);c.arc(0,0,72,-2.12,-1.02);c.closePath();c.fillStyle=cone;c.fill();
    c.beginPath();c.arc(0,0,13,0,2*Math.PI);
    c.strokeStyle=`rgba(${accent},0.34)`;c.lineWidth=1.2;c.stroke();
    c.save();c.shadowColor='rgba(0,0,0,0.72)';c.shadowBlur=6;c.shadowOffsetY=1.5;
    c.beginPath();c.moveTo(0,-10.5);c.lineTo(7.8,7.5);c.lineTo(0,3.6);c.lineTo(-7.8,7.5);c.closePath();
    c.lineJoin='round';c.lineWidth=2.5;c.strokeStyle='#0a1118';c.stroke();
    c.fillStyle=flying?'#67d6ff':'#f7fde2';c.fill();
    c.restore();
  } else {
    const fade=c.createRadialGradient(0,0,4,0,0,48);
    fade.addColorStop(0,'#ef502bd4');fade.addColorStop(1,'#ef502b00');
    c.beginPath();c.moveTo(0,0);c.arc(0,0,48,-2.16,-.98);c.closePath();c.fillStyle=fade;c.fill();
    c.beginPath();c.moveTo(0,-11);c.lineTo(8,7);c.lineTo(0,4);c.lineTo(-8,7);c.closePath();
    c.lineJoin='round';c.lineWidth=3.4;c.strokeStyle='#fff';c.stroke();
    c.fillStyle=flying?'#2755bc':'#e34824';c.fill();
  }
  c.restore();
}
function north(c,x,y,rad) {
  c.save();c.translate(x,y);c.fillStyle='#183c44';
  c.textAlign='center';c.textBaseline='middle';c.font='bold 11px sans-serif';c.fillText('北',0,-8);
  c.rotate(-rad);
  c.beginPath();c.moveTo(0,0);c.lineTo(5,14);c.lineTo(0,11);c.lineTo(-5,14);c.closePath();c.fill();c.restore();
}
function inside(x,z,polygon) {
  let hit=false;
  for(let i=0,j=polygon.length-1;i<polygon.length;j=i++) {
    const [a,b]=polygon[i],[c,d]=polygon[j];
    if((b>z)!==(d>z)&&x<a+(c-a)*(z-b)/(d-b))hit=!hit;
  }
  return hit;
}
function locationIndex(nav,spots) {
  const entries=spots.filter(s=>/入口$|大楼梯|中翼踏步|中翼小坡|^汇德楼西侧小卖部$/.test(s.name));
  const nearby=spots.filter(s=>!floorOf(s.name));
  const doors=nav.openings.filter(o=>/德园\d栋\d+房门$/.test(o.name));
  const areas=[];
  for(const s of [...nav.upperSurfaces,...nav.surfaces]) {
    if(!/德楼|德园|小卖部|培训楼|两馆室内通道|主席台|LED上方|舞台|^(南苑|东苑|北苑|荷花|西岸|门廊平台|内厅)/.test(s.name)&&s.kind!=='bridge')continue;
    if(['terrain','paving','courtPaving'].includes(s.kind))continue;
    const points=s.triangles.flat();
    const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]),zs=points.map(p=>p[2]);
    areas.push({s,x0:Math.min(...xs),x1:Math.max(...xs),z0:Math.min(...zs),z1:Math.max(...zs),
      y0:Math.min(...ys),y1:Math.max(...ys)});
  }
  function surfaceAt(x,y,z) {
    for(const {s,x0,x1,y0,y1,z0,z1} of areas) {
      if(x<x0||x>x1||z<z0||z>z1||y<y0-.06||y>y1+.06)continue;
      for(const [a,b,c] of s.triangles) {
        const u=b[0]-a[0],v=b[2]-a[2],w=c[0]-a[0],t=c[2]-a[2],det=u*t-v*w;
        if(!det)continue;
        const m=((x-a[0])*t-(z-a[2])*w)/det,n=((z-a[2])*u-(x-a[0])*v)/det;
        if(m>=-1e-6&&n>=-1e-6&&m+n<=1.000001&&Math.abs(y-a[1]-m*(b[1]-a[1])-n*(c[1]-a[1]))<.06)return s;
      }
    }
  }
  return ({x,y,z},chosen)=>{
    if(chosen) {
      const [a,h,b]=chosen.position;
      if(Math.abs(y-h)<.08&&Math.hypot(x-a,z-b)<1.1)
        return [locationName(chosen.name),floorOf(chosen.name)];
    }
    const near=(spot,r)=>{
      const [a,h,b]=spot.position;
      return Math.abs(y-h)<.06&&Math.hypot(x-a,z-b)<r;
    };
    const entry=entries.find(p=>near(p,2.5));
    if(entry)return [entry.name,floorOf(entry.name)];
    const s=surfaceAt(x,y,z);
    if(s) {
      const {kind,name}=s;
      if(kind==='garage')return ['汇德楼下沉车道'];
      if(kind==='bridge')return [name==='北侧跨渠支路'?'北支桥':name];
      if(kind==='dorm') {
        const [,wing,floor]=name.match(/^(.*园\d)(\d)层/),building=wing+'栋';
        const room=doors.find(({left:l,right:r,name})=>name.startsWith(building)&&Math.abs(y-l[1])<.06&&
          Math.abs(x-(l[0]+r[0])/2)<1.8&&(z-l[2])*(r[0]-l[0])>=0);
        return [room?room.name.replace('房门','样板寝室'):building+floor+'层外廊',Number(floor)];
      }
      if(/德园/.test(name)) {
        if(/折返台|首跑|回程/.test(name))return [name.replace(/首跑|回程/,'楼梯'),name.match(/(\d)至(\d)层/).slice(1).join('–')];
        if(kind==='arcade'&&!name.endsWith('桥下'))return [name.replace(/(\d)架空铺面/,'$1栋架空层'),1];
        return [name,Number(name.match(/(\d)层/)?.[1])||0];
      }
      if(/^[启明立]德楼/.test(name)) {
        const floor=Number(name.match(/(\d)(?:\d\d教室|层)/)?.[1])||1;
        if(/双跑梯|半层/.test(name))return [name.replace(/双跑梯\d层/,'双跑梯').replace(/\d层半层/,'半层'),(floor-1)+'–'+floor];
        if(/卫生间/.test(name))return [name.replace('及前厅',''),floor];
        if(/露台/.test(name))return [name,2];
        if(/跨楼连廊/.test(name))return [name,floor];
        return [name,floor];
      }
      if(/^弘德楼/.test(name)) {
        if(/三段踏面/.test(name))return [name.replace('三段踏面',''),'1–2'];
        if(name.includes('楼座'))return ['弘德楼二层楼座',2];
        if(name.includes('池座')||name.endsWith('前厅')&&z<nav.hongde.balcony[2])return ['弘德楼报告厅池座',1];
        return [name,1];
      }
      if(/^培训楼/.test(name)) {
        const floor=name.includes('二层')||name.includes('2层')?2:1;
        if(/梯/.test(name))return [name,'1–2'];
        return [name,floor];
      }
      if(/两馆室内通道|主席台表演大舞台|LED上方/.test(name)) {
        return [name,name.includes('LED上方')?2:1];
      }
      if(/^[东南北]苑/.test(name)&&!name.includes('铺地')) {
        const hall=name.match(/^([东南北]苑)/)[1];
        if(/露台/.test(name))return [locationName(hall+'西门露台'),2];
        if(/梯段|白栅内梯/.test(name))return [name.replace('梯段','梯').replace('白栅内梯二十八级','东梯'),'1–2'];
        if(/上平台|楼梯观景台|梯厅/.test(name))return [name,2];
        if(/餐厅|大厅|通廊|接廊|跨院廊/.test(name)) {
          const floor=name.includes('二层')?2:1;
          return [hall+'食堂 · '+floor+'层',floor];
        }
      }
      if(name.includes('小卖部'))return ['汇德楼西侧小卖部',1];
      if(/^(内厅|门廊平台)$/.test(name))return ['汇德楼'+name];
      if(/^(汇德楼|荷花亭.*坡|荷花坪接岸|西岸临水)/.test(name))return [name];
    }
    if(Math.hypot(x-nav.stone.front[0],z-nav.stone.front[2])<6)return ['中轴题名石'];
    if(Math.abs(x)<43&&z>-17)return ['南门广场'];
    if(Math.hypot(x-nav.stone.center[0],z-nav.stone.center[2])<11)return ['中轴题名石'];
    if(Math.abs(x)<37&&z< -137&&z> -149.4)return ['汇德楼前'];
    if(Math.abs(x)<22&&z< -99&&z> -128)return ['升旗台'];
    if(Math.abs(x)<34&&z> -137)return ['中轴广场'];
    if(inside(x,z,nav.lotus.plateau)) {
      const {pavilion,mosaic,stones}=nav.lotus;
      const by=([a,,b],r)=>Math.hypot(x-a,z-b)<r;
      if(by(pavilion,5.4))return ['荷花亭'];
      if(by(mosaic,3.2))return ['荷花圆坪'];
      if(stones.some(p=>by(p,.5)))return ['荷花坪汀步'];
      return ['荷花坪'];
    }
    if(inside(x,z,nav.track.outline))return ['400 米田径场'];
    for(const b of nav.zones)if(inside(x,z,b.polygon)) {
      if(b.name==='宿舍组北')return [z< -411?'乾德园':'厚德园'];
      if(b.name==='看台体育馆')return [z< -420?'蓝砖游泳馆':z> -381?'木地板综合球馆':'体育馆主席台'];
      return [b.title];
    }
    const spot=nearby.find(p=>near(p,9));
    if(spot)return [spot.name];
    if(x>226&&x<261)return ['明德路'];
    if(nav.water.polygon.some(([a,b])=>Math.hypot(x-a,z-b)<24))return ['龙湖岸边'];
    return ['校园漫游'];
  };
}

export function directory(nav,travel) {
  const paper=cartography(nav,false);
  const radarPaper=cartography(nav,true);
  const plan=$('#plan'),mini=$('#mini'),overlay=$('#atlas'),list=$('#stops'),filter=$('#filters');
  const input=$('#search input');
  const northAngle=nav.calibration.axisClockwiseDeg*Math.PI/180;
  const mid=nav.bridges.find(b=>b.role==='auxiliary').centerline;
  const spots=[...nav.teleports,{name:'北支桥',position:mid[Math.floor(mid.length/2)],target:mid.at(-1)}];
  spots.push({name:'体育馆西侧',position:[-271.63,0,-350],target:[-240,9,-374]});
  const current={x:0,y:0,z:41,yaw:0,flying:false,expanded:false};
  let last=-1000, group='全部',focus=-1,chosen=null;
  let peers=[],peerId=null,peerDirty=false,selectedPeer=null,rosterAt=-1000,rosterSignature='';
  const peerRects=[];
  const rects=[];
  const groups=catalog(spots),labels=landmarks(nav,spots);
  input.placeholder='搜索楼名、楼层或样板房';
  const go=i=>travel(spots[i]);
  const region=locationIndex(nav,spots);
  const roster=document.createElement('section');roster.className='peerRoster';roster.id='peerRoster';roster.hidden=true;
  roster.innerHTML='<header><b>在线玩家</b><span class="peerCount"></span></header><div class="peerRosterList"></div>';
  list.before(roster);const peerList=roster.querySelector('.peerRosterList'),peerCount=roster.querySelector('.peerCount');
  const nameOf=p=>String(p.name||'玩家').slice(0,16);
  function choosePeer(id){selectedPeer=id;rosterSignature='';renderRoster(true);if(overlay.open)drawPlan();drawRadar();}
  function renderRoster(force=false){
    roster.hidden=!peerId;if(!peerId)return;
    if(!force&&!overlay.open)return;
    const parts=peers.map(p=>{
      let a='',floor='';try{const r=region({x:p.p[0],y:p.p[1],z:p.p[2]});a=r[0];floor=r[1]||'';}catch{}
      const dy=p.p[1]-current.y,d=Math.round(Math.hypot(p.p[0]-current.x,p.p[2]-current.z));
      return {id:p.id,name:nameOf(p),loc:a+(floor&&!String(a).includes(floor+'层')?' · '+floor+'F':''),d,dy:Math.round(dy)};
    });
    const sig=JSON.stringify([parts,selectedPeer]);if(sig===rosterSignature)return;rosterSignature=sig;
    peerCount.textContent=(peers.length+1)+' 人';const focused=document.activeElement?.dataset?.playerId;
    peerList.replaceChildren();
    if(!parts.length){const empty=document.createElement('span');empty.className='peerEmpty';empty.textContent='目前只有你在线';peerList.append(empty);return;}
    for(const p of parts){const b=document.createElement('button');b.type='button';b.dataset.playerId=p.id;b.className='peerRow'+(p.id===selectedPeer?' active':'');b.setAttribute('aria-pressed',String(p.id===selectedPeer));
      const dot=document.createElement('i'),desc=document.createElement('span'),title=document.createElement('strong'),sub=document.createElement('small'),dist=document.createElement('em');
      title.textContent=p.name;sub.textContent=(p.loc||'校园内')+(Math.abs(p.dy)>=3?' · '+(p.dy>0?'↑':'↓')+Math.abs(p.dy)+'m':'');dist.textContent=p.d+'m';
      desc.append(title,sub);b.append(dot,desc,dist);b.onclick=()=>choosePeer(p.id);peerList.append(b);if(focused===p.id)b.focus({preventScroll:true});
    }
  }
  function peerMarker(ctx,p,x,y,miniMap=false,W=0,H=0){
    if(x<10||y<10||x>W-10||y>H-10)return;
    const chosen=selectedPeer===p.id,c='#32c8dc',radius=chosen?7:5;
    ctx.save();ctx.beginPath();ctx.arc(x,y,radius+3,0,Math.PI*2);ctx.fillStyle=chosen?'rgba(0,79,100,.65)':'rgba(17,31,35,.82)';ctx.fill();
    ctx.beginPath();ctx.arc(x,y,radius,0,Math.PI*2);ctx.fillStyle=c;ctx.fill();ctx.strokeStyle='#effdff';ctx.lineWidth=1.25;ctx.stroke();
    const dy=p.p[1]-current.y,tag=nameOf(p)+(Math.abs(dy)>=3?(dy>0?' ↑':' ↓'):'');
    ctx.font=(miniMap?'600 10px':'700 11px')+' "Microsoft YaHei UI",sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';
    const width=Math.min(125,ctx.measureText(tag).width+13),cx=clamp(x,width/2+2,W-width/2-2),cy=Math.min(H-10,Math.max(12,y-15));
    ctx.beginPath();ctx.roundRect(cx-width/2,cy-8,width,16,5);ctx.fillStyle='#153740ec';ctx.fill();ctx.fillStyle='#dffaff';ctx.fillText(tag,cx,cy,width-10);ctx.restore();
    if(!miniMap)peerRects.push({id:p.id,x,y});
  }

  const compassCanvas=$('#compassCanvas');
  const DIRS=['北','东北','东','东南','南','西南','西','西北'];
  const DIRS_EN=['N','NE','E','SE','S','SW','W','NW'];

  // 顶部中央现代开放世界横向指南针刻度条
  function drawCompass() {
    const deg=(((current.yaw+northAngle)*180/Math.PI)%360+360)%360;
    const dirIdx=Math.round(deg/45)%8,degree=String(Math.round(deg)%360).padStart(3,'0')+'°';
    const hEl=$('#headingBadge');
    if(hEl) hEl.textContent=DIRS[dirIdx]+' '+degree;
    if(!compassCanvas) return;
    const W=Math.round(compassCanvas.clientWidth),H=26;
    if(W<35)return;
    if(compassCanvas.width!==W*2||compassCanvas.height!==H*2){compassCanvas.width=W*2;compassCanvas.height=H*2;}
    const ctx=compassCanvas.getContext('2d');
    ctx.setTransform(2,0,0,2,0,0);ctx.clearRect(0,0,W,H);
    const range=W<95?45:70,pxPerDeg=W/(2*range),cx=W/2;
    ctx.textAlign='center';ctx.textBaseline='middle';
    ctx.shadowColor='rgba(25,43,50,.55)';ctx.shadowBlur=2;
    for(let a=Math.floor((deg-range)/5)*5;a<=deg+range;a+=5){
      const x=cx+(a-deg)*pxPerDeg;if(x<1||x>W-1)continue;
      const norm=((a%360)+360)%360,major=norm%45===0,mid=norm%15===0;
      const fade=clamp((1-Math.abs(x-cx)/cx)*4,0,1);
      ctx.strokeStyle='rgba(245,250,252,'+((major?.72:mid?.48:.23)*fade)+')';
      ctx.lineWidth=major?1.1:.8;ctx.beginPath();ctx.moveTo(x,major?15:mid?18:21);ctx.lineTo(x,25);ctx.stroke();
      if(major&&Math.abs(x-cx)>24){
        ctx.font='600 9px "Microsoft YaHei UI",sans-serif';ctx.fillStyle=norm===0?'rgba(225,243,168,'+fade+')':'rgba(245,250,252,'+(.83*fade)+')';ctx.fillText(DIRS_EN[norm/45],x,7);
      }
    }
    ctx.font='600 10px "Microsoft YaHei UI",sans-serif';ctx.fillStyle='#eff8d0';ctx.fillText(degree,cx,7);
    ctx.strokeStyle='#e1f3a8';ctx.lineWidth=1.25;ctx.beginPath();ctx.moveTo(cx,13);ctx.lineTo(cx,25);ctx.stroke();
  }

  // 高清 3A 开放世界战术雷达（3x Retina 彩色功能区底图 + 胶囊地标 + 距离环 + 醒目北标）
  function drawRadar() {
    const ctx=mini.getContext('2d');
    const W=320, H=192;
    if(mini.width!==W*2||mini.height!==H*2){mini.width=W*2;mini.height=H*2;}
    ctx.setTransform(2,0,0,2,0,0);
    ctx.fillStyle='#141d26';ctx.fillRect(0,0,W,H);

    if(current.flying) {
      const cx=-19, cz=-245;
      const scale=Math.min((W-22)/560,(H-18)/650)*(current.expanded?1.08:1);
      const X=x=>(x-cx)*scale+W/2, Z=z=>(z-cz)*scale+H/2;
      ctx.drawImage(radarPaper,X(-380),Z(-632),720*scale,720*scale);
      if(current.anchor) marker(ctx,X(current.anchor.x),Z(current.anchor.z),current.anchor.yaw,false,true);
      marker(ctx,clamp(X(current.x),12,W-12),clamp(Z(current.z),12,H-12),current.yaw,true,true);
    } else {
      const scale=current.expanded?.54:.80;
      const px=W*.5, py=H*.58;
      const rot=-current.yaw;
      ctx.save();
      ctx.translate(px,py);
      ctx.rotate(rot);
      ctx.drawImage(radarPaper,(-380-current.x)*scale,(-632-current.z)*scale,720*scale,720*scale);
      ctx.restore();

      // 微妙 50m 战术测距参考虚线环
      ctx.save();
      ctx.beginPath();ctx.arc(px,py,50*scale,0,2*Math.PI);
      ctx.strokeStyle='rgba(225,243,168,0.14)';ctx.lineWidth=1;ctx.setLineDash([3,4]);ctx.stroke();
      ctx.restore();

      // 高可读胶囊地标（正立防重叠，一眼看清楼名与方位）
      const cos=Math.cos(rot), sin=Math.sin(rot);
      const taken=[];
      ctx.textBaseline='middle';ctx.textAlign='center';
      ctx.font='600 10.5px "Microsoft YaHei UI",sans-serif';
      for(const [,x,z,text] of labels) {
        const dx=(x-current.x)*scale, dz=(z-current.z)*scale;
        const sx=px+dx*cos-dz*sin, sy=py+dx*sin+dz*cos;
        if(sx<24||sx>W-24||sy<16||sy>H-20) continue;
        if(sx>W-126&&sy>H-30) continue;
        if(Math.hypot(sx-px,sy-py)<24) continue;
        const tw=ctx.measureText(text).width+12;
        if(taken.some(([tx,ty,w])=>Math.abs(sx-tx)<(w+tw)*.5+3&&Math.abs(sy-ty)<17)) continue;
        taken.push([sx,sy,tw]);
        ctx.beginPath();ctx.roundRect(sx-tw*.5,sy-8,tw,16,4.5);
        ctx.fillStyle='rgba(10,16,23,0.78)';ctx.fill();
        ctx.strokeStyle='rgba(255,255,255,0.18)';ctx.lineWidth=.8;ctx.stroke();
        ctx.fillStyle='#f3f8fc';ctx.fillText(text,sx,sy+.4);
      }

      for(const p of peers){const dx=(p.p[0]-current.x)*scale,dz=(p.p[2]-current.z)*scale;peerMarker(ctx,p,px+dx*cos-dz*sin,py+dx*sin+dz*cos,true,W,H);}
      // 玩家固定朝正上方（视野锥 + 发光定位环 + 高对比箭头）
      marker(ctx,px,py,0,!!current.charFlying,true);

      // 边框动态北向游标 N（高对比醒目暖金徽标）
      const nAng=rot-northAngle;
      const nx=Math.sin(nAng), ny=-Math.cos(nAng);
      const tx=Math.abs(nx)>1e-4?((nx>0?W-14:14)-px)/nx:Infinity;
      const ty=Math.abs(ny)>1e-4?((ny>0?H-14:14)-py)/ny:Infinity;
      const t=Math.min(Math.abs(tx),Math.abs(ty));
      const bx=clamp(px+nx*t,14,W-14), by=clamp(py+ny*t,13,H-13);
      ctx.beginPath();ctx.roundRect(bx-10,by-9,20,18,5);
      ctx.fillStyle='rgba(12,18,25,0.92)';ctx.fill();
      ctx.strokeStyle='rgba(225,243,168,0.85)';ctx.lineWidth=1.2;ctx.stroke();
      ctx.fillStyle='#e4f5b2';ctx.font='800 10px "Segoe UI",sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';
      ctx.fillText('N',bx,by+.4);
    }

    // 极轻边缘暗角（保持画面通透不压黑）
    const vig=ctx.createRadialGradient(W/2,H/2,H*.40,W/2,H/2,W*.68);
    vig.addColorStop(0,'rgba(0,0,0,0)');vig.addColorStop(1,'rgba(6,11,16,0.28)');
    ctx.fillStyle=vig;ctx.fillRect(0,0,W,H);

    drawCompass();
    mini.dataset.x=current.x.toFixed(2);mini.dataset.y=current.y.toFixed(3);
    mini.dataset.z=current.z.toFixed(2);mini.dataset.heading=current.yaw.toFixed(4);
    mini.dataset.floor=current.floor||'';
  }

  function drawPlan() {
    const canvas=plan, ctx=canvas.getContext('2d');
    const W=canvas.clientWidth, H=canvas.clientHeight;
    if(!W||!H)return;
    const k=Math.min(2.5,Math.max(1.5,devicePixelRatio));
    if(canvas.width!==Math.floor(W*k)||canvas.height!==Math.floor(H*k)){
      canvas.width=W*k;canvas.height=H*k;
    }
    const scale=Math.min((W-72)/560,(H-84)/663), cx=-19, cz=-254;
    rects.length=0;peerRects.length=0;
    ctx.setTransform(canvas.width/W,0,0,canvas.height/H,0,0);
    ctx.fillStyle='#d9e9db';ctx.fillRect(0,0,W,H);
    const X=x=>(x-cx)*scale+W/2, Z=z=>(z-cz)*scale+H/2;
    ctx.drawImage(paper,X(-380),Z(-632),720*scale,720*scale);
    ctx.textBaseline='middle';ctx.textAlign='center';
    const font=clamp(14*scale,11,14);
    const taken=[];
    for(const [i,x,z,text] of labels) {
      let a=X(x), b=Z(z);
      ctx.font='600 '+font+'px "Microsoft YaHei UI",sans-serif';
      const w=ctx.measureText(text).width+10;
      const overlaps=()=>taken.some(([tx,tz,tw])=>Math.abs(a-tx)<(tw+w)/2&&Math.abs(b-tz)<font+10);
      if(overlaps()) {
        const offset=[[-1,0],[1,0],[0,-1],[0,1]].find(([dx,dz])=>{
          a=X(x)+dx*(w/2+12);b=Z(z)+dz*(font+11);
          return a>w/2&&a<W-w/2&&b>13&&b<H-30&&!overlaps();
        });
        if(!offset)continue;
        ctx.strokeStyle='#56766a';ctx.lineWidth=1.1;ctx.beginPath();
        ctx.moveTo(X(x),Z(z));ctx.lineTo(a,b);ctx.stroke();
      }
      taken.push([a,b,w]);
      rects.push({i,x:a,z:b,w});
      ctx.beginPath();ctx.roundRect(a-w/2,b-font/2-5,w,font+10,5);
      ctx.fillStyle=i===focus?'#123c44':'#fffff1eb';ctx.fill();
      ctx.fillStyle=i===focus?'#ffffff':'#203e42';ctx.fillText(text,a,b+.25);
    }
    if(focus>=0) {
      const [x,,z]=spots[focus].position;
      ctx.strokeStyle='#c34a22';ctx.lineWidth=2.5;ctx.beginPath();ctx.arc(X(x),Z(z),8,0,2*Math.PI);ctx.stroke();
    }
    for(const p of peers)peerMarker(ctx,p,X(p.p[0]),Z(p.p[2]),false,W,H);
    const px=clamp(X(current.x),9,W-9), pz=clamp(Z(current.z),9,H-9);
    if(current.flying&&current.anchor)marker(ctx,X(current.anchor.x),Z(current.anchor.z),current.anchor.yaw,false,false);
    marker(ctx,px,pz,current.yaw,current.flying,false);
    if(current.floor) {
      const x=W/2, y=26;
      ctx.beginPath();ctx.roundRect(x-26,y-10,52,20,7);
      ctx.fillStyle='#173f44';ctx.fill();ctx.fillStyle='#fff';ctx.font='bold 13px sans-serif';
      ctx.fillText(current.floor+'F',x,y);
    }
    north(ctx,31,37,northAngle);
  }

  function populate() {
    const val=normalize(input.value);
    list.replaceChildren();focus=-1;
    let lastSection;
    for(const {section,i,title,floor} of search(groups,group,val)) {
      if(!val&&section!==lastSection) {
        const heading=document.createElement('h3');
        heading.textContent=section.title;
        list.append(heading);
        lastSection=section;
      }
      const p=spots[i],d=Math.hypot(p.position[0]-current.x,p.position[2]-current.z);
      const b=document.createElement('button');b.dataset.id=i;
      b.dataset.name=p.name;b.dataset.floor=floor||'';
      b.innerHTML=icon('pin')+'<strong></strong><span>'+Math.round(d)+' m</span>'+icon('arrow');
      b.querySelector('strong').textContent=title;
      b.onclick=()=>go(i);
      b.onpointerenter=b.onfocus=()=>{focus=i;drawPlan();};
      list.append(b);
    }
    if(!list.children.length)list.innerHTML='<p>未找到地点，试试「明德楼201」或「样板宿舍」。</p>';
    list.scrollTop=0;
    for(const b of filter.children)b.classList.toggle('active',b.textContent===group);
    drawPlan();
  }
  for(const g of new Set(['全部',...groups.map(s=>s.group)])) {
    const b=document.createElement('button');b.textContent=g;
    b.onclick=()=>{group=g;input.value='';populate();};filter.append(b);
  }
  input.oninput=()=>{group='全部';populate();};
  input.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing)list.querySelector('button')?.click();};
  const pickPeer=e=>peerRects.find(p=>Math.hypot(e.offsetX-p.x,e.offsetY-p.y)<12);
  const pick=e=>rects.find(p=>Math.abs(e.offsetX-p.x)<p.w/2 && Math.abs(e.offsetY-p.z)<12);
  plan.onpointermove=e=>{
    const peer=pickPeer(e),i=peer?-1:pick(e)?.i??-1;
    plan.style.cursor=peer||i>=0?'pointer':'default';
    if(i!==focus) {focus=i;drawPlan();}
  };
  plan.onclick=e=>{const peer=pickPeer(e);if(peer){choosePeer(peer.id);return;}const t=pick(e);if(t)go(t.i);};
  new ResizeObserver(()=>{if(overlay.open)drawPlan();}).observe(plan);

  return {
    show(){group='全部';input.value='';focus=-1;populate();renderRoster(true);filter.firstChild.focus({preventScroll:true});},
    setPlayers(list,id){const next=Array.isArray(list)?list.filter(p=>p&&typeof p.id==='string'&&Array.isArray(p.p)&&p.p.length===3&&p.p.every(Number.isFinite)):[];const changed=id!==peerId||JSON.stringify(next)!==JSON.stringify(peers);peers=next;peerId=id;roster.hidden=!peerId;const peerLegend=overlay.querySelector(".peerLegend");if(peerLegend)peerLegend.hidden=!peerId;if(!peers.some(p=>p.id===selectedPeer))selectedPeer=null;if(changed)peerDirty=true;},
    arrive(spot){chosen=spot;last=-1000;},
    setExpanded(flag){
      current.expanded=!!flag;
      last=-1000;
      drawRadar();
    },
    homeSpot(){return spots.find(s=>s.name==='南门')||spots[0];},
    update(p,yaw,flying,stamp,anchor) {
      if(stamp-last<40)return;
      const charFlying=!!p.flying;
      const changed=current.x!==p.x||current.z!==p.z||current.yaw!==yaw||current.flying!==flying||current.charFlying!==charFlying||current.y!==p.y||last<0||peerDirty;
      if(!changed)return;
      Object.assign(current,{x:p.x,y:p.y,z:p.z,yaw,flying,charFlying,anchor});last=stamp;
      const highWindow=flying&&Math.hypot(p.x+220.03,p.z+29.3)<6&&Math.abs(p.y-15.89)<5;
      const area=$('#area');
      const [title,floor]=flying?[highWindow?'启德楼高窗':'高空鸟瞰']:
        charFlying?region(current,chosen):
        p.grounded===false&&current.floor?[area.textContent,current.floor]:region(current,chosen);
      current.floor=floor;
      area.dataset.floor=floor||'';
      const sub=$('#areaSub');
      if(sub) sub.textContent='贵港市高级中学'+(floor?' · '+floor+'F':'');
      mini.setAttribute('aria-label',title+(floor?' '+floor+'层':'')+'，实时战术雷达');
      drawRadar();
      if(overlay.open&&(peerDirty||stamp-rosterAt>500)){drawPlan();renderRoster();rosterAt=stamp;}peerDirty=false;
      if(area.textContent!==title) {
        const fit=title==='东苑西门外廊'||title==='二桥南亲水台';
        area.style.fontSize=fit?'clamp(17px,1.9vw,32px)':'';
        area.style.textWrap=fit?'balance':'';
        area.textContent=title;area.classList.remove('enter');void area.offsetWidth;area.classList.add('enter');
      }
    }
  };
}
