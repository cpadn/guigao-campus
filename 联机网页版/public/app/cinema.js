import * as T from 'three';

const $=id=>document.getElementById(id);
const formats=['video/mp4;codecs=avc1','video/mp4','video/webm;codecs=vp9','video/webm;codecs=vp8','video/webm'];

function beginRecording(canvas,fps) {
  if(!window.MediaRecorder) throw new Error('浏览器不支持录制');
  const stream=canvas.captureStream(fps);
  for(const mimeType of formats) {
    if(!MediaRecorder.isTypeSupported(mimeType)) continue;
    try {
      const recorder=new MediaRecorder(stream,{mimeType,videoBitsPerSecond:fps===60?16000000:10000000});
      recorder.start();
      return recorder;
    } catch { /* 设备可能不支持当前分辨率，继续尝试下一种编码。 */ }
  }
  stream.getTracks().forEach(track=>track.stop());
  throw new Error('没有可用的视频编码');
}

function showResult(blob) {
  const dialog=$('filmResult'),video=dialog.querySelector('video'),save=$('saveFilm');
  const ext=blob.type.startsWith('video/mp4')?'mp4':'webm';
  const url=URL.createObjectURL(blob);
  save.href=video.src=url;
  save.download=`贵高运镜_${Date.now()}.${ext}`;
  $('filmInfo').textContent=ext.toUpperCase()+' · '+(blob.size/1048576).toFixed(1)+' MB';
  dialog.onclose=()=>{
    video.pause();
    video.removeAttribute('src');
    video.load();
    URL.revokeObjectURL(url);
  };
  $('closeFilm').onclick=()=>dialog.close();
  dialog.showModal();
  save.click();
  video.play().catch(()=>{});
}

function pose({pos,yaw,pitch,roll,fov}) {
  return {pos:pos.clone(),yaw:Math.atan2(Math.sin(yaw),Math.cos(yaw)),pitch,roll,fov};
}

function marker(point,index) {
  const canvas=document.createElement('canvas');
  canvas.width=canvas.height=96;
  const g=canvas.getContext('2d');
  g.fillStyle='#16252c';
  g.strokeStyle='#e1f3a8';
  g.lineWidth=6;
  g.beginPath();
  g.arc(48,48,42,0,Math.PI*2);
  g.fill();
  g.stroke();
  g.fillStyle='#fff';
  g.font='bold 48px sans-serif';
  g.textAlign='center';
  g.textBaseline='middle';
  g.fillText(index+1,48,50,68);
  const map=new T.CanvasTexture(canvas);
  map.colorSpace=T.SRGBColorSpace;
  const label=new T.Sprite(new T.SpriteMaterial({
    map,sizeAttenuation:false,depthTest:false,depthWrite:false,toneMapped:false
  }));
  label.scale.setScalar(.045);
  label.position.copy(point.pos);
  label.renderOrder=1001;
  return label;
}

function pathView(points,curve,t) {
  // 弧长映射使匀速档在相距不等的机位之间保持一致的移动速度。
  // 同一位置转向时保留该段时长。
  const u=curve.stationary?t:curve.getUtoTmapping(t);
  const index=u*(points.length-1);
  const i=Math.min(Math.floor(index),points.length-2);
  const a=points[i],b=points[i+1],k=T.MathUtils.smoothstep(index-i,0,1);
  const turn=b.yaw-a.yaw;
  return {
    pos:curve.getPoint(u),
    yaw:a.yaw+Math.atan2(Math.sin(turn),Math.cos(turn))*k,
    pitch:T.MathUtils.lerp(a.pitch,b.pitch,k),
    roll:T.MathUtils.lerp(a.roll,b.roll,k),
    fov:T.MathUtils.lerp(a.fov,b.fov,k)
  };
}

