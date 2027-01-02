import * as T from 'three';

// 从西岸挑台、临水平台和红砖路附近选取开阔水面。分布是景观推演。
export const lotusShot='L01_龙湖西岸赏荷';
export const lotusView={eye:[-89.25,-1.77,-262.61],target:[-87.15,-2.22,-265.62],light:'east',sensorWidth:36,aspect:16/9,focalMM:35};
export function lotusBeds(nav,ground,clock){
  const h=nav.water.height,shore=nav.water.polygon,pi=Math.PI,tau=2*pi;
  const root=new T.Group();root.name='龙湖 · 岸边荷丛';
  const patches=[],footprints=[];
  let seed=718629;
  function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
  const range=(a,b)=>a+(b-a)*rnd();
  const foliage=new T.MeshStandardMaterial({vertexColors:true,roughness:.79,side:T.DoubleSide});
  foliage.onBeforeCompile=s=>{
    s.uniforms.waterTime=clock;s.uniforms.waterHeight={value:h};
    s.vertexShader='uniform float waterTime,waterHeight;\n'+s.vertexShader.replace('#include <begin_vertex>',
      '#include <begin_vertex>\nfloat r=clamp((position.y-waterHeight)*1.65,0.,1.);float f=sin(waterTime*1.19+position.x*.95+position.z*.61);transformed.x+=r*f*.013;transformed.z+=r*f*.008;transformed.y+=.003*f;');
    s.fragmentShader=s.fragmentShader.replace('#include <emissivemap_fragment>',
      '#include <emissivemap_fragment>\ntotalEmissiveRadiance+=diffuseColor.rgb*vec3(.058,.046,.038);');
  };
  const tint=(a,b,f)=>new T.Color(a).lerp(new T.Color(b),f);
  function wet(x,z){
    let water=false;
    for(let i=0,j=shore.length-1;i<shore.length;j=i++){
      const [a,b]=shore[i],[c,d]=shore[j];
      if((b>z)!==(d>z)&&x<(c-a)*(z-b)/(d-b)+a)water=!water;
    }
    return water;
  }
  function room(x,z){
    return wet(x,z)&&ground.castSolid3D(x,z,h+.039,1.4)===-Infinity;
  }
  function patch(cx,cz,rx,rz,count,rotation,hero=false){
    const xyz=[],rgb=[],indices=[],plants=[];
    const add=(x,y,z,col,power=1)=>{
      const n=xyz.length/3;xyz.push(x,h+y,z);rgb.push(col.r*power,col.g*power,col.b*power);return n;
    };
    function join(i,k){indices.push(i-k-1,i-k,i-1,i-1,i-k,i)}
    function stalk(x,z,height,radius,col,flare=1,base=-.048){
      const n=8;
      for(let j=0;j<2;j++)for(let i=0;i<=n;i++){
        const a=i*tau/n,r=radius*(j?flare:1);
        const id=add(x+r*Math.cos(a),j?height:base,z+r*Math.sin(a),col,j?1:.61);
        if(i&&j)join(id,n+1);
      }
      const m=add(x,height,z,col,1.18);
      for(let i=1;i<=n;i++)indices.push(m,m-i,m-i-1);
    }
    function pad(x,z,r){
      const tall=rnd()<.58,base=tall?range(.125,.49):range(.012,.032);
      const tilt=tall?range(.045,.36):.012,phase=range(0,tau),cup=tall?range(.16,.47):.07;
      const veins=18,n=veins*2,rows=4;
      const color=tint(0x285839,0x81a742,rnd()*.9);
      const origin=add(x,base,z,new T.Color(0xacba72));
      for(let l=1;l<=rows;l++)for(let i=0;i<=n;i++){
        const a=phase+.075+(tau-.15)*i/n,t=l/rows;
        const q=r*t*(.97+.042*Math.sin(5*a)+.027*Math.sin(9*a)+.024*Math.cos(3*a));
        const y=base+q*(cup*t+tilt*Math.cos(a+phase)+(.034*Math.sin(7*a)+.034*Math.sin(4*a))*t*t);
        const id=add(x+Math.cos(a)*q,Math.max(.012,y),z+Math.sin(a)*q*.91,color,(i%2?.82:1.14)*(.74+t*.33));
        if(i&&l===1)indices.push(origin,id,id-1);
        if(i&&l>1)join(id,n+1);
      }
      if(tall)stalk(x,z,base,.0065,new T.Color(0x4e752d));
      footprints.push([x,z,r*1.46,base]);
    }
    function bloom(x,z,height,size,bud){
      stalk(x,z,height,.008,new T.Color(0x637c38),.82);
      const shade=range(.12,.94),outer=tint(0xff72ac,0xe94488,shade),heart=tint(0xfff8ea,0xffcee3,shade);
      const layers=bud?1:3;
      for(let row=0;row<layers;row++){
        const n=bud?7:9-row,phase=range(0,tau);
        for(let j=0;j<n;j++){
          const a=phase+tau*(j+range(-.07,.07))/n,dx=Math.cos(a),dz=Math.sin(a);
          const end=(bud?.014:.132-row*.039)*range(.86,1.09)*size;
          const lift=(bud?.14:.045+row*.04)*range(.86,1.13)*size;
          for(let u=0;u<=6;u++)for(let k=0;k<=4;k++){
            const t=u/6,s=k*.5-1,curve=Math.sin(pi*t),tip=Math.pow(t,2.2);
            const w=(.002+.045*Math.pow(curve,.78))*size*s*(bud?.54:1-row*.105);
            const dist=.008+end*t+curve*size*(bud?.031:.014);
            const y=height+lift*t+curve*size*(.015*s*s-.013)+.01*tip;
            const col=tint(heart,outer,Math.min(1,.06+.88*tip+.12*s*s+(bud?.22:0)));
            const id=add(x+dx*dist-dz*w,y,z+dz*dist+dx*w,col,.86+t*.23);
            if(u&&k)join(id,5);
          }
        }
      }
      if(!bud){
        stalk(x,z,height+.057*size,.015*size,new T.Color(0xe8b325),1.32,height);
        for(let j=0;j<14;j++){
          const a=j*tau/14,r=.027*size;
          stalk(x+r*Math.cos(a),z+r*Math.sin(a),height+range(.027,.046)*size,.0025,new T.Color(0xffc83c),1.22,height);
        }
      }
    }
    const picks=[];
    if(hero)picks.push([cx,cz,.77,1.21,false],[cx-1.05,cz-.49,.59,.93,true],[cx+.84,cz-.57,.68,.92,false]);
    for(let i=0;i<count*6&&plants.length<count;i++){
      const a=tau*rnd(),len=Math.sqrt(rnd()),ux=Math.cos(a)*rx*len,uz=Math.sin(a)*rz*len;
      const x=cx+ux*Math.cos(rotation)-uz*Math.sin(rotation),z=cz+ux*Math.sin(rotation)+uz*Math.cos(rotation);
      const r=range(.136,.342);
      if(plants.some(([u,v,w])=>Math.hypot(x-u,z-v)<(r+w)*.77))continue;
      if(!room(x,z)||!room(x+r,z)||!room(x-r,z)||!room(x,z+r)||!room(x,z-r))continue;
      plants.push([x,z,r]);pad(x,z,r);
      if(rnd()<.158&&picks.every(([u,v])=>Math.hypot(u-x,v-z)>.68))picks.push([x,z,range(.49,.89),range(.74,1.11),rnd()<.34]);
    }
    for(const p of picks)bloom(...p);
    const g=new T.BufferGeometry();g.setIndex(indices);
    g.setAttribute('position',new T.Float32BufferAttribute(xyz,3));g.setAttribute('color',new T.Float32BufferAttribute(rgb,3));g.computeVertexNormals();g.computeBoundingSphere();
    const mesh=new T.Mesh(g,foliage);mesh.receiveShadow=true;mesh.name='粉荷 · '+(patches.length+1);
    mesh.userData={pads:plants.length,flowers:picks.length};root.add(mesh);patches.push(mesh);
  }
  patch(-87.15,-265.62,3.42,1.62,68,.67,true);
  patch(-90.45,-259.25,2.46,1.26,35,-.86);
  patch(-88.66,-269.1,1.45,1.79,24,.27);
  patch(-96.6,-229.53,2.2,4.1,64,.12);
  patch(-94.29,-224.2,1.5,1.12,18,.8);
  patch(-2.97,-262.7,1.87,3.4,47,.84);
  patch(-10.55,-255.28,1.68,2.72,31,.77);
  patch(-20.47,-245.44,2.36,1.81,37,-.63);
  // 水面材质使用倒影着色，单独铺柔和的接触阴影，让浮叶与水贴合。
  const geom=new T.PlaneGeometry(2,2);geom.rotateX(-pi/2);
  const mat=new T.ShaderMaterial({transparent:true,depthWrite:false,
    vertexShader:'varying vec2 q;void main(){q=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.);}',
    fragmentShader:'varying vec2 q;void main(){gl_FragColor=vec4(.014,.061,.024,.33*(1.-smoothstep(.19,1.,dot(q,q))));}'});
  const shadows=new T.InstancedMesh(geom,mat,footprints.length);
  footprints.forEach(([x,z,r,y],i)=>shadows.setMatrixAt(i,new T.Matrix4().makeScale(r,1,r*.91).setPosition(x+.15*y,h+.006,z+.12*y)));
  shadows.name='荷叶水影';root.add(shadows);
  return {root,wet,update(eye,fine){
    let any=false;
    for(const m of patches){m.visible=m.geometry.boundingSphere.distanceToPoint(eye)<(fine?107:62);any=any||m.visible;}
    root.visible=any;shadows.visible=any;
  }};
}
