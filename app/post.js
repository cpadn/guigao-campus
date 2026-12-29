import * as T from 'three';

// 湖面和主景都写线性光。只有最后一遍写默认帧缓冲，交给 Three 做 AgX 和 sRGB 输出。
export function createPost(renderer,lights) {
  const gl=renderer.getContext();
  const support=format=>gl.getInternalformatParameter(gl.RENDERBUFFER,format,gl.SAMPLES);
  const depth=support(gl.DEPTH_COMPONENT24),color=support(gl.RGBA16F);
  const samples=[4,2].find(n=>color.includes(n)&&depth.includes(n))||0;
  const hdr=new T.WebGLRenderTarget(1,1,{type:T.HalfFloatType,samples,resolveDepthBuffer:false});
  const camera=new T.OrthographicCamera(-1,1,1,-1,0,1);
  const vertexShader=`
    varying vec2 uv0;
    void main(){
      uv0=uv;
      gl_Position=vec4(position.xy,0.,1.);
    }`;
  // 逐级扩大采样半径，第一层在 HDR 域做软阈值，避免亮点跨阈值时跳变。
  const levels=Array.from({length:3},()=>new T.WebGLRenderTarget(1,1,{
    type:T.HalfFloatType,depthBuffer:false
  }));
  const blur=new T.ShaderMaterial({
    depthTest:false,depthWrite:false,toneMapped:false,vertexShader,
    uniforms:{source:{value:null},offset:{value:new T.Vector2()},threshold:{value:0}},
    fragmentShader:`
      varying vec2 uv0;
      uniform sampler2D source;
      uniform vec2 offset;
      uniform float threshold;
      vec3 tap(vec2 delta) {
        vec3 c=texture2D(source,uv0+delta).rgb;
        if(threshold<=0.)return c;
        float l=dot(c,vec3(.2126,.7152,.0722));
        float knee=threshold*.48;
        float soft=clamp(l-threshold+knee,0.,2.*knee);
        return c*max(l-threshold,soft*soft/(4.*knee))/max(l,.0001);
      }
      void main(){
        vec2 d=vec2(offset.x,-offset.y);
        vec3 ring=tap(offset)+tap(-offset)+tap(d)+tap(-d);
        gl_FragColor=vec4(.18*ring+.28*tap(vec2(0.)),1.);
      }`
  });
  const {dusk,night,rain,snow}=lights;
  const vignette={value:.105};
  const output=new T.ShaderMaterial({
    depthTest:false,depthWrite:false,vertexShader,
    uniforms:{source:{value:hdr.texture},dusk,night,rain,snow,vignette,
      glow:{value:levels.map(level=>level.texture)}},
    fragmentShader:`
      varying vec2 uv0;
      uniform sampler2D source,glow[3];
      uniform float dusk,night,rain,snow,vignette;
      void main(){
        vec3 c=texture2D(source,uv0).rgb;
        vec3 light=.34*texture2D(glow[0],uv0).rgb
                  +.39*texture2D(glow[1],uv0).rgb
                  +.27*texture2D(glow[2],uv0).rgb;
        c+=light*mix(.102,.164,night);
        float y=dot(c,vec3(.2126,.7152,.0722));
        float key=smoothstep(.04,.62,y);
        vec3 tint=mix(vec3(.955,1.,1.045),vec3(1.055,1.012,.974),key);
        tint=mix(tint,mix(vec3(.94,.925,1.12),vec3(1.14,1.,.895),key),dusk);
        tint=mix(tint,mix(vec3(.865,.98,1.14),vec3(1.12,1.02,.905),key),night);
        tint=mix(tint,vec3(.885,.99,1.055),rain*.77);
        tint=mix(tint,mix(vec3(.875,.98,1.13),vec3(1.015,1.02,1.055),key),snow*.84);
        vec2 p=uv0*2.-1.;
        c*=tint*(1.-vignette*smoothstep(.28,1.94,dot(p,p)));
        gl_FragColor=vec4(c,1.);
        #include <tonemapping_fragment>
        // 在显示线性空间恢复 AgX 中间调的色彩与层次，高光仍自然收白。
        vec3 film=gl_FragColor.rgb;
        film*=mix(vec3(.64),vec3(1.19),smoothstep(0.,.64,film))*(1.-.15*film);
        float l=dot(film,vec3(.2126,.7152,.0722));
        float sat=1.19-.11*night-.14*rain-.065*snow-.06*dusk;
        gl_FragColor.rgb=clamp(mix(vec3(l),film,sat),0.,1.);
        #include <colorspace_fragment>
      }`
  });
  const quad=new T.Mesh(new T.PlaneGeometry(2,2),output);
  quad.frustumCulled=false;
  function render(scene,view) {
    const {width,height}=renderer.domElement;
    hdr.setSize(width,height);
    renderer.setRenderTarget(hdr);
    renderer.render(scene,view);
    quad.material=blur;
    let src=hdr;
    for(const level of levels) {
      const first=src===hdr;
      const shift=first?2:1;
      level.setSize(Math.max(1,src.width>>shift),Math.max(1,src.height>>shift));
      blur.uniforms.source.value=src.texture;
      blur.uniforms.offset.value.set(1/src.width,1/src.height);
      blur.uniforms.threshold.value=first ? .94-.37*dusk.value-.53*night.value : 0;
      renderer.setRenderTarget(level);
      renderer.render(quad,camera);
      src=level;
    }
    quad.material=output;
    renderer.setRenderTarget(null);
    renderer.render(quad,camera);
  }
  return {render,hdr,levels,vignette};
}
