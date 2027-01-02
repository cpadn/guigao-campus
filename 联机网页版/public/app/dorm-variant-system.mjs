// W3.2 / 生活陈设。每个 roomRoot 应为没有陈设控制器的 W3.1 场景副本。
// 同一底模的多个实例可共用一个 pool，隐藏时保留它，卸载整个底模后再 dispose。
const swatches={"海军格":["#283e5a","#b0cbd3","#63839d","plaid"],"橄榄格":["#4f624f","#d8d4af","#959d76","plaid"],"木莓格":["#914752","#f6d9bd","#bf7881","plaid"],"蓝白格":["#b8d3df","#f9f6ea","#54809f","check"],"蓝铅笔":["#ebede3","#587596","#9db5c9","tick"],"灰蓝条":["#577689","#c1d4d7","#eef2e8","bands"],"水手条":["#293c53","#e5ebe6","#5f90a7","bands"],"枣红条":["#8a3945","#dcb99f","#c07865","bands"],"可可格":["#886455","#e1c69c","#443e44","plaid"],"卡其条":["#d6bd91","#897554","#faf4db","tick"],"梅子花":["#b07381","#f8e4d9","#673952","flower"],"碎雏菊":["#e9e0cc","#c38443","#597c73","flower"],"竹叶青":["#77a69a","#e4efe1","#37685e","sprig"],"云朵蓝":["#8eafca","#eff4eb","#4f7083","sprig"],"杏色格":["#e1b380","#fcf3de","#bb7347","check"],"珊瑚格":["#d79b96","#fbecdf","#ae5d5d","check"],"松石条":["#306f73","#c2e1d9","#d5b270","bands"],"灰细格":["#9ba8b2","#ebede8","#697582","check"],"藕荷":["#9a89a3","#f1e7e7","#6c5370","sprig"],"沙青":["#a8b8a7","#466962","#f6f3df","tick"],"豆沙":["#c08b85","#f6dec8","#965e66","tick"],"雾蓝":["#94b7ce","#dde6dc","#637889","plain"],"水洗蓝":["#41648b","#c6d9e4","#284563","plain"],"棉白":["#e9e5d7","#fbf9f3","#d0c7ab","plain"],"湖绿":["#568f87","#b6dacf","#335154","plain"],"浅灰":["#b9bfc2","#dce1e2","#657079","plain"],"黄姜":["#cf9052","#ffdf9c","#a65934","plain"]};
export function createVariantPool(T){
 const memo=new Map(), owned=new Set();
 function use(id,fn){if(!memo.has(id)){const v=fn();memo.set(id,v);if(v.dispose)owned.add(v)}return memo.get(id)}
 function texture(key,n,paint){
   return use('tex:'+key,()=>{
     let c=document.createElement('canvas');c.width=c.height=n;paint(c.getContext('2d'),n)
     let tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=4;tex.wrapS=tex.wrapT=1000
     return tex
   })
 }
 function print(name){
   const [ground,ink,thread,pat]=swatches[name];
   return texture(name,192,(c,n)=>{
     const box=(color,x,y,w,h,a=1)=>{c.globalAlpha=a;c.fillStyle=color;c.fillRect(x,y,w,h)}
     const band=(color,x,w,a=1,vertical=true)=>{box(color,0,x,n,w,a);if(vertical)box(color,x,0,w,n,a)}
     box(ground,0,0,n,n)
     if(pat==='plaid'){
       for(let i=0;i<n;i+=96){band(thread,i+5,26,.38);band(ink,i+16,2,.93);band(thread,i+57,11,.52);band(ink,i+54,2,.74);band(ink,i+70,1,.7)}
     }else if(pat==='check'){
       for(let i=0;i<n;i+=48){band(thread,i+6,17,.36);band(ink,i+31,2,.76)}
     }else if(pat==='tick'){
       for(let i=0;i<n;i+=24){box(ink,i,0,2,n,.80);box(thread,i+5,0,2,n,.85)}
     }else if(pat==='bands'){
       for(let i=0;i<n;i+=96){band(ink,i+14,8,.86,false);band(ink,i+26,2,.89,false);band(thread,i+74,3,.96,false)}
     }else if(pat==='flower'||pat==='sprig'){
       for(let i=0;i<4;i++)for(let j=0;j<4;j++){
         c.save();c.translate(12+i*48+(j%2)*22,j*48+22);c.rotate((i+3*j)*2)
         c.globalAlpha=.86;c.fillStyle=thread
         for(let a of [-1,1]){c.beginPath();c.ellipse(a*4,4,1.8,4,a*.72,0,6.284);c.fill()}
         c.fillStyle=ink
         for(let p=0;p<(pat==='sprig'?3:6);p++){c.rotate(1.047);c.beginPath();c.ellipse(0,-4,1.9,3.7,0,0,6.284);c.fill()}
         c.fillStyle=thread;c.beginPath();c.arc(0,0,2.2,0,6.284);c.fill();c.restore()
       }
     }
     for(let i=0;i<n;i+=3){box('#fff',i,0,1,n,.046);box('#151515',0,i,n,1,.044)}
   })
 }
 function solid(color,map=null,vertexColors=false){return use('new:'+color+':'+(map?.uuid||'')+vertexColors,()=>new T.MeshStandardMaterial({color,map,vertexColors,roughness:.94,side:2}))}
 function dye(mat,color){if(!color)return mat;return use('dye:'+mat.uuid+color,()=>{let v=mat.clone();v.color.set(color);return v})}
 function part(src,k,pred,offset=[0,0,0],uvMode=''){
   return use(src.uuid+':'+k,()=>{
     const index=src.index,pos=src.attributes.position,ids=[],map=new Map(),vertices=[]
     for(let j=0;j<(index?index.count:pos.count);j+=3){
       let abc=[j,j+1,j+2].map(n=>index?index.getX(n):n),v=abc[0]
       let x=0,y=0,z=0;
       for(let i of abc){x+=pos.getX(i);y+=pos.getY(i);z+=pos.getZ(i)}
       if(!pred(x/3,y/3,z/3))continue
       for(let i of abc){if(!map.has(i)){map.set(i,vertices.length);vertices.push(i)}ids.push(map.get(i))}
     }
     if(!ids.length)return false
     let g=new T.BufferGeometry()
     for(let [key,a] of Object.entries(src.attributes)){
       const dst=new Float32Array(vertices.length*a.itemSize);
       vertices.forEach((i,j)=>{for(let m=0;m<a.itemSize;m++)dst[j*a.itemSize+m]=a.getComponent(i,m)})
       g.setAttribute(key,new T.BufferAttribute(dst,a.itemSize))
     }
     g.setIndex(ids);g.translate(...offset)
     if(uvMode){
       let p=g.attributes.position,uv=[]
       for(let j=0;j<p.count;j++){
         let x=p.getX(j),y=p.getY(j),z=p.getZ(j)
         if(uvMode==='pillow'){
           let e=Math.exp(-Math.pow(x*4.6,4)-Math.pow(z*8,4))
           let t=Math.min(1,y/.11)
           p.setY(j,y+t*(.014*e+.0025*Math.cos(53*x+z*15)-.018*Math.exp(-Math.pow(9*x,2)-Math.pow(z*17,2))))
         }
         uv.push((x+.22)*2.45,(z+y*.79)*2.45)
       }
       g.setAttribute('uv',new T.BufferAttribute(new Float32Array(uv),2))
       if(uvMode==='pillow')g.computeVertexNormals()
     }
     return g
   })
 }
 // 两层曲面缝合成一床棉被，横向褶皱、压边、翻折和未铺到头的被角会改变轮廓。
 function duvet(kind,flap=false){
   return use('cloth'+kind+flap,()=>{
     let g=new T.BufferGeometry(),vtx=[],uv=[],tri=[],ao=[],nx=30,nz=36
     const {sin,cos,exp,pow,PI,max,min,abs}=Math
     const len={half:.716,spread:1.237,turn:1.205,crumple:.978,loose:.508}[kind]
     const rough={half:.016,spread:.015,turn:.022,crumple:.047,loose:.008}[kind]
     const width={half:.681,spread:.72,turn:.712,crumple:.672,loose:.651}[kind]
     let gap=(nx+1)*(nz+1)
     for(let layer=0;layer<2;layer++)for(let j=0;j<=nz;j++)for(let i=0;i<=nx;i++){
       let u=i/nx,t=j/nz,q=2*u-1,s=flap?1-t*.27:t
       let edge=min(t,1-t,u,1-u),roll=1-exp(-75*edge),rumpled=kind==='crumple'
       let wave=.56*sin(13*q+4*s+sin(8*s))+.33*cos(8*s-10*q)+.20*sin(29*q-8*s)+.19*sin(33*s+6*q)
       let x=width*q*.5+rough*.44*sin(7*s+u*3)-q*.027*pow(abs(q),8)*pow(abs(2*t-1),10)
       let z=-len*.5+s*len+rough*(.41*sin(4*q+2*s)+.34*q)
       if(rumpled){z+=.12*q*s+.056*sin(5*q)*s;x-=.057*sin(4*s)*s}
       if(kind==='turn')z-=.071*(1+q)*s*s
       if(kind==='loose')z+=q*.027
       let height=(kind==='half'?.098:kind==='loose'?.061:.061)+rough*(1.04+wave)
       if(rumpled)height+=.068*pow(sin(9*s+q*1.8),4)
       let y=flap?height+.004+(layer?.003:.042)+.025*cos(t*3):layer?.002+.011*(1-roll):height-.018*(1-roll)
       if(kind==='loose'&&!flap)y+=.098
       let shade=(layer?.63:.98)*(.84+.16*roll)*(1-.065*pow(cos(q*12.566),32)*pow(cos(s*18.85),22))
       if(flap){z-=.013*t*sin(q*4);shade*=.97}
       vtx.push(x,y,z);ao.push(shade,shade,shade);uv.push((u*width+.009*wave)*2.58,(s*len+.006*wave)*2.58)
       let a=layer*gap+j*(nx+1)+i,b=a+1,c=a+nx+1,d=c+1
       if(i<nx&&j<nz){
         const r=layer!==Number(flap);if(r)tri.push(a,b,c,c,b,d);else tri.push(a,c,b,b,c,d)
       }
     }
     function seam(a,b){tri.push(a,b,a+gap,b,b+gap,a+gap)}
     for(let i=0;i<nx;i++){seam(i,i+1);let k=nz*(nx+1)+i;seam(k+1,k)}
     for(let j=0;j<nz;j++){let k=j*(nx+1);seam(k+nx+1,k);seam(k+nx,k+2*nx+1)}
     for(let [k,a,n] of [['position',vtx,3],['uv',uv,2],['color',ao,3]])g.setAttribute(k,new T.BufferAttribute(new Float32Array(a),n))
     g.setIndex(tri);g.computeVertexNormals();return g
   })
 }
 const shadow=use('shadow',()=>{
   let map=texture('contact',96,(c,n)=>{const f=c.createRadialGradient(48,48,0,48,48,48);f.addColorStop(0,'#221911');f.addColorStop(.58,'#221911af');f.addColorStop(1,'#22191100');c.fillStyle=f;c.fillRect(0,0,n,n)})
   return new T.MeshBasicMaterial({map,transparent:true,opacity:.43,depthWrite:false,toneMapped:false})
 })
 const plane=use('plane',()=>new T.PlaneGeometry(1,1)),box=use('box',()=>new T.BoxGeometry(1,1,1))
 function studyTexture(subject){
   return texture('book'+subject,192,(c,n)=>{
     c.fillStyle=subject==='英语'?'#346990':subject==='数学'?'#bb624c':subject==='物理'?'#457c70':'#fffbea';c.fillRect(0,0,n,n)
     c.fillStyle='#f6f4e6'
     if(subject==='练习册'){
       for(let i=0;i<14;i++){c.fillStyle=i%4?'#92a2ab':'#586679';c.fillRect(15,15+i*12,150-(i%4)*13,1.5)}
       c.fillStyle='#b85d45';c.fillRect(19,9,1,177)
       for(let k=0;k<7;k++){c.fillStyle='#28395a';c.font='10px serif';c.fillText(['x + y = 2','a² + b² = c²','sin θ'][k%3],26+(k%3)*22,28+k*23)}
     }else{
       c.fillRect(0,14,192,67);c.fillRect(11,0,2,192);c.fillRect(31,156,125,2)
       c.fillStyle='#213447';c.font='bold 36px Microsoft YaHei,sans-serif';c.fillText(subject,33,64)
       c.font='12px Microsoft YaHei,sans-serif';c.fillText('普通高中教科书',35,31)
       c.strokeStyle='#e5d8b8';c.lineWidth=3;c.beginPath();c.arc(97,127,23,0,6.284);c.stroke()
     }
   })
 }
 return {use,texture,print,solid,dye,part,duvet,shadow,plane,box,studyTexture,dispose(){for(let obj of owned)obj.dispose();owned.clear();memo.clear()}}
}
export function createVariantController(root,T,variants,sharedPool){
 const pool=sharedPool||createVariantPool(T)
 const {use,solid,dye,part,print,duvet}=pool
 const find=name=>{let n=root.getObjectByName(name);if(!n)throw Error('W3.1 缺少 '+name);return n}
 const pieces=obj=>{let arr=[];obj.traverse(n=>{if(n.isMesh)arr.push(n)});return arr}
 const shirts=[0,2,4,6,7,9].map(i=>'Laundry_Shirt_0'+i)
 const objects=['Left_Entry_Mattress','Left_Entry_QuiltEdge','Right_Entry_Mattress','Right_Entry_QuiltEdge','Carry_Shell','Carry_Ribs','Carry_Casters','Carry_Rucksack','Carry_Zippers','Quilt_Roll','Quilt_Print','Basin_Set','Pail_Enamel_Red','Cleaning_Mop','Laundry_Towels','Soap_and_Brushes',...shirts]
 const src=Object.fromEntries(objects.map(k=>[k,find(k)]))
 const rad=Math.PI/180,orig=objects.map(k=>src[k].visible)
 const matbed=pieces(src.Left_Entry_Mattress),byName=n=>matbed.find(m=>m.material.name===n)
 const base=byName('米色帆布'),white=byName('本白棉布'),navy=byName('深蓝棉布'),mid=byName('灰蓝织物')
 const mattress=part(base.geometry,'bottom',(x,y)=>y<1,[2.24,-.4215,-1.28])
 const pillow=part(white.geometry,'head',(x,y)=>y<1,[2.24,-.496,-1.876],'pillow')
 const lower=part(navy.geometry,'bottomFold',(x,y)=>y<.56,[2.24,-.495,-.817],'quilt')
 const middle=part(mid.geometry,'middleFold',(x,y)=>y<1,[2.24,-.495,-.817],'quilt')
 const upper=part(navy.geometry,'upperFold',(x,y)=>y>.57&&y<1,[2.24,-.495,-.817],'quilt')
 const names=['L1','L2','L3','L4','R1','R2','R3','R4']
 function group(parent,name,x=0,y=0,z=0,a=0){
   let n=new T.Group();n.name=name;n.position.set(x,y,z);n.rotation.y=a*rad;if(parent)parent.add(n);return n
 }
 function mesh(p,g,m,x=0,y=0,z=0){
   let n=new T.Mesh(g,m);n.position.set(x,y,z);n.castShadow=n.receiveShadow=true;p.add(n);return n
 }
 function block(p,w,h,d,x,y,z,color){
   let obj=mesh(p,pool.box,solid(color),x,y,z);obj.scale.set(w,h,d);return obj
 }
 function contact(p,x,y,z,w,h){
   const m=mesh(p,pool.plane,pool.shadow,x,y+.0016,z);m.rotation.x=-Math.PI/2;m.scale.set(w,h,1)
   m.castShadow=m.receiveShadow=false;m.renderOrder=1;return m
 }
 function instance(p,key,colors={},preserve=false){
   const o=src[key],n=o.clone(true);n.visible=true
   if(!preserve){n.position.set(0,0,0);n.rotation.set(0,0,0);n.scale.set(1,1,1)}
   for(let i of pieces(n)){i.material=dye(i.material,colors[i.material.name]);i.castShadow=i.receiveShadow=true}
   p.add(n);return n
 }
 function berth(parent,b,k){
   const rear=k%4>=2,side=k<4?-1:1,upperLevel=k%2
   const p=group(parent,names[k],side*1.171,upperLevel?1.61588:.392,rear?-1.5:1.06,rear!==b.reverse?180:0)
   const mirror=(rear!==b.reverse?-1:1),s=b.state
   if(s==='bare')return {p,side,mirror}
   const pad=mesh(p,mattress,dye(base.material,b.sheet));pad.scale.y=.93
   const top=group(p,'床面',0,.0707)
   if(s==='sheet')return {p:top,side,mirror}
   let [color,ink,tm]=swatches[b.quilt]
   let dx=b.offset*.001
   let pil=mesh(top,pillow,dye(white.material,b.pillow),dx*1.35,-.001,.616-dx*.65)
   pil.scale.set(1+(k%3)*.019,.74+.05*(k%4),.97);pil.rotation.y=-b.tilt*.022
   contact(top,dx,.0001,.598,.725,.53)
   const pos={fold:-.563,loose:-.522,half:-.43,spread:-.205,turn:-.195,crumple:-.308,roll:-.538}[s]
   const q=group(top,s,dx*.60,0,pos+dx*.68,b.tilt*(s==='fold'?.51:.37))
   if(s==='roll'){
     const wrap=group(q,'捆扎带',0,-.0094)
     instance(wrap,'Quilt_Roll',{'米色帆布':b.sheet})
     instance(wrap,'Quilt_Print',{'织带':'#f4ebd9','棉被印花':color})
     contact(q,0,0,0,.79,.58)
   }else{
     const quilt=solid('#ffffff',print(b.quilt)),cloth=solid('#ffffff',print(b.quilt),true)
     if(s==='fold'||s==='loose'){
       mesh(q,lower,quilt).scale.y=.91
       let inner=mesh(q,middle,dye(mid.material,k%2?ink:tm),-.007,0,.009);inner.scale.y=.91
       if(s==='fold'){
         let cover=mesh(q,upper,quilt,.002,0,-.004);cover.scale.y=.92
         block(q,.594,.0025,.009,0,.167,-.121,ink)
         block(q,.594,.0025,.004,0,.167,-.106,ink)
       }else mesh(q,duvet(s),cloth)
       contact(q,0,0,0,.87,.66)
     }else{
       mesh(q,duvet(s),cloth)
       if(s==='turn'||s==='half')mesh(q,duvet(s,true),solid(s==='turn'?ink:tm,null,true))
       contact(q,0,0,0,.89,s==='half'?.99:1.46)
     }
   }
   return {p:top,side,mirror,state:s}
 }
 function luggage(parent,items){
   let supports={}
   for(const {at,color,turn,scale} of items){
     const flat=at.length===2,side=at.endsWith('L')?-1:1
     const p=group(parent,'行李箱_'+at,side*(flat?1.105:1.19+turn*.002),.002,flat?(at[0]==='U'?1.12:-1.64):2.45+turn*.002,turn)
     p.scale.setScalar(scale)
     const n=group(p,'箱体',0,flat?.149:0,flat?-.306:0);if(flat)n.rotation.x=Math.PI/2
     for(let key of ['Carry_Shell','Carry_Ribs','Carry_Casters'])instance(n,key,{'海军蓝箱壳':color,'箱面凸筋':color})
     contact(p,0,0,0,.60,flat?.85:.46);supports[at+'case']=p
   }
   return supports
 }
 function backpack(parent,a,supports,beds){
   const {at,turn,kind,canvas,pocket}=a;let p,small=kind==='satchel'
   if(typeof at==='number'){
     const b=beds[at-1],h=b.p.name==='床面'
     p=group(b.p,'书包',-.059*b.side*b.mirror,h?0:.001,b.state==='half'?.167:.063,turn+(b.mirror<0?180:0))
   }else if(supports[at]){
     p=group(supports[at],'书包',.002,.609,0,turn-supports[at].rotation.y/rad)
   }else p=group(parent,'书包',at==='L'?-1.105:1.278,.001,2.405,turn)
   const ratio=small?[1.09,.694,.8]:kind==='school'?[.96,1.055,.92]:[1,.96,1]
   p.scale.set(...ratio)
   const parts=group(p,kind,.0264,-.6061,-.0222)
   for(let key of ['Carry_Rucksack','Carry_Zippers'])instance(parts,key,{'织带':canvas,'背包深青帆布':pocket,'深蓝棉布':'#252c35','石油绿':kind==='school'?'#c5a77d':canvas,'亚麻色织物':small?pocket:'#e7dcc3'})
   if(!supports[at])contact(p,0,0,0,.465,.43)
 }
 function study(item,b){
   const open=item.subject==='练习册',a=item.turn+(b.mirror===-1?180:0)
   const p=group(b.p,item.subject,b.side*b.mirror*(open?-.032:.109),.001,.108,a)
   contact(p,0,0,0,open?.58:.38,.38)
   const map=pool.studyTexture(item.subject)
   function page(g,x,y){
     const m=mesh(g,pool.plane,solid('#ffffff',map),x,y,0);m.rotation.x=-Math.PI/2;m.scale.set(.174,.236,1)
   }
   if(open){
     for(let d of [-1,1]){
       let q=group(p,'纸页',0,.021);q.rotation.z=d*-.067
       block(q,.176,.012,.24,d*.09,-.006,0,'#ded9c7');page(q,d*.09,.0006)
     }
     let pencil=block(p,.009,.009,.148,.104,.023,.017,'#355278');pencil.rotation.y=.31
     block(p,.011,.009,.024,.126,.023,.085,'#dbab74').rotation.y=.31
   }else{
     for(let i=0;i<3;i++){
       let q=group(p,'教材',.012*(i%2),.021*i,-.009*i,[9,-4,0][i])
       block(q,.18,.019,.238,0,.01,0,'#f4edd9');block(q,.006,.021,.242,-.091,.01,0,['#576380','#c2874b','#58726f'][i])
       if(i===2)page(q,0,.0203);else block(q,.182,.002,.24,0,.02,0,i?'#b57848':'#42607c')
     }
   }
 }
 const towelCuts=[-1,.19,.67,1.30,2],towelCenters=[-.025,.389,1.015,1.609]
 function towel(g,k,color){
   for(let obj of pieces(src.Laundry_Towels)){
     const partG=part(obj.geometry,'towel'+k,(x)=>x>=towelCuts[k]&&x<towelCuts[k+1],[-towelCenters[k],-1.349,5.031])
     if(!partG)continue
     const tint=['本白棉布','灰蓝织物','深蓝棉布','亚麻色织物'][k]===obj.material.name?color:null
     mesh(g,partG,dye(obj.material,tint))
   }
 }
 function railCloth(parent,{at,color,z}){
   let n=group(parent,'护栏毛巾',(at<5?-1:1)*.756,1.982,z,90)
   n.scale.set(.92,.76,1.14);towel(n,at===2||at===8?1:0,color)
 }
 function laundry(parent,w){
   const p=group(parent,'洗晒')
   const t=src.Laundry_Towels
   w.towels.forEach((color,i)=>{
     if(!color)return
     let q=group(p,'毛巾'+i,t.position.x+towelCenters[i]*t.scale.x,1.349,-5.031)
     q.scale.x=t.scale.x;towel(q,i,'#'+color)
   })
   w.lines.forEach((s,l)=>{
     const slots=[[],[-.37],[-.681,-.134],[-.788,-.398,-.021],[-.80,-.528,-.273,.008]][s.length]
     ;[...s].forEach((i,j)=>{
       let shirt=instance(p,'Laundry_Shirt_0'+i,{},true)
       shirt.position.x=slots[j];shirt.position.z=l?-4.0801:-4.7649
       if(i==='0'||i==='2'||i==='4')shirt.rotation.y=1.025+(j%2)*.07
     })
   })
   // 原洗漱架上的瓶、漱口杯和杯内牙刷成组调位。
   const soap=src.Soap_and_Brushes,cuts=[-6,-4.54,-4.4,-3.96,-3.53,-3.19,-2.88,-2.6]
   const centers=[-4.613,-4.469,-4.317,-3.617,-3.447,-2.937,-2.815]
   const shelf=[-4.802,-4.634,-4.249,-3.987,-3.799,-3.167,-2.968]
   w.items.forEach((k,i)=>{
     if(k==null)return
     let n=group(p,'杯瓶'+i);n.position.copy(soap.position);n.scale.copy(soap.scale);n.quaternion.copy(soap.quaternion)
     n.position.z+=shelf[i]-centers[k]
     for(const obj of pieces(soap)){
       let g=part(obj.geometry,'cup'+k,(x,y,z)=>z>=cuts[k]&&z<cuts[k+1])
       if(g)mesh(n,g,obj.material)
     }
   })
   const places=[[-.824,-3.21],[-.834,-3.85],[-.839,-4.19],[-1.38,-3.32],[1.188,2.412]]
   if(w.bucket){
     const [col,i]=w.bucket,[x,z]=places[i]
     let n=group(p,'提桶',x,-.014,z,i*24)
     instance(n,'Pail_Enamel_Red',{'朱红塑料':'#'+col}).position.set(.206,.011,3.738)
     contact(n,0,0,0,.458,.458)
   }
   if(w.basin){
     let [a,b,i]=w.basin,[x,z]=places[i],n=group(p,'洗衣盆',x,i===4?0:-.014,z,i===4?-23:4)
     instance(n,'Basin_Set',{'浅蓝提桶':'#'+a,'粉色面盆':'#'+b}).position.set(.018,-.002,1.363)
     contact(n,0,0,0,.434,.434)
   }
   if(w.mop){let m=instance(p,'Cleaning_Mop',{},true);m.position.x-=.05;m.position.z-=.069}
 }
 let live=null
 function apply(id){
   const v=variants.find(v=>v.id===String(id).padStart(2,'0'))
   if(!v)throw Error('未知房型 '+id)
   if(live&&live.userData.id===v.id)return v
   const g=group(null,'寝室陈设_'+v.id);g.userData.id=v.id
   const beds=v.beds.map((b,i)=>berth(g,b,i))
   let supports=luggage(g,v.cases)
   v.packs.forEach(a=>backpack(g,a,supports,beds))
   v.study.forEach(a=>study(a,beds[a.at-1]))
   v.rails.forEach(a=>railCloth(g,a))
   laundry(g,v.wash)
   objects.forEach(k=>src[k].visible=false)
   if(live)root.remove(live)
   root.add(g);live=g;root.userData.variant=v.id;return v
 }
 function dispose(){
   if(live)root.remove(live)
   live=null;objects.forEach((k,i)=>src[k].visible=orig[i]);delete root.userData.variant
   if(!sharedPool)pool.dispose()
 }
 return {apply,dispose,get current(){return live?.userData.id}}
}
export function variantForRoom(roomId,table={}){
 const key=String(roomId)
 if(Object.hasOwn(table,key))return String(table[key]).padStart(2,'0')
 let h=0;for(let s of key)h=(Math.imul(h,31)+s.codePointAt(0))>>>0
 return String(h%10+1).padStart(2,'0')
}