export function createCinema(ctx,state,composeFrame,syncControls,updateViewfinder) {
  const stopButton=$('stopFilm'),error=$('filmError');
  const points=[],guides=new T.Group();
  guides.name='运镜轨迹';
  guides.visible=false;
  ctx.tour.scene.add(guides);
  let run=null,curve=null;

  let opacity=1;
  function updateGuides(dt,shutter) {
    const fade=T.MathUtils.clamp(opacity+(state.immersive?-dt:dt)/.24,0,1);
    if(fade!==opacity) {
      opacity=fade;
      for(const obj of guides.children) obj.material.opacity=fade;
    }
    guides.visible=!!points.length && !run && !shutter && !$('cinemaTools').hidden && opacity>0;
  }

  function refreshPath() {
    const list=$('pathList'),n=points.length;
    list.replaceChildren();
    $('pathTitle').textContent=n>1?`运镜路径 · ${n} 点`:n?'固定机位 · 1 点':'当前机位 · 原地拍摄';
    $('clearPath').hidden=!n;
    for(const obj of guides.children) {
      if(obj.isLine) obj.geometry.dispose();
      obj.material.map?.dispose();
      obj.material.dispose();
    }
    guides.clear();
    curve=n>1?new T.CatmullRomCurve3(points.map(p=>p.pos)):null;
    if(curve) {
      curve.stationary=points.some((p,i)=>i>0 && p.pos.equals(points[i-1].pos));
      const geometry=new T.BufferGeometry().setFromPoints(curve.getPoints(n*32));
      const line=new T.Line(geometry,new T.LineBasicMaterial({
        color:0xe1f3a8,depthTest:false,depthWrite:false,transparent:true,toneMapped:false
      }));
      line.renderOrder=1000;
      guides.add(line);
    }
    points.forEach((point,i)=>{
      guides.add(marker(point,i));
      const row=document.createElement('div');
      row.innerHTML=`<button class="photoChip" title="跳至机位 ${i+1}">机位 ${i+1}
        <small>${Math.round(point.fov)}° · 倾斜 ${point.roll}°</small></button>
        <button class="photoMiniBtn" aria-label="删除机位 ${i+1}">${ctx.icon('trash')}</button>`;
      row.firstElementChild.onclick=()=>{
        Object.assign(state,pose(point));
        syncControls();
      };
      row.lastElementChild.onclick=()=>{points.splice(i,1);refreshPath();};
      list.append(row);
    });
    for(const obj of guides.children) obj.material.opacity=opacity;
  }

  function addPoint() {
    points.push(pose(state));
    refreshPath();
    $('pathList').scrollTop=$('pathList').scrollHeight;
  }

  function clear() {
    points.length=0;
    refreshPath();
    guides.visible=false;
  }

  $('addPoint').onclick=addPoint;
  $('clearPath').onclick=clear;
  for(const input of document.querySelectorAll('#cinemaTools input[type=range]')) {
    input.oninput=()=>input.previousElementSibling.textContent=input.value+(input.id==='filmDuration'?' 秒':'°');
  }
  $('autoZoom').onchange=()=>{
    $('zoomRange').hidden=!$('autoZoom').checked;
    $('zoomHint').textContent=$('autoZoom').checked?'覆盖各点视野':'使用机位记录的视野';
  };

  function start(record) {
    if(run) return;
    error.hidden=true;
    ctx.unlock();
    state.dragging=false;
    run={
      duration:+$('filmDuration').value*1000,fps:+$('filmFps').value,
      smooth:$('filmEase').value==='smooth',zoom:$('autoZoom').checked,
      from:+$('zoomFrom').value,to:+$('zoomTo').value,
      start:null,progress:0,fixed:pose(points[0]||state)
    };
    if(record) {
      const canvas=document.createElement('canvas');
      const source=ctx.tour.renderer.domElement;
      canvas.width=source.width&~1;
      canvas.height=source.height&~1;
      run.g=canvas.getContext('2d',{alpha:false});
    }
    updateViewfinder();
  }

  function finish(blob) {
    run=null;
    updateViewfinder();
    if(blob) showResult(blob);
    if(blob===null) {
      error.textContent='录制失败，请检查浏览器的视频编码支持。';
      error.hidden=false;
    }
  }

  function stop() {
    if(!run) return;
    if(run.recorder?.state==='recording') run.recorder.stop();
    finish();
  }

  function sample() {
    const r=run;
    r.progress=r.start===null?0:Math.min(1,(performance.now()-r.start)/r.duration);
    const t=r.smooth?(1-Math.cos(r.progress*Math.PI))/2:r.progress;
    const view=curve?pathView(points,curve,t):r.fixed;
    if(r.zoom) view.fov=T.MathUtils.lerp(r.from,r.to,t);
    return view;
  }

  function prepareRecorder(r) {
    const recorder=r.recorder=beginRecording(r.g.canvas,r.fps);
    const chunks=[];
    // 首次初始化硬件编码器可能耗时数百毫秒。先用静止首帧预热，丢弃预热片段。
    recorder.onstart=()=>{
      if(run===r && !r.ready) recorder.stop();
    };
    recorder.ondataavailable=e=>{if(r.ready && e.data.size) chunks.push(e.data);};
    recorder.onerror=()=>{if(run===r) finish(null);};
    recorder.onstop=()=>{
      if(run===r && !r.ready) {
        r.ready=true;
        r.frame=-1;
        recorder.start();
        return;
      }
      recorder.stream.getTracks().forEach(track=>track.stop());
      if(run!==r) return;
      const type=chunks[0]?.type||recorder.mimeType;
      finish(chunks.length?new Blob(chunks,{type}):null);
    };
  }

  // 仅在主场景绘制完成后读取 WebGL 缓冲。首帧就绪再开始计时。
  function afterFrame() {
    const r=run;
    if(!r || r.ending) return;
    if(r.g) {
      // 主循环可能远快于目标帧率。每个采样时段只合成一次，终点单独提交。
      const frame=Math.floor(r.progress*r.duration*r.fps/1000);
      if(r.frame===frame) return;
      r.frame=frame;
      composeFrame(r.g);
      if(!r.recorder) {
        try {
          prepareRecorder(r);
        } catch {finish(null);return;}
      }
      r.recorder.stream.getVideoTracks()[0].requestFrame?.();
      if(!r.ready) return;
    }
    r.start??=performance.now();
    if(r.progress<1) return;
    if(!r.recorder) return finish();
    r.ending=true;
    // 给浏览器留出末帧入流时间，最终数据由 onstop 统一交付。
    setTimeout(()=>{if(run===r) r.recorder.stop();},2000/r.fps);
  }

  $('previewFilm').onclick=()=>start(false);
  $('recordFilm').onclick=()=>start(true);
  stopButton.onclick=stop;
  return {get busy(){return !!run;},sample,afterFrame,stop,addPoint,clear,updateGuides};
}
