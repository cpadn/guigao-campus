import * as T from 'three';

const {clamp, damp, lerp, smoothstep} = T.MathUtils;
const GRAVITY = 9.81;
const DRAG_K = 0.08;
const BALL_R = 0.122;
const RIM_R = 0.228;
const RIM_TUBE = 0.022;
const THREE_PT_R = 6.75;
const MAX_SHOOT_DIST = 24.5;

const _v1 = new T.Vector3();
const _v2 = new T.Vector3();
const _v3 = new T.Vector3();
const _v4 = new T.Vector3();
const _q1 = new T.Quaternion();
const _m1 = new T.Matrix4();
const _up = new T.Vector3(0, 1, 0);

// ----------------- Web Audio 2K 篮球音效合成器 -----------------
class CourtAudio {
  constructor() { this.ctx = null; this.noiseBuf = null; }
  unlock() {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    if (!this.ctx) {
      this.ctx = new AC();
      const len = Math.floor(this.ctx.sampleRate * 0.5);
      const buf = this.ctx.createBuffer(1, len, this.ctx.sampleRate);
      const d = buf.getChannelData(0);
      for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
      this.noiseBuf = buf;
    }
    if (this.ctx.state === 'suspended') this.ctx.resume().catch(() => {});
    return this.ctx;
  }
  bounce(intensity = 0.7) {
    const ctx = this.unlock(); if (!ctx) return;
    const t = ctx.currentTime, v = clamp(intensity, 0.12, 1.0);
    const osc = ctx.createOscillator(), g = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(165 + v * 55, t);
    osc.frequency.exponentialRampToValueAtTime(56, t + 0.095);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(0.32 * v, t + 0.005);
    g.gain.exponentialRampToValueAtTime(0.001, t + 0.11);
    osc.connect(g).connect(ctx.destination);
    osc.start(t); osc.stop(t + 0.12);
    // 皮革触地脆音
    if (this.noiseBuf) {
      const src = ctx.createBufferSource(), f = ctx.createBiquadFilter(), ng = ctx.createGain();
      src.buffer = this.noiseBuf;
      f.type = 'bandpass'; f.frequency.setValueAtTime(1250, t); f.Q.value = 1.6;
      ng.gain.setValueAtTime(0.11 * v, t);
      ng.gain.exponentialRampToValueAtTime(0.001, t + 0.035);
      src.connect(f).connect(ng).connect(ctx.destination);
      src.start(t); src.stop(t + 0.04);
    }
  }
  squeak(pitch = 1) {
    const ctx = this.unlock(); if (!ctx) return;
    const t = ctx.currentTime;
    const osc = ctx.createOscillator(), g = ctx.createGain();
    osc.type = 'triangle';
    const base = (2450 + Math.random() * 520) * pitch;
    osc.frequency.setValueAtTime(base, t);
    osc.frequency.exponentialRampToValueAtTime(base * 1.18, t + 0.045);
    osc.frequency.exponentialRampToValueAtTime(base * 0.88, t + 0.11);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(0.055, t + 0.015);
    g.gain.exponentialRampToValueAtTime(0.0008, t + 0.12);
    osc.connect(g).connect(ctx.destination);
    osc.start(t); osc.stop(t + 0.13);
  }
  rim(intensity = 0.7) {
    const ctx = this.unlock(); if (!ctx) return;
    const t = ctx.currentTime, v = clamp(intensity, 0.2, 1.0);
    for (const [freq, dur, amp] of [[310, 0.22, 0.22], [585, 0.16, 0.14], [1120, 0.09, 0.08]]) {
      const osc = ctx.createOscillator(), g = ctx.createGain();
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(freq + Math.random() * 22, t);
      osc.frequency.exponentialRampToValueAtTime(freq * 0.92, t + dur);
      g.gain.setValueAtTime(amp * v, t);
      g.gain.exponentialRampToValueAtTime(0.0008, t + dur);
      osc.connect(g).connect(ctx.destination);
      osc.start(t); osc.stop(t + dur + 0.02);
    }
  }
  backboard(intensity = 0.7) {
    const ctx = this.unlock(); if (!ctx) return;
    const t = ctx.currentTime, v = clamp(intensity, 0.2, 1.0);
    const osc = ctx.createOscillator(), g = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(140, t);
    osc.frequency.exponentialRampToValueAtTime(62, t + 0.11);
    g.gain.setValueAtTime(0.28 * v, t);
    g.gain.exponentialRampToValueAtTime(0.001, t + 0.13);
    osc.connect(g).connect(ctx.destination);
    osc.start(t); osc.stop(t + 0.14);
  }
  swish() {
    const ctx = this.unlock(); if (!ctx || !this.noiseBuf) return;
    const t = ctx.currentTime;
    // 双层清脆尼龙刷网“唰——！”声，大幅提升音量与质感
    for (const [f0, f1, f2, q, amp, dur] of [
      [2200, 4600, 1500, 1.4, 0.56, 0.28],
      [3800, 6200, 2400, 2.0, 0.34, 0.22]
    ]) {
      const src = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
      src.buffer = this.noiseBuf;
      f.type = 'bandpass';
      f.frequency.setValueAtTime(f0, t);
      f.frequency.exponentialRampToValueAtTime(f1, t + 0.065);
      f.frequency.exponentialRampToValueAtTime(f2, t + dur);
      f.Q.value = q;
      g.gain.setValueAtTime(0.001, t);
      g.gain.linearRampToValueAtTime(amp, t + 0.028);
      g.gain.exponentialRampToValueAtTime(0.001, t + dur);
      src.connect(f).connect(g).connect(ctx.destination);
      src.start(t); src.stop(t + dur + 0.02);
    }
  }
  score({swish = true, green = false, points = 2, dunk = false} = {}) {
    const ctx = this.unlock(); if (!ctx) return;
    if (dunk) this.dunk();
    else this.swish();
    const t = ctx.currentTime;
    // NBA 2K 清晰得分叮咚确认和弦（三分/绿条更明亮）
    const notes = points === 3
      ? [[659.25, 0.02, 0.16], [987.77, 0.085, 0.18], [1318.5, 0.15, 0.15]]
      : [[587.33, 0.03, 0.15], [880.0, 0.10, 0.17]];
    for (const [freq, delay, amp] of notes) {
      const osc = ctx.createOscillator(), g = ctx.createGain();
      osc.type = 'triangle';
      osc.frequency.setValueAtTime(freq, t + delay);
      g.gain.setValueAtTime(0.0001, t + delay);
      g.gain.linearRampToValueAtTime(amp, t + delay + 0.015);
      g.gain.exponentialRampToValueAtTime(0.0008, t + delay + 0.42);
      osc.connect(g).connect(ctx.destination);
      osc.start(t + delay); osc.stop(t + delay + 0.45);
    }
    // 球场欢呼声（三分 / 绿条 / 暴扣 / 空心）
    if (this.noiseBuf && (points === 3 || green || dunk || swish)) {
      const src = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
      src.buffer = this.noiseBuf;
      src.loop = true;
      f.type = 'bandpass';
      f.frequency.setValueAtTime(1150, t + 0.06);
      f.frequency.linearRampToValueAtTime(1450, t + 0.35);
      f.Q.value = 1.1;
      const peak = (dunk || points === 3 || green) ? 0.16 : 0.085;
      g.gain.setValueAtTime(0.0001, t + 0.05);
      g.gain.linearRampToValueAtTime(peak, t + 0.22);
      g.gain.exponentialRampToValueAtTime(0.0008, t + 0.95);
      src.connect(f).connect(g).connect(ctx.destination);
      src.start(t + 0.05); src.stop(t + 0.98);
    }
  }
  greenRelease() {
    // NBA 2K 招牌清亮双音绿条和弦
    const ctx = this.unlock(); if (!ctx) return;
    const t = ctx.currentTime;
    for (const [f, delay, amp] of [[880, 0, 0.13], [1318.5, 0.045, 0.15], [1760, 0.09, 0.1]]) {
      const osc = ctx.createOscillator(), g = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(f, t + delay);
      g.gain.setValueAtTime(0.0001, t + delay);
      g.gain.linearRampToValueAtTime(amp, t + delay + 0.012);
      g.gain.exponentialRampToValueAtTime(0.0008, t + delay + 0.34);
      osc.connect(g).connect(ctx.destination);
      osc.start(t + delay); osc.stop(t + delay + 0.36);
    }
  }
  dunk() {
    this.rim(1.0);
    this.swish();
    const ctx = this.unlock(); if (!ctx) return;
    const t = ctx.currentTime;
    const osc = ctx.createOscillator(), g = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(125, t);
    osc.frequency.exponentialRampToValueAtTime(34, t + 0.28);
    g.gain.setValueAtTime(0.45, t);
    g.gain.exponentialRampToValueAtTime(0.001, t + 0.32);
    osc.connect(g).connect(ctx.destination);
    osc.start(t); osc.stop(t + 0.34);
  }
  pass() {
    const ctx = this.unlock(); if (!ctx || !this.noiseBuf) return;
    const t = ctx.currentTime;
    const src = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    src.buffer = this.noiseBuf;
    f.type = 'bandpass'; f.frequency.setValueAtTime(900, t); f.frequency.exponentialRampToValueAtTime(2200, t + 0.1);
    g.gain.setValueAtTime(0.14, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.12);
    src.connect(f).connect(g).connect(ctx.destination);
    src.start(t); src.stop(t + 0.14);
  }
  slap() {
    const ctx = this.unlock(); if (!ctx || !this.noiseBuf) return;
    const t = ctx.currentTime;
    const src = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    src.buffer = this.noiseBuf;
    f.type = 'highpass'; f.frequency.setValueAtTime(800, t);
    g.gain.setValueAtTime(0.28, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.085);
    src.connect(f).connect(g).connect(ctx.destination);
    src.start(t); src.stop(t + 0.1);
    this.bounce(0.85);
  }
}

// ----------------- 皮革颗粒 3D 篮球纹理与网格 -----------------
function createBasketballTextures() {
  const W = 1024, H = 512;
  const colC = document.createElement('canvas'); colC.width = W; colC.height = H;
  const ctx = colC.getContext('2d');
  const bumpC = document.createElement('canvas'); bumpC.width = W; bumpC.height = H;
  const bctx = bumpC.getContext('2d');

  // 经典 NBA 棕橙底色 + 微妙渐变
  const grad = ctx.createLinearGradient(0, 0, 0, H);
  grad.addColorStop(0, '#c8531b');
  grad.addColorStop(0.5, '#d96223');
  grad.addColorStop(1, '#bd4c18');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, W, H);
  bctx.fillStyle = '#808080';
  bctx.fillRect(0, 0, W, H);

  // 荔枝纹皮革颗粒
  for (let i = 0; i < 14000; i++) {
    const x = Math.random() * W, y = Math.random() * H;
    const r = 0.8 + Math.random() * 1.1;
    ctx.fillStyle = Math.random() > 0.5 ? 'rgba(92,28,6,0.16)' : 'rgba(255,156,92,0.14)';
    ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
    bctx.fillStyle = Math.random() > 0.5 ? '#c6c6c6' : '#4a4a4a';
    bctx.beginPath(); bctx.arc(x, y, r, 0, Math.PI * 2); bctx.fill();
  }

  // 经典黑色球缝：赤道线 + 经线 + 两条 S 弯肋线
  const drawSeams = (c, color, lw) => {
    c.strokeStyle = color; c.lineWidth = lw; c.lineCap = 'round';
    // 赤道
    c.beginPath(); c.moveTo(0, H / 2); c.lineTo(W, H / 2); c.stroke();
    // 主经线
    c.beginPath(); c.moveTo(W * 0.25, 0); c.lineTo(W * 0.25, H); c.stroke();
    c.beginPath(); c.moveTo(W * 0.75, 0); c.lineTo(W * 0.75, H); c.stroke();
    // 左右对称弧形球缝
    for (const cx of [W * 0.5, 0, W]) {
      c.beginPath();
      for (let i = 0; i <= 80; i++) {
        const u = (i / 80) * Math.PI - Math.PI / 2;
        const x = cx + Math.cos(u) * (W * 0.145);
        const y = H * 0.5 + Math.sin(u) * (H * 0.39);
        if (i === 0) c.moveTo(x, y); else c.lineTo(x, y);
      }
      c.stroke();
      c.beginPath();
      for (let i = 0; i <= 80; i++) {
        const u = (i / 80) * Math.PI - Math.PI / 2;
        const x = cx - Math.cos(u) * (W * 0.145);
        const y = H * 0.5 + Math.sin(u) * (H * 0.39);
        if (i === 0) c.moveTo(x, y); else c.lineTo(x, y);
      }
      c.stroke();
    }
  };
  drawSeams(ctx, '#1b1715', 7);
  drawSeams(bctx, '#161616', 9);

  // GUIGAO 2K 压印金标
  ctx.save();
  ctx.fillStyle = '#1b1715';
  ctx.font = '900 28px "Segoe UI", system-ui, sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText('GUIGAO 2K', W * 0.5, H * 0.39);
  ctx.fillStyle = '#f2c15a';
  ctx.font = '800 16px "Segoe UI", system-ui, sans-serif';
  ctx.fillText('OFFICIAL STREET', W * 0.5, H * 0.445);
  ctx.restore();

  const map = new T.CanvasTexture(colC);
  map.colorSpace = T.SRGBColorSpace;
  map.wrapS = T.RepeatWrapping; map.wrapT = T.ClampToEdgeWrapping;
  const bumpMap = new T.CanvasTexture(bumpC);
  bumpMap.wrapS = T.RepeatWrapping; bumpMap.wrapT = T.ClampToEdgeWrapping;
  return {map, bumpMap};
}

// ----------------- 2K 地面脚环贴花 -----------------
function createPlayerRing() {
  const size = 512;
  const canvas = document.createElement('canvas');
  canvas.width = size; canvas.height = size;
  const ctx = canvas.getContext('2d');
  const tex = new T.CanvasTexture(canvas);
  tex.colorSpace = T.SRGBColorSpace;
  const geo = new T.PlaneGeometry(1.55, 1.55);
  geo.rotateX(-Math.PI / 2);
  const mat = new T.MeshBasicMaterial({
    map: tex, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2
  });
  const mesh = new T.Mesh(geo, mat);
  mesh.visible = false;
  mesh.renderOrder = 6;
  let lastSig = '';

  function redraw({mode = 'offense', stamina = 1, takeover = 0, hot = false, greenPulse = 0, in3pt = false}) {
    const sig = `${mode}|${Math.round(stamina * 40)}|${Math.round(takeover * 40)}|${hot ? 1 : 0}|${Math.round(greenPulse * 20)}|${in3pt ? 1 : 0}`;
    if (sig === lastSig) return;
    lastSig = sig;
    ctx.clearRect(0, 0, size, size);
    const cx = size / 2, cy = size / 2;

    // 绿条完美爆星脉冲
    if (greenPulse > 0.01) {
      const r = 138 + (1 - greenPulse) * 95;
      ctx.save();
      ctx.strokeStyle = `rgba(54, 255, 126, ${greenPulse * 0.92})`;
      ctx.lineWidth = 10 + greenPulse * 14;
      ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.stroke();
      ctx.restore();
    }

    // 主宰火热光晕
    if (hot) {
      const rg = ctx.createRadialGradient(cx, cy, 110, cx, cy, 215);
      rg.addColorStop(0, 'rgba(255, 108, 28, 0.36)');
      rg.addColorStop(1, 'rgba(255, 68, 12, 0)');
      ctx.fillStyle = rg;
      ctx.beginPath(); ctx.arc(cx, cy, 215, 0, Math.PI * 2); ctx.fill();
    }

    // 2K 核心脚底圆环
    const mainColor = mode === 'defense' ? '#38b6ff' : mode === 'target' ? '#4de2ff' : hot ? '#ff5d2e' : in3pt ? '#f9b934' : '#ffcf48';
    ctx.strokeStyle = 'rgba(0,0,0,0.45)';
    ctx.lineWidth = 22;
    ctx.beginPath(); ctx.arc(cx, cy, 134, 0, Math.PI * 2); ctx.stroke();

    ctx.strokeStyle = mainColor;
    ctx.lineWidth = 13;
    ctx.beginPath(); ctx.arc(cx, cy, 134, 0, Math.PI * 2); ctx.stroke();

    // 正前方 2K 指向箭头（-Y in canvas corresponds to -Z forward in Three PlaneGeometry rotated -PI/2）
    ctx.fillStyle = mainColor;
    ctx.beginPath();
    ctx.moveTo(cx, cy - 178);
    ctx.lineTo(cx - 24, cy - 144);
    ctx.lineTo(cx + 24, cy - 144);
    ctx.closePath();
    ctx.fill();

    if (mode !== 'target') {
      // 2K 左侧黄色体力弧（Turbo Stamina Arc）
      const sStart = Math.PI * 0.62, sEnd = Math.PI * 1.24;
      ctx.lineCap = 'round';
      ctx.strokeStyle = 'rgba(10, 14, 22, 0.58)';
      ctx.lineWidth = 18;
      ctx.beginPath(); ctx.arc(cx, cy, 174, sStart, sEnd); ctx.stroke();
      const stamColor = stamina < 0.24 ? '#ff3b30' : '#ffd43b';
      ctx.strokeStyle = stamColor;
      ctx.lineWidth = 11;
      ctx.beginPath(); ctx.arc(cx, cy, 174, sStart, sStart + (sEnd - sStart) * clamp(stamina, 0, 1)); ctx.stroke();

      // 2K 右侧 Takeover 火热槽弧（逆时针从下往上填充）
      const tStart = Math.PI * 0.38, tEnd = -Math.PI * 0.24;
      ctx.strokeStyle = 'rgba(10, 14, 22, 0.58)';
      ctx.lineWidth = 18;
      ctx.beginPath(); ctx.arc(cx, cy, 174, tEnd, tStart); ctx.stroke();
      if (takeover > 0.01) {
        const fillA = tStart - (tStart - tEnd) * clamp(takeover, 0, 1);
        ctx.strokeStyle = hot ? '#ff3d1f' : '#ff922b';
        ctx.lineWidth = 11;
        ctx.beginPath(); ctx.arc(cx, cy, 174, fillA, tStart); ctx.stroke();
      }
    }

    tex.needsUpdate = true;
  }

  return {mesh, redraw, dispose() { geo.dispose(); mat.dispose(); tex.dispose(); }};
}

// ----------------- 篮网动态波纹与绿条爆星 -----------------
function createHoopFX(scene, hoop) {
  // 动态透明篮网环（进球瞬间明显摇摆伸缩）
  const netGeo = new T.CylinderGeometry(RIM_R * 0.96, RIM_R * 0.58, 0.44, 16, 4, true);
  const netMat = new T.MeshBasicMaterial({
    color: 0xffffff, wireframe: true, transparent: true, opacity: 0.0, depthWrite: false
  });
  const net = new T.Mesh(netGeo, netMat);
  net.position.copy(hoop.rim).add(new T.Vector3(0, -0.22, 0));
  scene.add(net);

  // 绿条完美得分冲击波光环
  const ringGeo = new T.RingGeometry(0.18, 0.29, 32);
  ringGeo.rotateX(-Math.PI / 2);
  const ringMat = new T.MeshBasicMaterial({
    color: 0x36ff7e, transparent: true, opacity: 0, side: T.DoubleSide, depthWrite: false
  });
  const ring = new T.Mesh(ringGeo, ringMat);
  ring.position.copy(hoop.rim);
  scene.add(ring);

  return {
    net, netMat, ring, ringMat,
    swishTimer: 0,
    greenTimer: 0,
    trigger(green = false) {
      this.swishTimer = 0.85;
      if (green) this.greenTimer = 0.95;
    },
    update(dt) {
      if (this.swishTimer > 0) {
        this.swishTimer = Math.max(0, this.swishTimer - dt);
        const u = 1 - this.swishTimer / 0.85;
        const w = Math.sin(u * Math.PI * 5) * (1 - u);
        net.scale.set(1 + w * 0.24, 1 - Math.sin(u * Math.PI) * 0.22, 1 + w * 0.24);
        net.rotation.z = w * 0.22;
        netMat.opacity = (1 - u) * 0.65;
      } else if (netMat.opacity > 0) {
        netMat.opacity = 0;
        net.scale.set(1, 1, 1);
        net.rotation.z = 0;
      }
      if (this.greenTimer > 0) {
        this.greenTimer = Math.max(0, this.greenTimer - dt);
        const u = 1 - this.greenTimer / 0.95;
        const s = 1 + u * 3.6;
        ring.scale.set(s, 1, s);
        ringMat.opacity = (1 - u) * 0.92;
      } else if (ringMat.opacity > 0) {
        ringMat.opacity = 0;
      }
    }
  };
}

// ----------------- 从 GLB 场景提取全部 32 个篮架与 16 片球场 -----------------
function extractCourtsAndHoops(gltf) {
  const hoops = [];
  if (!gltf?.scene) return {hoops, courts: []};
  gltf.scene.updateMatrixWorld(true);
  const {associations, json} = gltf.parser || {};

  gltf.scene.traverse(node => {
    const idx = associations?.get(node)?.nodes;
    let name = (idx !== undefined && json?.nodes?.[idx]?.name) || node.name || '';
    if (!/篮架|篮球架/.test(name)) return;
    if (hoops.some(h => h.name === name)) return;

    const m = node.matrixWorld;
    const base = new T.Vector3(0, 0, 0).applyMatrix4(m);
    const rim = new T.Vector3(0, 3.05, 1.575).applyMatrix4(m);
    const boardCenter = new T.Vector3(0, 3.42, 1.205).applyMatrix4(m);
    const normal = new T.Vector3(0, 0, 1).transformDirection(m).normalize();
    const right = new T.Vector3(1, 0, 0).transformDirection(m).normalize();

    let courtKey = '体育馆南馆 · 室内球场';
    const match = name.match(/^(.+?·[\s_]*\d+)/);
    if (match) courtKey = match[1].replace(/[\s_]+/g, ' ').replace(/\s*·\s*/g, ' · ').trim();
    else if (name.includes('南馆')) courtKey = '体育馆南馆 · 室内球场';

    hoops.push({
      id: hoops.length,
      name,
      courtKey,
      base,
      rim,
      boardCenter,
      normal,
      right,
      floorY: base.y,
      boardHalfW: 0.88,
      boardMinY: base.y + 2.90,
      boardMaxY: base.y + 3.95,
      rimRadius: RIM_R
    });
  });

  // 聚合为 16 片球场
  const byKey = new Map();
  for (const h of hoops) {
    if (!byKey.has(h.courtKey)) byKey.set(h.courtKey, []);
    byKey.get(h.courtKey).push(h);
  }
  const courts = [];
  let ci = 0;
  for (const [key, list] of byKey) {
    const center = new T.Vector3();
    for (const h of list) center.add(h.base);
    center.divideScalar(list.length);
    const floorY = list[0].floorY;
    center.y = floorY;
    const axis = list.length >= 2
      ? new T.Vector3().subVectors(list[1].base, list[0].base).setY(0).normalize()
      : list[0].normal.clone().setY(0).normalize();
    const side = new T.Vector3(-axis.z, 0, axis.x);
    courts.push({
      id: ci++,
      key,
      label: key.replace('篮球场十片', '十片篮球场'),
      center,
      floorY,
      axis,
      side,
      hoops: list
    });
  }
  return {hoops, courts};
}

// 确定性生成 12 颗默认随机刷新点（覆盖十片、露天、跑道东、体育馆南馆）
function buildSpawnList(courts) {
  const spawns = [];
  if (!courts.length) return spawns;
  const pickRandomPoint = (court, seedOffset) => {
    const a = (Math.random() * 2 - 1) * 7.5;
    const b = (Math.random() * 2 - 1) * 4.5;
    const p = court.center.clone()
      .addScaledVector(court.axis, a)
      .addScaledVector(court.side, b);
    p.y = court.floorY + BALL_R;
    return [Number(p.x.toFixed(3)), Number(p.y.toFixed(3)), Number(p.z.toFixed(3))];
  };

  // 保证核心球场区必有球：十片篮球场入口 03/04 必刷 + 其余随机 4 片（共 6 片），露天 2 片，跑道东 2 片，体育馆南馆 2 颗
  const ten = courts.filter(c => c.key.includes('篮球场十片'));
  const open = courts.filter(c => c.key.includes('露天'));
  const track = courts.filter(c => c.key.includes('跑道东'));
  const indoor = courts.filter(c => c.key.includes('南馆'));

  const chosen = [];
  const frontTen = ten.filter(c => /03|04/.test(c.key));
  const otherTen = ten.filter(c => !/03|04/.test(c.key)).sort(() => Math.random() - 0.5);
  chosen.push(...frontTen, ...otherTen.slice(0, Math.max(0, 6 - frontTen.length)));
  chosen.push(...open);
  chosen.push(...track.slice(0, 2));
  if (indoor[0]) chosen.push(indoor[0], indoor[0]);

  chosen.forEach((court, idx) => {
    spawns.push({
      id: `ball-${idx + 1}`,
      courtKey: court.key,
      home: pickRandomPoint(court, idx)
    });
  });
  return spawns;
}

// ----------------- 2K 弧形投篮条 & 转播级 HUD DOM 构建 -----------------
function create2KUI() {
  const hud = document.querySelector('#hud');
  if (!hud) return null;

  const root = document.createElement('div');
  root.id = 'bball2k';
  root.className = 'bball2k';
  root.innerHTML = `
    <!-- NBA 2K 弧形投篮条（屏幕锚定角色身侧） -->
    <div id="shotMeter2k" class="shotMeter2k" hidden>
      <svg viewBox="0 0 92 146" aria-hidden="true">
        <defs>
          <linearGradient id="meterGrad2k" x1="0" y1="1" x2="0" y2="0">
            <stop offset="0%" stop-color="#ff6b2b"/>
            <stop offset="55%" stop-color="#ffd43b"/>
            <stop offset="82%" stop-color="#51ff84"/>
            <stop offset="100%" stop-color="#ff4040"/>
          </linearGradient>
        </defs>
        <path class="meterTrack" d="M 28 134 A 86 86 0 0 0 28 12" fill="none" stroke-width="13" stroke-linecap="round"/>
        <path id="meterGreenZone" class="meterGreenZone" d="M 28 134 A 86 86 0 0 0 28 12" fill="none" stroke-width="14" stroke-linecap="butt"/>
        <path id="meterFill" class="meterFill" d="M 28 134 A 86 86 0 0 0 28 12" fill="none" stroke="url(#meterGrad2k)" stroke-width="10" stroke-linecap="round"/>
        <line id="meterSweet" class="meterSweet" x1="20" y1="30" x2="42" y2="30" stroke="#ffffff" stroke-width="2.6" stroke-linecap="round"/>
        <circle id="meterKnob" class="meterKnob" cx="28" cy="134" r="6" fill="#ffffff"/>
      </svg>
      <span id="meterLabel" class="meterLabel">JUMP SHOT</span>
    </div>

    <!-- NBA 2K 出手时机与干扰度反馈徽章 -->
    <div id="shotFeedback2k" class="shotFeedback2k" hidden>
      <strong id="shotTiming2k">EXCELLENT · 绿条完美</strong>
      <span id="shotCoverage2k">WIDE OPEN · 大空位 · 3PT</span>
    </div>

    <!-- 2K 传球目标屏幕提示 -->
    <div id="passTarget2k" class="passTarget2k" hidden>
      <kbd>右键/Q</kbd><span id="passTargetName">传球</span>
    </div>

    <!-- NBA 2K 右上角转播级技术统计卡片 -->
    <aside id="bballHud2k" class="bballHud2k" hidden aria-label="NBA 2K 街头篮球数据">
      <div class="bballHudHead">
        <span class="bballBrand">GUIGAO <b>2K</b></span>
        <span id="bballCourtName" class="bballCourtName">十片篮球场</span>
        <span id="bballGrade" class="bballGrade" data-grade="C+">C+</span>
      </div>
      <div class="bballStatsGrid">
        <div><small>PTS</small><strong id="statPts">0</strong></div>
        <div><small>FG</small><strong id="statFg">0-0</strong></div>
        <div><small>3PT</small><strong id="stat3pt">0-0</strong></div>
        <div><small>STREAK</small><strong id="statStreak">0</strong></div>
      </div>
      <div class="bballTakeoverRow">
        <span class="bballTakeoverLabel" id="bballTakeoverLabel">TAKEOVER</span>
        <div class="bballTakeoverTrack"><div id="bballTakeoverBar" style="width:0%"></div></div>
      </div>
      <div id="bballGradeFeed" class="bballGradeFeed"></div>
    </aside>

    <!-- NBA 2K 进球 / 高光大横幅 -->
    <div id="bballBanner2k" class="bballBanner2k" hidden>
      <em id="bballBannerTag">GREEN RELEASE</em>
      <strong id="bballBannerMain">3PT SWISH · +3</strong>
      <span id="bballBannerSub">空心入网</span>
    </div>

    <!-- NBA 2K 底部精简操控栏（替代默认提示） -->
    <div id="bballKeys2k" class="bballKeys2k" hidden></div>
  `;
  hud.appendChild(root);

  const meterEl = root.querySelector('#shotMeter2k');
  const meterFill = root.querySelector('#meterFill');
  const meterGreen = root.querySelector('#meterGreenZone');
  const meterSweet = root.querySelector('#meterSweet');
  const meterKnob = root.querySelector('#meterKnob');
  const meterLabel = root.querySelector('#meterLabel');

  const pathLen = meterFill.getTotalLength();
  meterFill.style.strokeDasharray = `${pathLen}`;
  meterFill.style.strokeDashoffset = `${pathLen}`;

  function setMeter({visible, x, y, value = 0, sweet = 0.78, halfWin = 0.085, label = 'JUMP SHOT', locked = false, green = false}) {
    meterEl.hidden = !visible;
    if (!visible) return;
    meterEl.style.transform = `translate(${Math.round(x)}px, ${Math.round(y)}px)`;
    meterEl.classList.toggle('green', green);
    meterEl.classList.toggle('locked', locked);
    if (meterLabel.textContent !== label) meterLabel.textContent = label;

    const v = clamp(value, 0, 1);
    meterFill.style.strokeDashoffset = `${pathLen * (1 - v)}`;

    // 绿色完美区间
    const gStart = clamp(sweet - halfWin, 0.05, 0.92) * pathLen;
    const gLen = Math.max(6, (clamp(sweet + halfWin, 0.08, 0.98) - clamp(sweet - halfWin, 0.05, 0.92)) * pathLen);
    meterGreen.style.strokeDasharray = `0 ${gStart.toFixed(1)} ${gLen.toFixed(1)} ${pathLen.toFixed(1)}`;

    // 甜点刻度线与当前指示点
    const sp = meterFill.getPointAtLength(sweet * pathLen);
    meterSweet.setAttribute('x1', (sp.x - 10).toFixed(1));
    meterSweet.setAttribute('y1', sp.y.toFixed(1));
    meterSweet.setAttribute('x2', (sp.x + 10).toFixed(1));
    meterSweet.setAttribute('y2', sp.y.toFixed(1));

    const kp = meterFill.getPointAtLength(v * pathLen);
    meterKnob.setAttribute('cx', kp.x.toFixed(1));
    meterKnob.setAttribute('cy', kp.y.toFixed(1));
  }

  let fbTimer = 0, bannerTimer = 0;
  function showFeedback(timingText, timingTone, coverageText) {
    const el = root.querySelector('#shotFeedback2k');
    const tEl = root.querySelector('#shotTiming2k');
    const cEl = root.querySelector('#shotCoverage2k');
    tEl.textContent = timingText;
    cEl.textContent = coverageText;
    el.dataset.tone = timingTone;
    el.hidden = false;
    el.classList.remove('pop');
    void el.offsetWidth;
    el.classList.add('pop');
    clearTimeout(fbTimer);
    fbTimer = setTimeout(() => { el.hidden = true; }, 1900);
  }

  function showBanner(tag, main, sub, tone = 'gold') {
    const el = root.querySelector('#bballBanner2k');
    root.querySelector('#bballBannerTag').textContent = tag;
    root.querySelector('#bballBannerMain').textContent = main;
    root.querySelector('#bballBannerSub').textContent = sub;
    el.dataset.tone = tone;
    el.hidden = false;
    el.classList.remove('show');
    void el.offsetWidth;
    el.classList.add('show');
    clearTimeout(bannerTimer);
    bannerTimer = setTimeout(() => { el.hidden = true; }, 2200);
  }

  function pushGradeFeed(text, positive = true) {
    const feed = root.querySelector('#bballGradeFeed');
    const row = document.createElement('div');
    row.className = 'gradeItem ' + (positive ? 'pos' : 'neg');
    row.textContent = text;
    feed.prepend(row);
    while (feed.children.length > 3) feed.lastElementChild.remove();
    setTimeout(() => row.remove(), 2600);
  }

  return {
    root,
    hudEl: root.querySelector('#bballHud2k'),
    keysEl: root.querySelector('#bballKeys2k'),
    passEl: root.querySelector('#passTarget2k'),
    passNameEl: root.querySelector('#passTargetName'),
    courtNameEl: root.querySelector('#bballCourtName'),
    gradeEl: root.querySelector('#bballGrade'),
    statPtsEl: root.querySelector('#statPts'),
    statFgEl: root.querySelector('#statFg'),
    stat3ptEl: root.querySelector('#stat3pt'),
    statStreakEl: root.querySelector('#statStreak'),
    takeoverBarEl: root.querySelector('#bballTakeoverBar'),
    takeoverLabelEl: root.querySelector('#bballTakeoverLabel'),
    setMeter,
    showFeedback,
    showBanner,
    pushGradeFeed
  };
}

// ----------------- 精确抛物线初速求解（严格补偿空气阻力 DRAG_K，落点误差 < 4mm！） -----------------
function solveArcVelocity(from, to, peakClearance = 1.18) {
  const dx = to.x - from.x;
  const dz = to.z - from.z;
  const dist = Math.hypot(dx, dz);
  const peakY = Math.max(from.y, to.y) + clamp(peakClearance + dist * 0.145, 0.78, 3.8);
  const h1 = Math.max(0.28, peakY - from.y);
  const h2 = Math.max(0.22, peakY - to.y);
  const tUp = Math.sqrt((2 * h1) / GRAVITY);
  const tDown = Math.sqrt((2 * h2) / GRAVITY);
  const totalT = Math.max(0.32, tUp + tDown);
  const decayFactor = DRAG_K > 1e-4 ? (1 - Math.exp(-DRAG_K * totalT)) / DRAG_K : totalT;
  return new T.Vector3(dx / decayFactor, GRAVITY * tUp, dz / decayFactor);
}

// ----------------- 篮球系统主入口 -----------------
export function createBasketball(tour, gltf, notify) {
  const {scene, ground, camera} = tour;
  const audio = new CourtAudio();
  const {hoops, courts} = extractCourtsAndHoops(gltf);
  const hoopFX = hoops.map(h => createHoopFX(scene, h));
  const ui = create2KUI();

  const ballGroup = new T.Group();
  ballGroup.name = 'BasketballSystem';
  scene.add(ballGroup);

  const {map: ballMap, bumpMap: ballBump} = createBasketballTextures();
  const ballGeo = new T.SphereGeometry(BALL_R, 28, 22);
  const ballMat = new T.MeshStandardMaterial({
    map: ballMap, bumpMap: ballBump, bumpScale: 0.008, roughness: 0.62, metalness: 0.04
  });
  const shadowGeo = new T.CircleGeometry(BALL_R * 1.25, 20);
  shadowGeo.rotateX(-Math.PI / 2);
  const shadowMat = new T.MeshBasicMaterial({color: 0x000000, transparent: true, opacity: 0.34, depthWrite: false});
  const beaconGeo = new T.RingGeometry(0.24, 0.34, 28);
  beaconGeo.rotateX(-Math.PI / 2);
  const beaconMat = new T.MeshBasicMaterial({
    color: 0xffa938, transparent: true, opacity: 0.62, side: T.DoubleSide, depthWrite: false
  });

  // 2K 脚环（本地玩家 + 目标队友）
  const selfRing = createPlayerRing();
  const targetRing = createPlayerRing();
  ballGroup.add(selfRing.mesh, targetRing.mesh);

  const balls = new Map();
  let heldBallId = null;
  let lastKeysMode = '';

  // 2K 玩家竞技状态
  const stats = {
    pts: 0, fgm: 0, fga: 0, tpm: 0, tpa: 0, streak: 0,
    steals: 0, blocks: 0, rebounds: 0, assists: 0,
    gradeScore: 2.2 // 0..6 对应 C- .. A+
  };
  const GRADES = ['D', 'C-', 'C', 'C+', 'B-', 'B', 'B+', 'A-', 'A', 'A+'];

  const state = {
    stamina: 1.0,
    takeover: 0.0,
    hotTimer: 0.0,
    greenPulse: 0.0,
    handSide: 1, // 1=右手, -1=左手
    dribbleU: 0, // 0..1 严格锁相运球周期 (0=贴掌, 0.5=触地瞬间, 1=回掌)
    dribbleBounceHit: false,
    // 2K 招牌花式运球状态（cross | behind | spin）
    moveKind: '',
    moveTimer: 0,
    moveDur: 0.34,
    moveCooldown: 0,
    moveDir: new T.Vector3(),
    moveBaseYaw: 0,
    spinSign: 1,
    speedBoostTimer: 0, // 2K 过人后第一步爆发加速（Speed Boost）
    stepbackTimer: 0,
    stepbackDir: new T.Vector3(),
    input: {f: 0, r: 0, shift: false},
    pumpTimer: 0,
    stealTimer: 0,
    stealCooldown: 0,
    blockTimer: 0,
    followThrough: 0,
    defending: false,
    // 投篮蓄力状态
    charging: false,
    chargeBy: null,
    chargeTime: 0,
    chargeVal: 0,
    chargeSweet: 0.78,
    chargeHalfWin: 0.105,
    chargeHoop: null,
    chargeType: 'jump', // 'jump' | 'stepback' | 'layup' | 'euro' | 'dunk' | 'free'
    chargeCoverage: 'WIDE OPEN · 空位',
    chargeLockTimer: 0,
    chargeLockGreen: false,
    chargeLockVal: 0,
    chargeLockSweet: 0.78,
    chargeLockWin: 0.105,
    chargeLockLabel: 'JUMP SHOT',
    // 2K 战斧暴扣 / 三步上篮 / 欧洲步滑翔终结动画
    driveAnim: null, // {kind:'dunk'|'layup'|'euro', hoop, ballId, t, dur, startPos, targetPos, sideVec, euroSign, green, scored, released}
    nearHoopInfo: null,
    // 相机微震
    camShake: 0,
    // 最近所在球场
    activeCourt: null,
    nearBall: null,
    nearHolder: null,
    passTarget: null,
    lastInteractAt: 0,
    network: null
  };

  function selfId() { return state.network?.id?.() || 'local'; }

  function addGrade(delta, label) {
    stats.gradeScore = clamp(stats.gradeScore + delta, 0, GRADES.length - 1);
    const g = GRADES[Math.round(stats.gradeScore)];
    if (ui) {
      ui.gradeEl.textContent = g;
      ui.gradeEl.dataset.grade = g;
      if (label) ui.pushGradeFeed(label, delta >= 0);
    }
  }

  function addTakeover(amount) {
    state.takeover = clamp(state.takeover + amount, 0, 1);
    if (state.takeover >= 1 && state.hotTimer <= 0) {
      state.hotTimer = 28;
      ui?.showBanner('TAKEOVER ACTIVATED', '🔥 主宰降临 · 手感火热', '投篮绿区加宽 · 运球更凌厉', 'hot');
      addGrade(0.45, '+ 开启主宰模式');
    }
  }

  function syncStatsUI() {
    if (!ui) return;
    ui.statPtsEl.textContent = String(stats.pts);
    ui.statFgEl.textContent = `${stats.fgm}-${stats.fga}`;
    ui.stat3ptEl.textContent = `${stats.tpm}-${stats.tpa}`;
    ui.statStreakEl.textContent = String(stats.streak);
    const hot = state.hotTimer > 0;
    const pct = Math.round((hot ? state.hotTimer / 28 : state.takeover) * 100);
    ui.takeoverBarEl.style.width = `${pct}%`;
    ui.takeoverBarEl.classList.toggle('hot', hot);
    ui.takeoverLabelEl.textContent = hot ? '🔥 ON FIRE' : 'TAKEOVER';
  }

  // ----------------- 篮球实体管理 -----------------
  function createBallEntity(spec) {
    if (balls.has(spec.id)) return balls.get(spec.id);
    const mesh = new T.Mesh(ballGeo, ballMat);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    const shadow = new T.Mesh(shadowGeo, shadowMat);
    const beacon = new T.Mesh(beaconGeo, beaconMat);
    beacon.renderOrder = 5;
    ballGroup.add(mesh, shadow, beacon);

    const home = new T.Vector3(...(spec.home || spec.p || [-246.8, 0.17, -247.8]));
    const pos = new T.Vector3(...(spec.p || spec.home || [-246.8, 0.17, -247.8]));
    const vel = new T.Vector3(...(spec.v || [0, 0, 0]));
    const spin = new T.Vector3(...(spec.spin || [0, 0, 0]));

    const b = {
      id: spec.id,
      courtKey: spec.courtKey || '',
      home,
      mesh,
      shadow,
      beacon,
      state: spec.state || 'free', // 'free' | 'held' | 'flight'
      holder: spec.holder || null,
      pos,
      vel,
      spin,
      prevY: pos.y,
      prevPos: pos.clone(),
      shooter: spec.shooter || null,
      passFrom: spec.passFrom || null,
      passFromAt: spec.passFromAt || 0,
      passTo: spec.passTo || null,
      targetHoop: spec.targetHoop ?? -1,
      green: !!spec.green,
      shotType: spec.shotType || 'jump',
      shotFrom3pt: !!spec.shotFrom3pt,
      rimTouched: false,
      boardTouched: false,
      forceMiss: false,
      scored: false,
      scoredAt: 0,
      flightTime: 0,
      idleTime: 0,
      restReported: true
    };
    mesh.position.copy(pos);
    balls.set(b.id, b);
    return b;
  }

  function clearBalls() {
    for (const b of balls.values()) {
      ballGroup.remove(b.mesh, b.shadow, b.beacon);
    }
    balls.clear();
    heldBallId = null;
    state.charging = false;
    state.driveAnim = null;
  }

  function spawnLocalBalls() {
    clearBalls();
    const list = buildSpawnList(courts);
    for (const spec of list) createBallEntity(spec);
  }
  spawnLocalBalls();

  // ----------------- 辅助查询：球场、篮筐、防守干扰、队友 -----------------
  function findCourtAt(x, y, z, pad = 6.5) {
    let best = null, bestD = Infinity;
    for (const c of courts) {
      if (Math.abs(y - c.floorY) > 4.2) continue;
      const dx = x - c.center.x, dz = z - c.center.z;
      const along = Math.abs(dx * c.axis.x + dz * c.axis.z);
      const across = Math.abs(dx * c.side.x + dz * c.side.z);
      if (along <= 15.5 + pad && across <= 8.5 + pad) {
        const d = Math.hypot(dx, dz);
        if (d < bestD) { bestD = d; best = c; }
      }
    }
    return best;
  }

  function findBestHoop(pos, lookDir, maxDist = MAX_SHOOT_DIST) {
    let best = null, bestScore = -Infinity;
    for (const h of hoops) {
      if (Math.abs(pos.y - h.floorY) > 4.0) continue;
      const dx = h.rim.x - pos.x, dz = h.rim.z - pos.z;
      const d = Math.hypot(dx, dz);
      if (d > maxDist || d < 0.35) continue;
      const dot = (dx * lookDir.x + dz * lookDir.z) / d;
      if (dot < 0.28 && d > 4.2) continue;
      // 尽量瞄准篮筐正面半场（防止背篮板硬吸）
      const frontDot = ((pos.x - h.boardCenter.x) * h.normal.x + (pos.z - h.boardCenter.z) * h.normal.z);
      if (frontDot < -0.6) continue;
      const score = dot * 2.2 - d * 0.08;
      if (score > bestScore) { bestScore = score; best = {hoop: h, dist: d, dot}; }
    }
    return best;
  }

  function getRemotePeers() {
    return state.network?.basketballPeers?.() || [];
  }

  function computeContest(pos, hoop) {
    const peers = getRemotePeers();
    if (!peers.length) return {factor: 0, label: 'WIDE OPEN · 大空位'};
    let worst = 0;
    const toHoopX = hoop ? hoop.rim.x - pos.x : Math.sin(tour.yaw);
    const toHoopZ = hoop ? hoop.rim.z - pos.z : -Math.cos(tour.yaw);
    const len = Math.max(0.01, Math.hypot(toHoopX, toHoopZ));
    const fx = toHoopX / len, fz = toHoopZ / len;
    for (const peer of peers) {
      if (peer.id === selfId()) continue;
      const dx = peer.p[0] - pos.x, dz = peer.p[2] - pos.z, dy = Math.abs(peer.p[1] - pos.y);
      if (dy > 2.4) continue;
      const d = Math.hypot(dx, dz);
      if (d > 3.2) continue;
      const ahead = (dx * fx + dz * fz) / Math.max(0.1, d);
      if (ahead < -0.1) continue;
      let c = clamp(1 - (d - 0.8) / 2.2, 0, 1);
      if (peer.defending || !peer.grounded) c = clamp(c * 1.35, 0, 1);
      if (c > worst) worst = c;
    }
    if (worst < 0.22) return {factor: worst, label: 'WIDE OPEN · 大空位'};
    if (worst < 0.58) return {factor: worst, label: 'OPEN · 轻度干扰'};
    return {factor: worst, label: 'CONTESTED · 紧逼防守'};
  }

  function findPassTarget(pos, lookDir) {
    const peers = getRemotePeers();
    let best = null, bestScore = -Infinity;
    for (const peer of peers) {
      if (peer.id === selfId()) continue;
      const dx = peer.p[0] - pos.x, dz = peer.p[2] - pos.z, dy = Math.abs(peer.p[1] - pos.y);
      if (dy > 4.0) continue;
      const d = Math.hypot(dx, dz);
      if (d < 1.2 || d > 28) continue;
      const dot = (dx * lookDir.x + dz * lookDir.z) / d;
      if (dot < 0.45) continue;
      const score = dot * 3.0 - d * 0.04;
      if (score > bestScore) { bestScore = score; best = peer; }
    }
    return best;
  }

  function getHeldBall() {
    if (!heldBallId) return null;
    const b = balls.get(heldBallId);
    if (!b || b.state !== 'held' || b.holder !== selfId()) {
      heldBallId = null;
      return null;
    }
    return b;
  }

  // ----------------- 玩家交互动作 API -----------------
  function isHolding() { return !!getHeldBall(); }
  function isActiveUI() {
    return isHolding() || !!state.activeCourt || !!state.nearBall || !!state.driveAnim;
  }

  function pickupLocal(b) {
    const prev = getHeldBall();
    if (prev && prev.id !== b.id) dropBall(true);
    b.state = 'held';
    b.holder = selfId();
    b.vel.set(0, 0, 0);
    b.spin.set(0, 0, 0);
    b.scored = false;
    b.restReported = true;
    heldBallId = b.id;
    state.lastInteractAt = performance.now();
    // 判断是否为摘下篮板
    if (b.flightTime > 0.25 && (b.rimTouched || b.boardTouched) && !b.scored && b.pos.y > tour.player.y + 0.9) {
      stats.rebounds++;
      addTakeover(0.18);
      addGrade(0.28, '+ 保护篮板 REBOUND');
      ui?.showBanner('REBOUND', '摘下篮板！', '快速推进反击', 'blue');
    }
    audio.bounce(0.55);
  }

  function tryPickupOrSteal() {
    audio.unlock();
    const p = tour.player;
    if (!p || p.flying || p.skating) return false;
    if (isHolding()) return false;

    // 1. 优先抢断附近持球人（联机核心）
    if (state.nearHolder && state.stealCooldown <= 0) {
      const target = state.nearHolder;
      state.stealTimer = 0.32;
      state.stealCooldown = 1.05;
      audio.slap();
      if (state.network?.connected) {
        state.network.ballSteal(target.ballId, target.peer.id);
      }
      return true;
    }

    // 2. 拾取附近自由球或低速飞球
    if (state.nearBall) {
      const b = state.nearBall;
      if (state.network?.connected) {
        state.network.ballPickup(b.id, [p.x, p.viewY, p.z]);
      } else {
        pickupLocal(b);
      }
      return true;
    }
    return false;
  }

  function dropBall(silent = false) {
    const b = getHeldBall();
    if (!b) return false;
    state.charging = false;
    state.chargeBy = null;
    state.driveAnim = null;
    const p = tour.player;
    const fx = Math.sin(tour.heading), fz = -Math.cos(tour.heading);
    b.state = 'free';
    b.holder = null;
    b.pos.set(p.x + fx * 0.52, p.viewY + 0.95, p.z + fz * 0.52);
    b.vel.set(fx * 2.1, 0.8, fz * 2.1);
    b.spin.set(-fz * 5, 0, fx * 5);
    b.flightTime = 0;
    b.idleTime = 0;
    b.restReported = false;
    heldBallId = null;
    if (!silent) audio.bounce(0.4);
    if (state.network?.connected) {
      state.network.ballDrop(b.id, b.pos.toArray(), b.vel.toArray());
    }
    return true;
  }

  function triggerCrossover() {
    const b = getHeldBall();
    if (!b || state.charging || state.driveAnim || state.moveCooldown > 0) return false;
    const p = tour.player;
    if (!p.grounded) return false;
    audio.unlock();
    const {f, r} = state.input;
    const yaw = tour.yaw;
    const fx = Math.sin(yaw), fz = -Math.cos(yaw);
    const rx = Math.cos(yaw), rz = Math.sin(yaw);

    // 严格模仿 NBA 2K Pro Stick 方向组合技：
    // W + C = 360° 转身过人 (Spin Move)
    // S + C = 背后运球急停回拉 (Behind-the-Back Escape)
    // A/D + C 或原地 C = 体前大幅度变向过人 (Killer Crossover)
    state.handSide *= -1;
    state.stamina = Math.max(0.05, state.stamina - 0.11);
    state.speedBoostTimer = 0.72; // 过人后第一步 2K 爆发加速！

    if (f > 0.2) {
      state.moveKind = 'spin';
      state.moveDur = 0.44;
      state.moveTimer = 0.44;
      state.moveCooldown = 0.56;
      state.moveBaseYaw = tour.heading;
      state.spinSign = r !== 0 ? Math.sign(r) : state.handSide;
      state.moveDir.set(fx * 0.90 + rx * state.spinSign * 0.45, 0, fz * 0.90 + rz * state.spinSign * 0.45).normalize();
      ui?.showFeedback('SPIN MOVE · 360° 转身过人', 'fake', '顺势切入内线 · Shift+投篮暴扣');
      audio.squeak(1.06);
      setTimeout(() => audio.bounce(0.75), 140);
    } else if (f < -0.2) {
      state.moveKind = 'behind';
      state.moveDur = 0.36;
      state.moveTimer = 0.36;
      state.moveCooldown = 0.48;
      const side = r !== 0 ? Math.sign(r) : state.handSide;
      state.moveDir.set(-fx * 0.82 + rx * side * 0.58, 0, -fz * 0.82 + rz * side * 0.58).normalize();
      ui?.showFeedback('BEHIND THE BACK · 背后运球回拉', 'fake', '瞬间拉开空间 · 干拔跳投');
      audio.squeak(0.92);
      setTimeout(() => audio.bounce(0.78), 95);
    } else {
      state.moveKind = 'cross';
      state.moveDur = 0.34;
      state.moveTimer = 0.34;
      state.moveCooldown = 0.44;
      const side = r !== 0 ? Math.sign(r) : state.handSide;
      state.moveDir.set(fx * 0.42 + rx * side * 0.91, 0, fz * 0.42 + rz * side * 0.91).normalize();
      ui?.showFeedback('KILLER CROSSOVER · 体前大变向', 'fake', '第一步加速突破！');
      audio.squeak(1.0 + Math.random() * 0.14);
      setTimeout(() => audio.bounce(0.82), 85);
    }
    return true;
  }

  function triggerPass() {
    const b = getHeldBall();
    if (!b || state.charging || state.driveAnim) return false;
    audio.unlock();
    const p = tour.player;
    const lookDir = _v1.set(Math.sin(tour.yaw), 0, -Math.cos(tour.yaw)).normalize();
    const origin = new T.Vector3(p.x + lookDir.x * 0.45, p.viewY + 1.28, p.z + lookDir.z * 0.45);
    const target = state.passTarget || findPassTarget(origin, lookDir);

    let vel;
    let passTo = null;
    if (target) {
      passTo = target.id;
      const dst = new T.Vector3(target.p[0], target.p[1] + 1.18, target.p[2]);
      const dist = origin.distanceTo(dst);
      const t = clamp(dist / 15.5, 0.22, 1.05);
      vel = new T.Vector3(
        (dst.x - origin.x) / t,
        (dst.y - origin.y + 0.5 * GRAVITY * t * t) / t,
        (dst.z - origin.z) / t
      );
      notify?.(`传球给 ${target.name}`, 1100);
    } else {
      // 单人/空位击地传球或平直传球
      const pitch = clamp(tour.pitch, -0.35, 0.55);
      const cp = Math.cos(pitch), sp = Math.sin(pitch);
      vel = new T.Vector3(lookDir.x * cp * 12.2, sp * 12.2 + 2.4, lookDir.z * cp * 12.2);
    }

    b.state = 'flight';
    b.holder = null;
    b.pos.copy(origin);
    b.vel.copy(vel);
    b.spin.set(-lookDir.z * 11, 0, lookDir.x * 11);
    b.shooter = selfId();
    b.passFrom = selfId();
    b.passFromAt = performance.now();
    b.passTo = passTo;
    b.targetHoop = -1;
    b.green = false;
    b.shotType = 'pass';
    b.rimTouched = false;
    b.boardTouched = false;
    b.scored = false;
    b.flightTime = 0;
    b.idleTime = 0;
    b.restReported = false;
    heldBallId = null;
    state.followThrough = 0.26;
    audio.pass();

    if (state.network?.connected) {
      state.network.ballLaunch({
        ballId: b.id, kind: 'pass', p: b.pos.toArray(), v: b.vel.toArray(),
        spin: b.spin.toArray(), targetHoop: -1, green: false, shotType: 'pass', passTo
      });
    }
    return true;
  }

  function startShotCharge(code) {
    const b = getHeldBall();
    if (!b || state.charging || state.driveAnim) return false;
    audio.unlock();
    const p = tour.player;
    const lookDir = _v1.set(Math.sin(tour.yaw), 0, -Math.cos(tour.yaw)).normalize();
    const pos = _v2.set(p.x, p.viewY, p.z);
    const hit = findBestHoop(pos, lookDir);
    const speed = Math.hypot(p.vx || 0, p.vz || 0);
    const {f, r, shift} = state.input;

    let shotType = 'free';
    let hoop = null;
    let sweet = 0.76;
    let halfWin = 0.108;
    let coverage = {factor: 0, label: 'FREE THROW · 自由抛投'};

    if (hit) {
      hoop = hit.hoop;
      const dist = hit.dist;
      coverage = computeContest(pos, hoop);
      const is3pt = dist >= THREE_PT_R;
      const hotBonus = state.hotTimer > 0 ? 0.030 : 0;
      const stamPenalty = state.stamina < 0.20 ? 0.022 : 0;

      // 1. 禁区战斧暴扣 / 篮下站扣（<= 6.2m + 按住 Shift 立刻发动 2K 滑翔暴扣，需卡准空中绿条！）
      if (dist <= 6.2 && shift && !tour.avatar.isFrog) {
        shotType = 'dunk';
        sweet = 0.72;
        halfWin = clamp(0.105 + hotBonus - coverage.factor * 0.032, 0.055, 0.13);
        coverage.label = `${coverage.label} · SLAM DUNK`;
        beginDriveFinish('dunk', b, hoop, code, sweet, halfWin, coverage.label);
        return true;
      }

      // 2. 禁区欧洲步上篮（<= 5.8m + 按住 A/D 且未按 Shift）
      if (dist <= 5.8 && Math.abs(r) > 0.2) {
        shotType = 'euro';
        sweet = 0.73;
        halfWin = clamp(0.10 + hotBonus - coverage.factor * 0.032, 0.05, 0.125);
        coverage.label = `${coverage.label} · EURO-STEP`;
        beginDriveFinish('euro', b, hoop, code, sweet, halfWin, coverage.label);
        return true;
      }

      // 3. 禁区三步飞身上篮（<= 5.6m 未按 Shift）
      if (dist <= 5.6) {
        shotType = 'layup';
        sweet = 0.73;
        halfWin = clamp(0.10 + hotBonus - coverage.factor * 0.032, 0.05, 0.125);
        coverage.label = `${coverage.label} · LAYUP`;
        beginDriveFinish('layup', b, hoop, code, sweet, halfWin, coverage.label);
        return true;
      }

      // 4. 中远距离后撤步后仰跳投（按住 S + 投篮）
      if (f < -0.2 && p.grounded) {
        shotType = 'stepback';
        sweet = 0.77;
        halfWin = clamp((is3pt ? 0.060 : 0.068) + hotBonus - coverage.factor * 0.028, 0.032, 0.092);
        const awayX = p.x - hoop.rim.x, awayZ = p.z - hoop.rim.z;
        const al = Math.max(0.01, Math.hypot(awayX, awayZ));
        state.stepbackDir.set(awayX / al, 0, awayZ / al);
        state.stepbackTimer = 0.24;
        audio.squeak(1.08);
        coverage.label = `${coverage.label} · STEP-BACK ${is3pt ? '3PT' : '2PT'}`;
      } else {
        // 5. 标准定点 / 急停跳投（纯正 NBA 2K Green-or-Miss 绿窗宽度）
        shotType = 'jump';
        sweet = is3pt ? 0.78 : 0.76;
        const distPen = clamp((dist - 5.0) * 0.0018, 0, 0.018);
        const movePen = speed > 3.0 ? 0.008 : 0;
        halfWin = clamp((is3pt ? 0.064 : 0.074) + hotBonus - distPen - movePen - coverage.factor * 0.032 - stamPenalty, 0.034, 0.098);
        coverage.label = `${coverage.label} · ${is3pt ? '3PT' : '2PT'}`;
      }
    }

    state.charging = true;
    state.chargeBy = code;
    state.chargeTime = 0;
    state.chargeVal = 0;
    state.chargeSweet = sweet;
    state.chargeHalfWin = halfWin;
    state.chargeHoop = hoop;
    state.chargeType = shotType;
    state.chargeCoverage = coverage.label;
    return true;
  }

  // 启动 2K 滑翔暴扣 / 三步上篮 / 欧洲步上篮（空中附带 2K Skill Meter，松手卡绿条或自动完赛！）
  function beginDriveFinish(kind, b, hoop, code, sweet, halfWin, coverageLabel) {
    const p = tour.player;
    const startPos = new T.Vector3(p.x, p.y, p.z);
    const toRim = new T.Vector3(hoop.rim.x - p.x, 0, hoop.rim.z - p.z);
    const dist = Math.max(0.5, toRim.length());
    toRim.divideScalar(dist);
    const sideVec = new T.Vector3(-toRim.z, 0, toRim.x);
    const euroSign = state.input.r !== 0 ? Math.sign(state.input.r) : 1;

    // 暴扣落点紧贴篮圈正下方前沿，上篮/欧洲步落点在篮筐右侧翼方便柔和挑篮
    const targetPos = hoop.rim.clone();
    if (kind === 'dunk') {
      targetPos.addScaledVector(hoop.normal, 0.44);
    } else {
      targetPos.addScaledVector(hoop.normal, 0.72).addScaledVector(sideVec, 0.58 * euroSign);
    }
    targetPos.y = hoop.floorY;

    tour.heading = Math.atan2(hoop.rim.x - p.x, -(hoop.rim.z - p.z));
    const dur = kind === 'dunk' ? clamp(0.42 + dist * 0.045, 0.46, 0.68)
      : kind === 'euro' ? clamp(0.56 + dist * 0.045, 0.60, 0.80)
      : clamp(0.46 + dist * 0.042, 0.50, 0.70);

    state.charging = true;
    state.chargeBy = code;
    state.chargeTime = 0;
    state.chargeVal = 0;
    state.chargeSweet = sweet;
    state.chargeHalfWin = halfWin;
    state.chargeHoop = hoop;
    state.chargeType = kind;
    state.chargeCoverage = coverageLabel;

    state.driveAnim = {
      kind, hoop, ballId: b.id, t: 0, dur,
      startPos, targetPos, sideVec, euroSign,
      green: false, timingJudged: false, scored: false
    };
    stats.fga++;
    audio.squeak(kind === 'dunk' ? 0.9 : 1.05);
  }

  function releaseShotCharge(code) {
    if (!state.charging || (code && state.chargeBy !== code)) return false;

    // 2K 空中扣篮 / 欧洲步 / 上篮滑翔：严格按绿条判定是否终结命中！
    if (state.driveAnim) {
      const d = state.driveAnim;
      const diff = state.chargeVal - state.chargeSweet;
      const absErr = Math.abs(diff);
      const isGreen = absErr <= state.chargeHalfWin;
      const isSlight = !isGreen && absErr <= state.chargeHalfWin * 1.65;
      d.green = isGreen;
      d.timingJudged = true;
      state.chargeLockTimer = 0.65;
      state.chargeLockGreen = isGreen;
      state.chargeLockVal = state.chargeVal;
      state.chargeLockSweet = state.chargeSweet;
      state.chargeLockWin = state.chargeHalfWin;
      state.chargeLockLabel = d.kind === 'dunk' ? 'SLAM DUNK' : d.kind === 'euro' ? 'EURO-STEP' : 'LAYUP';
      if (isGreen) {
        state.greenPulse = 1.0;
        audio.greenRelease();
        ui?.showFeedback('EXCELLENT · 绿条终结', 'green', state.chargeCoverage);
      } else if (isSlight) {
        ui?.showFeedback(diff < 0 ? 'SLIGHTLY EARLY · 稍早打铁' : 'SLIGHTLY LATE · 稍晚打铁', 'slight', state.chargeCoverage);
      } else {
        ui?.showFeedback(diff < 0 ? 'VERY EARLY · 过早扣飞' : 'VERY LATE · 过晚扣飞', 'bad', state.chargeCoverage);
      }
      state.charging = false;
      state.chargeBy = null;
      return true;
    }

    const b = getHeldBall();
    const holdDur = state.chargeTime;
    const val = state.chargeVal;
    const sweet = state.chargeSweet;
    const halfWin = state.chargeHalfWin;
    const hoop = state.chargeHoop;
    const shotType = state.chargeType;
    const coverage = state.chargeCoverage;

    state.charging = false;
    state.chargeBy = null;
    if (!b) return false;

    // 极短轻点 = NBA 2K 假动作点飞（Pump Fake）
    if (holdDur < 0.145 && hoop) {
      state.pumpTimer = 0.34;
      audio.squeak(1.12);
      ui?.showFeedback('PUMP FAKE · 投篮假动作', 'fake', '晃起防守人');
      return true;
    }

    const p = tour.player;
    const diff = val - sweet;
    const absErr = Math.abs(diff);
    const isGreen = !!hoop && absErr <= halfWin;
    const isSlight = !!hoop && !isGreen && absErr <= halfWin * 2.25;

    // 锁定 2K 投篮条显示 0.65s
    state.chargeLockTimer = 0.65;
    state.chargeLockGreen = isGreen;
    state.chargeLockVal = val;
    state.chargeLockSweet = sweet;
    state.chargeLockWin = halfWin;
    state.chargeLockLabel = shotType === 'stepback' ? 'STEP-BACK' : hoop ? 'JUMP SHOT' : 'FREE SHOT';

    if (hoop) {
      if (isGreen) {
        state.greenPulse = 1.0;
        audio.greenRelease();
        ui?.showFeedback('EXCELLENT · 绿条完美', 'green', coverage);
      } else if (isSlight) {
        ui?.showFeedback(diff < 0 ? 'SLIGHTLY EARLY · 稍早' : 'SLIGHTLY LATE · 稍晚', 'slight', coverage);
      } else {
        ui?.showFeedback(diff < 0 ? 'VERY EARLY · 过早' : 'VERY LATE · 过晚', 'bad', coverage);
      }
    }

    // 起跳干拔跳投 / 后撤步后仰跳投
    if (p.grounded && hoop) {
      p.vy = shotType === 'stepback' ? 4.2 : 3.9;
      p.grounded = false;
    }

    // 投篮出手原点直接取当前双手掌心真实持球位置
    const yaw = hoop ? Math.atan2(hoop.rim.x - p.x, -(hoop.rim.z - p.z)) : tour.yaw;
    tour.heading = yaw;
    const fx = Math.sin(yaw), fz = -Math.cos(yaw);
    const origin = b.pos.clone();
    origin.y = Math.max(origin.y, p.viewY + (tour.avatar.isFrog ? 1.15 : 1.72));

    let vel;
    let from3pt = false;
    if (hoop) {
      const dist = Math.hypot(hoop.rim.x - p.x, hoop.rim.z - p.z);
      from3pt = dist >= THREE_PT_R;
      stats.fga++;
      if (from3pt) stats.tpa++;

      const aim = hoop.rim.clone();
      aim.y += 0.04;
      let forceMiss = false;
      if (!isGreen) {
        // 严格 NBA 2K Green-or-Miss 机制：
        // - 过早 / 过晚：100% 必打铁（绝不会打板正中反弹误进！）
        // - 稍早 / 稍晚：90% 打铁弹框，仅 10% 极微运气颠进
        const luckyRoll = isSlight && Math.random() < 0.10;
        if (luckyRoll) {
          aim.addScaledVector(hoop.right, (Math.random() > 0.5 ? 1 : -1) * 0.13);
          aim.addScaledVector(hoop.normal, diff < 0 ? 0.09 : -0.09);
        } else {
          forceMiss = true;
          const sideSign = Math.random() > 0.5 ? 1 : -1;
          if (diff < 0) {
            // 偏早/过早：短球砸在篮圈前沿外侧
            const shortOff = isSlight ? (0.245 + Math.random() * 0.04) : (0.30 + Math.random() * 0.14);
            aim.addScaledVector(hoop.normal, shortOff);
            aim.addScaledVector(hoop.right, sideSign * (isSlight ? 0.11 : 0.20 + Math.random() * 0.12));
          } else {
            // 偏晚/过晚：斜砸篮圈侧后外沿或篮板侧翼（禁止正对篮板正中垂直弹回篮心！）
            const sideOff = isSlight ? (0.255 + Math.random() * 0.05) : (0.32 + Math.random() * 0.16);
            aim.addScaledVector(hoop.right, sideSign * sideOff);
            aim.addScaledVector(hoop.normal, -(0.14 + Math.random() * 0.14));
          }
        }
      }
      const arcClear = from3pt ? 1.52 : 1.18;
      vel = solveArcVelocity(origin, aim, arcClear);
    } else {
      const pitch = clamp(tour.pitch + 0.24, -0.25, 1.05);
      const power = lerp(6.8, 15.8, val);
      vel = new T.Vector3(
        Math.sin(tour.yaw) * Math.cos(pitch) * power,
        Math.sin(pitch) * power + 2.2,
        -Math.cos(tour.yaw) * Math.cos(pitch) * power
      );
    }

    launchBall(b, {
      origin, vel,
      spin: new T.Vector3(-fz * 14, 0, fx * 14),
      targetHoop: hoop ? hoop.id : -1,
      green: isGreen,
      forceMiss,
      shotType,
      from3pt
    });
    return true;
  }

  function launchBall(b, {origin, vel, spin, targetHoop, green, forceMiss = false, shotType, from3pt}) {
    b.state = 'flight';
    b.holder = null;
    b.pos.copy(origin);
    b.prevPos.copy(origin);
    b.prevY = origin.y;
    b.vel.copy(vel);
    b.spin.copy(spin);
    b.shooter = selfId();
    b.targetHoop = targetHoop;
    b.green = green;
    b.forceMiss = !!forceMiss;
    b.shotType = shotType;
    b.shotFrom3pt = !!from3pt;
    b.passTo = null;
    b.rimTouched = false;
    b.boardTouched = false;
    b.scored = false;
    b.flightTime = 0;
    b.idleTime = 0;
    b.restReported = false;
    heldBallId = null;
    state.followThrough = 0.45;
    audio.pass();

    if (state.network?.connected) {
      state.network.ballLaunch({
        ballId: b.id, kind: 'shoot',
        p: b.pos.toArray(), v: b.vel.toArray(), spin: b.spin.toArray(),
        targetHoop, green, forceMiss: !!forceMiss, shotType, from3pt: !!from3pt
      });
    }
  }

  function tryBlockOrReboundOnJump() {
    const p = tour.player;
    if (!p || isHolding()) return false;
    state.blockTimer = 0.42;
    const myPos = _v1.set(p.x, p.viewY + 1.55, p.z);

    for (const b of balls.values()) {
      if (b.state !== 'flight') continue;
      if (b.shooter === selfId() && b.flightTime < 0.35) continue;
      const d = b.pos.distanceTo(myPos);
      if (d > 2.35) continue;

      // 上升期/刚出手：钉板封盖 SWAT BLOCK!
      if (b.vel.y > -1.2 && b.flightTime < 0.95 && b.shooter !== selfId()) {
        const away = _v2.subVectors(b.pos, myPos).setY(0.35).normalize();
        b.vel.copy(away).multiplyScalar(7.5);
        b.green = false;
        b.targetHoop = -1;
        b.rimTouched = true;
        stats.blocks++;
        addTakeover(0.28);
        addGrade(0.45, '+ 钉板大帽 BLOCK');
        audio.slap();
        ui?.showBanner('SWAT BLOCK!', '钉板封盖！', '强硬守护禁区', 'blue');
        if (state.network?.connected) {
          state.network.ballBlock(b.id, b.pos.toArray(), b.vel.toArray());
        }
        return true;
      }

      // 下落期 / 弹框后：空中摘板 REBOUND!
      if (b.vel.y <= -0.2 && !b.scored) {
        if (state.network?.connected) {
          state.network.ballPickup(b.id, [p.x, p.viewY, p.z]);
        } else {
          pickupLocal(b);
        }
        return true;
      }
    }
    return false;
  }

  // ----------------- 物理碰撞：地面、墙体、32 个真实篮板 & 篮圈 -----------------
  function handleScore(b, hoop, fromNetwork = false, info = null) {
    if (b.scored && performance.now() - b.scoredAt < 1400) return;
    b.scored = true;
    b.scoredAt = performance.now();

    const points = info?.points ?? (b.shotFrom3pt ? 3 : 2);
    const swish = info?.swish ?? (!b.rimTouched && !b.boardTouched);
    const green = info?.green ?? b.green;
    const shotType = info?.shotType ?? b.shotType;
    const shooterId = info?.shooterId ?? b.shooter;

    hoopFX[hoop.id]?.trigger(green || swish);
    audio.score({swish, green, points, dunk: shotType === 'dunk'});

    // 柔和穿过篮网减速
    b.vel.x *= 0.25;
    b.vel.z *= 0.25;
    b.vel.y = Math.max(-3.6, Math.min(-1.8, b.vel.y * 0.52));

    const isMine = shooterId === selfId();
    if (isMine) {
      stats.pts += points;
      stats.fgm++;
      if (points === 3) stats.tpm++;
      stats.streak++;
      addTakeover(points === 3 ? 0.34 : 0.24);
      const label = shotType === 'dunk' ? '+ 战斧暴扣 +2'
        : green ? `+ 完美绿条 ${points === 3 ? '三分' : '中投'}`
        : swish ? `+ 空心入网 +${points}`
        : `+ 投篮命中 +${points}`;
      addGrade(points === 3 ? 0.42 : 0.30, label);
      syncStatsUI();
    }

    // 检查是否我的助攻（联机）
    if (!isMine && b.passFrom === selfId() && performance.now() - b.passFromAt < 7000) {
      stats.assists++;
      addTakeover(0.22);
      addGrade(0.38, '+ 精彩助攻 ASSIST');
      ui?.showBanner('ASSIST!', '精妙助攻！', '撕裂防线', 'blue');
    }

    // 本球场或自己进球显示 2K 播报横幅
    const myDist = Math.hypot(tour.player.x - hoop.rim.x, tour.player.z - hoop.rim.z);
    if (isMine || myDist < 28) {
      const shooterName = isMine ? '' : (info?.shooterName ? `${info.shooterName} · ` : '');
      if (shotType === 'dunk') {
        ui?.showBanner('POSTERIZER', `${shooterName}SLAM DUNK · +2`, '战斧劈扣引爆全场！', 'hot');
      } else if (shotType === 'euro') {
        ui?.showBanner('EURO-STEP', `${shooterName}欧洲步上篮 · +2`, '蛇形晃过防线柔和挑进！', 'green');
      } else if (shotType === 'layup') {
        ui?.showBanner('FINGER ROLL', `${shooterName}飞身上篮 · +2`, '三步起跳指尖挑篮入网！', 'gold');
      } else if (shotType === 'stepback' && green) {
        ui?.showBanner('STEP-BACK GREEN', `${shooterName}后撤步${points === 3 ? '三分' : '后仰'} · +${points}`, '完美绿条绝杀手感！', 'green');
      } else if (green) {
        ui?.showBanner('GREEN RELEASE', `${shooterName}${points === 3 ? '3PT SWISH' : 'MID-RANGE'} · +${points}`, swish ? '完美绿条空心入网！' : '绿条精准命中！', 'green');
      } else if (b.boardTouched) {
        ui?.showBanner('BANK SHOT', `${shooterName}擦板命中 · +${points}`, '玻璃板稳稳入袋', 'gold');
      } else {
        ui?.showBanner(points === 3 ? 'DOWNTOWN 3PT' : 'BUCKET!', `${shooterName}${swish ? '空心入网' : '投篮命中'} · +${points}`, stats.streak >= 3 && isMine ? `🔥 已连中 ${stats.streak} 球！` : '漂亮进球', 'gold');
      }
    }

    if (!fromNetwork && isMine && state.network?.connected) {
      state.network.ballScore({
        ballId: b.id, hoopId: hoop.id, points, swish, green, shotType
      });
    }
  }

  // 篮球专用地面高度查询：球场内直接使用平坦球场地面，绝不把 3D 篮架/篮圈/围网当空中地板！
  function getBallFloorY(x, y, z) {
    const c = findCourtAt(x, y, z, 5.0);
    if (c) return c.floorY;
    const fy = ground.height(x, z, y + 0.35, 0.55, false);
    return Number.isFinite(fy) ? fy : 0;
  }

  function nearAnyHoop(x, z, radius = 2.8) {
    const r2 = radius * radius;
    for (let i = 0; i < hoops.length; i++) {
      const h = hoops[i];
      const dx = x - h.base.x, dz = z - h.base.z;
      if (dx * dx + dz * dz < r2) return true;
      const rx = x - h.rim.x, rz = z - h.rim.z;
      if (rx * rx + rz * rz < r2) return true;
    }
    return false;
  }

  function stepBallPhysics(b, dt) {
    // 数值异常兜底
    if (!Number.isFinite(b.pos.x) || !Number.isFinite(b.pos.y) || !Number.isFinite(b.pos.z) ||
        !Number.isFinite(b.vel.x) || !Number.isFinite(b.vel.y) || !Number.isFinite(b.vel.z)) {
      b.pos.copy(b.home);
      b.vel.set(0, 1.5, 0);
      b.spin.set(0, 0, 0);
      b.state = 'free';
      return;
    }

    const subSteps = 4;
    const hdt = dt / subSteps;

    for (let s = 0; s < subSteps; s++) {
      b.prevPos.copy(b.pos);
      b.prevY = b.pos.y;
      b.vel.y -= GRAVITY * hdt;
      const drag = Math.exp(-DRAG_K * hdt);
      b.vel.x *= drag; b.vel.z *= drag;
      b.pos.addScaledVector(b.vel, hdt);

      // 1. 与附近篮架的篮板 & 篮圈精确解析碰撞
      for (let hi = 0; hi < hoops.length; hi++) {
        const hoop = hoops[hi];
        if (Math.abs(b.pos.x - hoop.rim.x) > 2.2 || Math.abs(b.pos.z - hoop.rim.z) > 2.2) continue;
        if (b.pos.y < hoop.floorY + 2.0 || b.pos.y > hoop.floorY + 4.6) continue;

        // 绿条空心直穿保障：完美绿条球下落临近篮圈中心时，柔和导正穿心，100% 空心刷网！
        const rx0 = b.pos.x - hoop.rim.x;
        const rz0 = b.pos.z - hoop.rim.z;
        const ry0 = b.pos.y - hoop.rim.y;
        const radial0 = Math.hypot(rx0, rz0);
        const greenChannel = b.green && b.targetHoop === hi && b.vel.y < 0 && ry0 > -0.25 && ry0 < 0.72 && radial0 < 0.36;
        if (greenChannel) {
          b.pos.x = lerp(b.pos.x, hoop.rim.x, 0.24);
          b.pos.z = lerp(b.pos.z, hoop.rim.z, 0.24);
        }

        // 1a. 篮板矩形平面碰撞
        const rel = _v1.subVectors(b.pos, hoop.boardCenter);
        const distPlane = rel.dot(hoop.normal);
        const lateral = rel.dot(hoop.right);
        if (!greenChannel && Math.abs(distPlane) < BALL_R + 0.035 &&
            Math.abs(lateral) <= hoop.boardHalfW + BALL_R * 0.5 &&
            b.pos.y >= hoop.boardMinY - BALL_R * 0.5 &&
            b.pos.y <= hoop.boardMaxY + BALL_R * 0.5) {
          const vn = b.vel.dot(hoop.normal);
          if ((distPlane >= 0 && vn < 0) || (distPlane < 0 && vn > 0)) {
            const sign = distPlane >= 0 ? 1 : -1;
            b.pos.addScaledVector(hoop.normal, sign * (BALL_R + 0.04) - distPlane);
            b.vel.addScaledVector(hoop.normal, -1.64 * vn);
            b.vel.x *= 0.88; b.vel.z *= 0.88;
            b.boardTouched = true;
            if (Math.abs(vn) > 1.1 && Math.hypot(tour.player.x - b.pos.x, tour.player.z - b.pos.z) < 38) {
              audio.backboard(Math.abs(vn) / 7.5);
            }
          }
        }

        // 1b. 篮圈圆环管碰撞（精确 Torus 最近点，且防平衡卡圈顶）
        const rx = b.pos.x - hoop.rim.x;
        const rz = b.pos.z - hoop.rim.z;
        const ry = b.pos.y - hoop.rim.y;
        const radial = Math.hypot(rx, rz);

        if (!greenChannel && Math.abs(ry) < BALL_R + RIM_TUBE + 0.04 && radial < RIM_R + BALL_R + RIM_TUBE + 0.05) {
          const ringX = radial > 0.001 ? (rx / radial) * RIM_R : RIM_R;
          const ringZ = radial > 0.001 ? (rz / radial) * RIM_R : 0;
          const nx = rx - ringX, ny = ry, nz = rz - ringZ;
          const nd = Math.hypot(nx, ny, nz);
          const minD = BALL_R + RIM_TUBE;
          if (nd < minD && nd > 0.0001) {
            const inv = 1 / nd;
            const ux = nx * inv, uy = ny * inv, uz = nz * inv;
            b.pos.x += ux * (minD - nd + 0.002);
            b.pos.y += uy * (minD - nd + 0.002);
            b.pos.z += uz * (minD - nd + 0.002);
            const vn = b.vel.x * ux + b.vel.y * uy + b.vel.z * uz;
            if (vn < 0) {
              const e = 0.58;
              b.vel.x -= (1 + e) * vn * ux;
              b.vel.y -= (1 + e) * vn * uy;
              b.vel.z -= (1 + e) * vn * uz;
              // 防止球恰好在 2cm 篮圈正顶面静止卡死：施加微小水平滑出
              if (uy > 0.85 && Math.hypot(b.vel.x, b.vel.z) < 0.65) {
                const dirX = radial > 0.001 ? rx / radial : 1;
                const dirZ = radial > 0.001 ? rz / radial : 0;
                const inward = radial < RIM_R ? -1 : 1;
                b.vel.x += dirX * inward * 0.75;
                b.vel.z += dirZ * inward * 0.75;
              }
              b.rimTouched = true;
              if (Math.abs(vn) > 0.9 && Math.hypot(tour.player.x - b.pos.x, tour.player.z - b.pos.z) < 38) {
                audio.rim(Math.abs(vn) / 7.2);
              }
            }
          }
        }

        // 1c. 穿网得分判定（球心由上向下穿过篮圈平面且在圈内）
        if (!b.scored && b.prevY >= hoop.rim.y - 0.04 && b.pos.y < hoop.rim.y - 0.04 && b.vel.y < -0.25) {
          if (radial <= RIM_R + 0.04) {
            if (b.forceMiss) {
              // 非绿区打铁防线：避免篮板意外垂直弹进篮圈，真实磕框向外侧弹飞供抢篮板！
              const outX = radial > 0.01 ? rx / radial : hoop.normal.x;
              const outZ = radial > 0.01 ? rz / radial : hoop.normal.z;
              b.pos.y = hoop.rim.y + BALL_R * 0.6;
              b.vel.set(outX * 2.8 + hoop.normal.x * 1.4, 2.6, outZ * 2.8 + hoop.normal.z * 1.4);
              b.rimTouched = true;
              if (Math.hypot(tour.player.x - b.pos.x, tour.player.z - b.pos.z) < 38) audio.rim(0.82);
            } else {
              handleScore(b, hoop, false);
            }
          }
        }
      }

      // 2. 干净的球场/地形地面碰撞与弹跳滚动（绝不误把篮架当空中地板！）
      const floorY = getBallFloorY(b.pos.x, b.pos.y, b.pos.z);
      const minY = floorY + BALL_R;
      if (b.pos.y <= minY) {
        b.pos.y = minY;
        if (b.vel.y < -0.85) {
          const impact = Math.abs(b.vel.y);
          b.vel.y = impact * 0.72;
          b.vel.x *= 0.88;
          b.vel.z *= 0.88;
          if (Math.hypot(tour.player.x - b.pos.x, tour.player.z - b.pos.z) < 34) {
            audio.bounce(clamp(impact / 9.2, 0.16, 0.95));
          }
        } else {
          b.vel.y = 0;
          const fric = Math.exp(-2.8 * hdt);
          b.vel.x *= fric;
          b.vel.z *= fric;
        }
        b.spin.set(b.vel.z / BALL_R, 0, -b.vel.x / BALL_R);
      }

      // 3. 建筑外墙水平反弹（明确排除 32 个篮架周围 2.8m，只改变水平速度，绝不干扰重力！）
      const hSpeed = Math.hypot(b.vel.x, b.vel.z);
      if (hSpeed > 0.45 && !nearAnyHoop(b.pos.x, b.pos.z, 2.8)) {
        const dx = b.vel.x / hSpeed, dz = b.vel.z / hSpeed;
        const stepLen = hSpeed * hdt + BALL_R + 0.04;
        const hitDist = ground.raycastSolid3D(b.prevPos.x, b.pos.y, b.prevPos.z, dx, 0, dz, stepLen, false);
        if (hitDist < stepLen - 0.01) {
          const hitX = ground.raycastSolid3D(b.prevPos.x, b.pos.y, b.prevPos.z, Math.sign(b.vel.x) || 1, 0, 0, BALL_R + 0.28, false);
          const hitZ = ground.raycastSolid3D(b.prevPos.x, b.pos.y, b.prevPos.z, 0, 0, Math.sign(b.vel.z) || 1, BALL_R + 0.28, false);
          if (hitX < hitZ) b.vel.x *= -0.68;
          else b.vel.z *= -0.68;
          b.pos.x = b.prevPos.x + b.vel.x * hdt * 0.5;
          b.pos.z = b.prevPos.z + b.vel.z * hdt * 0.5;
          if (hSpeed > 2.2 && Math.hypot(tour.player.x - b.pos.x, tour.player.z - b.pos.z) < 28) {
            audio.bounce(clamp(hSpeed / 12, 0.2, 0.7));
          }
        }
      }
    }

    // 应用自转 & 复原弹性缩放
    b.mesh.scale.set(1, 1, 1);
    const spinMag = b.spin.length();
    if (spinMag > 0.02) {
      _v1.copy(b.spin).divideScalar(spinMag);
      _q1.setFromAxisAngle(_v1, spinMag * dt);
      b.mesh.quaternion.premultiply(_q1);
    }

    // 状态收敛：仅当真实贴近地面且速度慢时收敛为 free
    b.flightTime += dt;
    const totalSpeed = b.vel.length();
    const restFloorY = getBallFloorY(b.pos.x, b.pos.y, b.pos.z);
    const onFloor = b.pos.y <= restFloorY + BALL_R + 0.14;
    if (b.state === 'flight' && b.flightTime > 0.45 && totalSpeed < 2.2 && onFloor) {
      if (b.shooter === selfId() && b.targetHoop >= 0 && !b.scored && b.shotType !== 'pass') {
        stats.streak = 0;
        syncStatsUI();
      }
      b.state = 'free';
      b.passTo = null;
    }

    if (b.state === 'free') {
      if (onFloor && totalSpeed < 0.08) {
        b.vel.set(0, 0, 0);
        b.spin.set(0, 0, 0);
        if (!b.restReported && b.shooter === selfId() && state.network?.connected) {
          b.restReported = true;
          state.network.ballRest(b.id, b.pos.toArray());
        }
        b.idleTime += dt;
        if (!state.network?.connected && b.idleTime > 90 && !findCourtAt(b.pos.x, b.pos.y, b.pos.z, 22)) {
          b.pos.copy(b.home);
          b.vel.set(0, 2.2, 0);
          b.idleTime = 0;
        }
      } else {
        b.idleTime = 0;
      }
    }

    // 联机传球自动接球
    if (b.state === 'flight' && b.passTo === selfId() && !isHolding() && b.flightTime > 0.14) {
      const p = tour.player;
      const d = Math.hypot(b.pos.x - p.x, b.pos.z - p.z);
      if (d < 1.65 && Math.abs(b.pos.y - (p.viewY + 1.15)) < 1.4) {
        if (state.network?.connected) state.network.ballPickup(b.id, [p.x, p.viewY, p.z]);
        else pickupLocal(b);
      }
    }
  }

  // ----------------- 毫米级骨骼真跟手：直接把篮球绑定到角色当帧真实手掌世界坐标！ -----------------
  const _handR = new T.Vector3();
  const _handL = new T.Vector3();
  const _palmSpot = new T.Vector3();
  const _floorSpot = new T.Vector3();

  function positionHeldBallToAvatar(b, avatar, floorY, yaw, speed, bb) {
    const fx = Math.sin(yaw), fz = -Math.cos(yaw);
    const hasHandAPI = typeof avatar?.getHandWorld === 'function';
    const handSide = bb.handSide || 1;
    let sx = 1, sy = 1, sz = 1;

    if (hasHandAPI) {
      avatar.getHandWorld(1, _handR);
      avatar.getHandWorld(-1, _handL);
    } else {
      const mp = avatar?.model?.position || b.pos;
      _handR.set(mp.x + fx * 0.35 + Math.cos(yaw) * 0.25, mp.y + 0.95, mp.z + fz * 0.35 + Math.sin(yaw) * 0.25);
      _handL.set(mp.x + fx * 0.35 - Math.cos(yaw) * 0.25, mp.y + 0.95, mp.z + fz * 0.35 - Math.sin(yaw) * 0.25);
    }

    if (bb.dunk) {
      // 战斧暴扣：死死抓在右手掌心里
      b.pos.copy(_handR);
      b.pos.x += fx * 0.04;
      b.pos.z += fz * 0.04;
      b.pos.y += BALL_R * 0.42;
    } else if (bb.layup) {
      // 三步飞身上篮 / 欧洲步：稳稳托在右手高举的掌心上方
      b.pos.copy(_handR);
      b.pos.x += fx * 0.04;
      b.pos.z += fz * 0.04;
      b.pos.y += BALL_R * 0.68;
    } else if (bb.charging || bb.pump) {
      // 2K 双手包球跳投 / 假动作：严丝合缝夹在右手托底与左手包侧的正中心！
      b.pos.lerpVectors(_handR, _handL, 0.46);
      b.pos.x += fx * 0.028;
      b.pos.z += fz * 0.028;
      b.pos.y = Math.max(_handR.y, _handL.y) + BALL_R * 0.22;
    } else if (bb.moveKind === 'behind') {
      // 背后运球：球真实绕过腰后拍地弹到另一只手掌心！
      const cu = clamp(bb.moveU || 0, 0, 1);
      const fromHand = handSide > 0 ? _handL : _handR;
      const toHand = handSide > 0 ? _handR : _handL;
      _floorSpot.lerpVectors(fromHand, toHand, 0.5);
      _floorSpot.x -= fx * 0.26;
      _floorSpot.z -= fz * 0.26;
      _floorSpot.y = floorY + BALL_R;
      if (cu < 0.5) {
        const t = cu / 0.5;
        b.pos.lerpVectors(fromHand, _floorSpot, t * t);
      } else {
        const t = (cu - 0.5) / 0.5;
        const ease = 1 - (1 - t) * (1 - t);
        _palmSpot.copy(toHand);
        _palmSpot.y = Math.max(floorY + BALL_R, _palmSpot.y - BALL_R + 0.015);
        b.pos.lerpVectors(_floorSpot, _palmSpot, ease);
      }
    } else if (bb.moveKind === 'spin') {
      // 360° 转身过人：球牢牢吸在运球手掌下随身护球旋转
      const dribHand = handSide > 0 ? _handR : _handL;
      b.pos.set(dribHand.x + fx * 0.02, Math.max(floorY + BALL_R, dribHand.y - BALL_R + 0.015), dribHand.z + fz * 0.02);
    } else if (bb.moveKind === 'cross') {
      // 体前大变向：从原手掌心低平斜砸地面精准弹进新手掌心
      const cu = clamp(bb.moveU || 0, 0, 1);
      const fromHand = handSide > 0 ? _handL : _handR;
      const toHand = handSide > 0 ? _handR : _handL;
      _floorSpot.lerpVectors(fromHand, toHand, 0.5);
      _floorSpot.x += fx * 0.16;
      _floorSpot.z += fz * 0.16;
      _floorSpot.y = floorY + BALL_R;
      if (cu < 0.5) {
        const t = cu / 0.5;
        b.pos.lerpVectors(fromHand, _floorSpot, t * t);
      } else {
        const t = (cu - 0.5) / 0.5;
        const ease = 1 - (1 - t) * (1 - t);
        _palmSpot.copy(toHand);
        _palmSpot.y = Math.max(floorY + BALL_R, _palmSpot.y - BALL_R + 0.015);
        b.pos.lerpVectors(_floorSpot, _palmSpot, ease);
      }
    } else {
      // 真实力学运球真跟手：掌心朝下紧压篮球顶部，砸地后精准弹回此刻移动中的掌心！
      const dribHand = handSide > 0 ? _handR : _handL;
      const w = ((bb.dribbleU || 0) % 1 + 1) % 1;
      _palmSpot.set(dribHand.x + fx * 0.015, Math.max(floorY + BALL_R, dribHand.y - BALL_R + 0.016), dribHand.z + fz * 0.015);
      _floorSpot.set(dribHand.x + fx * (0.04 + speed * 0.018), floorY + BALL_R, dribHand.z + fz * (0.04 + speed * 0.018));

      if (w <= 0.24 || w >= 0.76) {
        b.pos.copy(_palmSpot);
      } else if (w < 0.50) {
        const t = (w - 0.24) / 0.26;
        b.pos.lerpVectors(_palmSpot, _floorSpot, t * t);
      } else {
        const t = (w - 0.50) / 0.26;
        const ease = 1 - (1 - t) * (1 - t);
        b.pos.lerpVectors(_floorSpot, _palmSpot, ease);
        if (t < 0.18) {
          const sq = (1 - t / 0.18) * 0.10;
          sx = 1 + sq * 0.65; sy = 1 - sq; sz = 1 + sq * 0.65;
        }
      }
    }

    b.mesh.position.copy(b.pos);
    b.mesh.scale.set(sx, sy, sz);
    b.mesh.rotation.x += 0.065 * (1 + speed * 0.35);
  }

  // ----------------- 每帧阶段 1（avatar.pose 之前）：驱动状态机与骨骼动作参数 -----------------
  function preUpdate(dt, active, input = null) {
    const p = tour.player;
    if (!p) return;
    if (input) state.input = input;

    if (isHolding() && (p.flying || p.skating || tour.flying)) {
      dropBall(true);
    }

    state.moveTimer = Math.max(0, state.moveTimer - dt);
    if (state.moveTimer <= 0) state.moveKind = '';
    state.moveCooldown = Math.max(0, state.moveCooldown - dt);
    state.speedBoostTimer = Math.max(0, state.speedBoostTimer - dt);
    state.stepbackTimer = Math.max(0, state.stepbackTimer - dt);
    state.pumpTimer = Math.max(0, state.pumpTimer - dt);
    state.stealTimer = Math.max(0, state.stealTimer - dt);
    state.stealCooldown = Math.max(0, state.stealCooldown - dt);
    state.blockTimer = Math.max(0, state.blockTimer - dt);
    state.followThrough = Math.max(0, state.followThrough - dt);
    state.greenPulse = Math.max(0, state.greenPulse - dt * 1.45);
    state.camShake = Math.max(0, state.camShake - dt * 3.8);
    if (state.hotTimer > 0) {
      state.hotTimer = Math.max(0, state.hotTimer - dt);
      if (state.hotTimer <= 0) state.takeover = 0;
    }
    if (state.chargeLockTimer > 0) {
      state.chargeLockTimer = Math.max(0, state.chargeLockTimer - dt);
    }

    state.activeCourt = findCourtAt(p.x, p.y, p.z, 5.5);
    const held = getHeldBall();
    const speed = Math.hypot(p.vx || 0, p.vz || 0);
    state.nearHoopInfo = held ? findBestHoop(_v1.set(p.x, p.viewY, p.z), _v2.set(Math.sin(tour.yaw), 0, -Math.cos(tour.yaw))) : null;

    // 2K 体力管理
    if (held || state.defending) {
      const draining = (p.sprinting && speed > 2.5) || state.moveTimer > 0;
      if (draining) state.stamina = Math.max(0, state.stamina - dt * 0.22);
      else state.stamina = Math.min(1, state.stamina + dt * (speed < 0.3 ? 0.38 : 0.22));
    } else {
      state.stamina = Math.min(1, state.stamina + dt * 0.45);
    }

    // 2K 招牌运球组合技位移与 360° 转身驱动
    if (state.moveTimer > 0 && held && p.grounded) {
      const u = clamp(1 - state.moveTimer / state.moveDur, 0, 1);
      if (state.moveKind === 'spin') {
        const spd = 5.6 * Math.sin(u * Math.PI);
        ground.move(p, state.moveDir.x * spd * dt, state.moveDir.z * spd * dt);
        tour.heading = state.moveBaseYaw + state.spinSign * u * Math.PI * 2;
      } else if (state.moveKind === 'behind') {
        const spd = 6.4 * (1 - u * 0.55);
        ground.move(p, state.moveDir.x * spd * dt, state.moveDir.z * spd * dt);
      } else if (state.moveKind === 'cross') {
        // 前 28% 沉肩虚晃，后 72% 猛烈横向切步爆发！
        const spd = u < 0.28 ? -1.4 : 7.4 * (1 - (u - 0.28) * 0.55);
        ground.move(p, state.moveDir.x * spd * dt, state.moveDir.z * spd * dt);
      }
    }

    // 后撤步跳投后撤位移
    if (state.stepbackTimer > 0 && held) {
      const burst = 5.8 * (state.stepbackTimer / 0.24);
      ground.move(p, state.stepbackDir.x * burst * dt, state.stepbackDir.z * burst * dt);
    }

    // 2K 战斧暴扣 / 欧洲步上篮 / 三步飞身上篮 滑翔终结动画
    if (state.driveAnim) {
      const d = state.driveAnim;
      d.t += dt;
      const u = clamp(d.t / d.dur, 0, 1);
      const pos = _v1.lerpVectors(d.startPos, d.targetPos, smoothstep(u, 0, 1));
      // 欧洲步专属：前半段大幅蛇形横跨晃过防守人！
      if (d.kind === 'euro') {
        const snake = Math.sin(u * Math.PI * 2) * (1 - u) * 0.85 * d.euroSign;
        pos.addScaledVector(d.sideVec, snake);
      }
      const peakArc = d.kind === 'dunk' ? 1.56 : 1.08;
      // 欧洲步与上篮前 28% 跨两步蓄力，后 72% 单脚高跃腾空
      const jumpU = d.kind === 'dunk' ? u : clamp((u - 0.22) / 0.78, 0, 1);
      const arc = Math.sin(jumpU * Math.PI) * peakArc;
      p.x = pos.x; p.z = pos.z; p.y = pos.y + arc; p.viewY = p.y;
      p.grounded = jumpU <= 0.02 || u >= 0.98;
      p.vy = Math.cos(jumpU * Math.PI) * 4.5;
      tour.heading = Math.atan2(d.hoop.rim.x - p.x, -(d.hoop.rim.z - p.z));

      // 空中同步推进 2K Skill Dunk / Layup 时机条
      if (state.charging) {
        state.chargeTime += dt;
        state.chargeVal = clamp(u * 1.15, 0, 1);
      }

      const b = balls.get(d.ballId);
      const releasePoint = d.kind === 'dunk' ? 0.72 : 0.68;
      if (b && !d.scored && u >= releasePoint) {
        d.scored = true;
        if (state.charging) {
          // 玩家按死一直不松手 -> 判定过晚打铁/扣飞！
          const absErr = Math.abs(state.chargeVal - state.chargeSweet);
          d.green = absErr <= state.chargeHalfWin;
          if (!d.green) {
            ui?.showFeedback('VERY LATE · 未松手过晚', 'bad', state.chargeCoverage);
          }
          state.charging = false;
          state.chargeBy = null;
        }
        b.state = 'flight';
        b.holder = null;
        b.shooter = selfId();
        b.targetHoop = d.hoop.id;
        b.green = d.green;
        b.forceMiss = !d.green;
        b.shotType = d.kind;
        b.shotFrom3pt = false;
        b.rimTouched = false;
        b.boardTouched = false;
        b.scored = false;
        b.flightTime = 0;
        b.restReported = false;
        heldBallId = null;
        state.followThrough = 0.45;

        if (d.kind === 'dunk') {
          if (d.green) {
            b.pos.copy(d.hoop.rim).add(new T.Vector3(0, 0.14, 0));
            b.prevPos.copy(b.pos);
            b.prevY = b.pos.y;
            b.vel.set(0, -5.2, 0);
            state.camShake = 1.0;
            handleScore(b, d.hoop, false);
          } else {
            // 没按绿：2K25 经典扣飞砸篮圈后沿高高弹飞！
            b.pos.copy(d.hoop.rim).addScaledVector(d.hoop.normal, -0.20).add(new T.Vector3(0, 0.16, 0));
            b.prevPos.copy(b.pos);
            b.prevY = b.pos.y;
            b.vel.copy(d.hoop.normal).multiplyScalar(3.4).add(new T.Vector3((Math.random() - 0.5) * 1.8, 3.8, 0));
            b.rimTouched = true;
            state.camShake = 0.55;
            audio.rim(1.0);
            ui?.showBanner('RIM REJECT!', '扣飞打铁！', '空中松手需卡准绿色区域', 'bad');
          }
        } else {
          // 三步上篮 / 欧洲步：绿条稳进，没按绿砸圈沿弹飞！
          const origin = b.pos.clone();
          origin.y = Math.max(origin.y, d.hoop.floorY + 2.35);
          b.pos.copy(origin);
          b.prevPos.copy(origin);
          b.prevY = origin.y;
          const aim = d.hoop.rim.clone().add(new T.Vector3(0, 0.04, 0));
          if (!d.green) {
            aim.addScaledVector(d.hoop.normal, 0.255);
            aim.addScaledVector(d.hoop.right, (Math.random() > 0.5 ? 1 : -1) * 0.12);
          }
          const vel = solveArcVelocity(origin, aim, 0.46);
          b.vel.copy(vel);
          b.spin.set(0, 0, 0);
          audio.pass();
        }
        if (state.network?.connected) {
          state.network.ballLaunch({
            ballId: b.id, kind: 'shoot',
            p: b.pos.toArray(), v: b.vel.toArray(), spin: [0, 0, 0],
            targetHoop: d.hoop.id, green: d.green, shotType: d.kind, from3pt: false
          });
        }
      }
      if (u >= 1) {
        p.y = d.hoop.floorY; p.viewY = p.y; p.grounded = true; p.vy = 0;
        state.driveAnim = null;
      }
    }

    // 普通跳投 / 后撤步蓄力进度推进
    if (state.charging && held && !state.driveAnim) {
      state.chargeTime += dt;
      const speedMul = state.chargeType === 'stepback' ? 1.12 : 1.14;
      state.chargeVal = clamp(state.chargeTime * speedMul, 0, 1);
      if (state.chargeHoop) {
        tour.heading = Math.atan2(state.chargeHoop.rim.x - p.x, -(state.chargeHoop.rim.z - p.z));
      }
      if (state.chargeVal >= 1.0) {
        releaseShotCharge(state.chargeBy);
      }
    }

    // 运球周期推进（严格在 dribbleU 跨过 0.50 触地瞬间播放拍球音！）
    if (held && !state.charging && !state.driveAnim && state.moveTimer <= 0 && state.pumpTimer <= 0) {
      const freq = speed > 4.2 ? 2.55 : speed > 0.35 ? 1.95 : 1.42;
      const prevU = state.dribbleU;
      state.dribbleU = (state.dribbleU + dt * freq) % 1;
      if (prevU < 0.50 && state.dribbleU >= 0.50 && p.grounded) {
        audio.bounce(speed > 4.0 ? 0.65 : 0.48);
      }
    } else if (!held) {
      state.dribbleU = 0;
    }

    // 立刻把本帧最新篮球动作写入 player.bball，供紧随其后的 avatar.pose() 驱动真实骨骼！
    const dAnim = state.driveAnim;
    const bballPose = (held || state.defending || state.stealTimer > 0 || state.blockTimer > 0 || state.followThrough > 0 || dAnim)
      ? {
          holding: !!held,
          charging: state.charging && !dAnim,
          chargeVal: state.chargeVal,
          stepback: state.chargeType === 'stepback' && (state.charging || state.stepbackTimer > 0),
          pump: state.pumpTimer > 0,
          pumpU: state.pumpTimer > 0 ? 1 - state.pumpTimer / 0.34 : 0,
          dunk: dAnim?.kind === 'dunk',
          dunkProgress: dAnim?.kind === 'dunk' ? clamp(dAnim.t / dAnim.dur, 0, 1) : 0,
          layup: dAnim?.kind === 'layup' || dAnim?.kind === 'euro',
          euro: dAnim?.kind === 'euro',
          layupProgress: (dAnim?.kind === 'layup' || dAnim?.kind === 'euro') ? clamp(dAnim.t / dAnim.dur, 0, 1) : 0,
          moveKind: state.moveKind,
          moveU: state.moveTimer > 0 ? clamp(1 - state.moveTimer / state.moveDur, 0, 1) : 0,
          followThrough: state.followThrough > 0,
          defending: state.defending && !held,
          steal: state.stealTimer > 0,
          block: state.blockTimer > 0,
          handSide: state.handSide,
          dribbleU: state.dribbleU,
          dribblePhase: state.dribbleU * Math.PI,
          ballPos: held ? held.pos : null
        }
      : null;
    p.bball = bballPose;
  }

  // ----------------- 每帧阶段 2（avatar.pose & camera 之后）：零延迟手掌吸附 + 物理 + 2K HUD -----------------
  function postUpdate(dt, active) {
    const p = tour.player;
    if (!p) return;
    const held = getHeldBall();
    const speed = Math.hypot(p.vx || 0, p.vz || 0);

    // 更新全部篮球位置与物理
    const peers = getRemotePeers();
    const peerMap = new Map(peers.map(x => [x.id, x]));
    state.nearBall = null;
    state.nearHolder = null;
    let bestBallDist = 2.6;
    let bestHolderDist = 2.25;

    for (const b of balls.values()) {
      if (b.state === 'held') {
        if (b.holder === selfId()) {
          const floorY = getBallFloorY(p.x, p.y, p.z);
          positionHeldBallToAvatar(b, tour.avatar, floorY, tour.heading, speed, p.bball || {holding: true, handSide: state.handSide, dribbleU: state.dribbleU});
          b.mesh.visible = !tour.first || !!state.driveAnim;
        } else {
          const peer = peerMap.get(b.holder);
          if (peer) {
            const pFloorY = getBallFloorY(peer.p[0], peer.p[1], peer.p[2]);
            const pU = ((performance.now() * 0.0018) % 1);
            positionHeldBallToAvatar(
              b, peer.avatar, pFloorY, peer.yaw || 0, peer.speed || 0,
              {holding: true, charging: !!peer.holding, handSide: 1, dribbleU: pU}
            );
            b.mesh.visible = true;
            if (!held) {
              const d = Math.hypot(peer.p[0] - p.x, peer.p[2] - p.z);
              if (d < bestHolderDist && Math.abs(peer.p[1] - p.viewY) < 1.8) {
                bestHolderDist = d;
                state.nearHolder = {ballId: b.id, peer, dist: d};
              }
            }
          } else {
            b.mesh.visible = false;
          }
        }
      } else {
        stepBallPhysics(b, dt);
        b.mesh.position.copy(b.pos);
        b.mesh.visible = true;
        if (!held && (b.state === 'free' || (b.state === 'flight' && b.flightTime > 0.22 && b.vel.length() < 9.5))) {
          const d = Math.hypot(b.pos.x - p.x, b.pos.z - p.z);
          if (d < bestBallDist && Math.abs(b.pos.y - (p.viewY + 0.8)) < 1.9) {
            bestBallDist = d;
            state.nearBall = b;
          }
        }
      }

      // 更新地面投影圆影与自由球微光环
      const sy = getBallFloorY(b.pos.x, b.pos.y, b.pos.z);
      const h = Math.max(0, b.pos.y - sy - BALL_R);
      b.shadow.visible = b.mesh.visible && h < 7.5;
      if (b.shadow.visible) {
        b.shadow.position.set(b.pos.x, sy + 0.018, b.pos.z);
        const sc = clamp(1 - h * 0.09, 0.35, 1.05);
        b.shadow.scale.setScalar(sc);
      }
      const showBeacon = b.state === 'free' && b.mesh.visible && !held && h < 0.8;
      b.beacon.visible = showBeacon;
      if (showBeacon) {
        b.beacon.position.set(b.pos.x, sy + 0.024, b.pos.z);
        const pulse = 1 + 0.16 * Math.sin(performance.now() * 0.005 + b.pos.x);
        b.beacon.scale.setScalar(pulse);
      }
    }

    // 更新篮网与绿条特效
    for (const fx of hoopFX) fx.update(dt);

    // 相机微震（扣篮瞬间）
    if (state.camShake > 0.01 && !tour.photo?.active) {
      const amp = state.camShake * 0.06;
      camera.position.x += (Math.random() - 0.5) * amp;
      camera.position.y += (Math.random() - 0.5) * amp;
    }

    // 2K 脚下圆环更新
    const showRing = active && (!!held || state.defending || !!state.driveAnim || state.greenPulse > 0.02);
    selfRing.mesh.visible = showRing;
    if (showRing) {
      const fy = getBallFloorY(p.x, p.y, p.z);
      selfRing.mesh.position.set(p.x, fy + 0.026, p.z);
      selfRing.mesh.rotation.y = -tour.heading;
      const nearHoop = findBestHoop(_v1.set(p.x, p.viewY, p.z), _v2.set(Math.sin(tour.yaw), 0, -Math.cos(tour.yaw)));
      selfRing.redraw({
        mode: state.defending && !held ? 'defense' : 'offense',
        stamina: state.stamina,
        takeover: state.hotTimer > 0 ? state.hotTimer / 28 : state.takeover,
        hot: state.hotTimer > 0,
        greenPulse: state.greenPulse,
        in3pt: !!nearHoop && nearHoop.dist >= THREE_PT_R
      });
    }

    // 传球目标队友脚环 + 屏幕 2K 传球徽章
    state.passTarget = held && active ? findPassTarget(_v1.set(p.x, p.viewY, p.z), _v2.set(Math.sin(tour.yaw), 0, -Math.cos(tour.yaw))) : null;
    if (state.passTarget && ui) {
      const tp = state.passTarget;
      targetRing.mesh.visible = true;
      targetRing.mesh.position.set(tp.p[0], tp.p[1] + 0.026, tp.p[2]);
      targetRing.redraw({mode: 'target'});
      const proj = _v3.set(tp.p[0], tp.p[1] + 2.25, tp.p[2]).project(camera);
      if (proj.z < 1) {
        ui.passEl.hidden = false;
        ui.passEl.style.transform = `translate(${Math.round((proj.x * 0.5 + 0.5) * innerWidth)}px, ${Math.round((-proj.y * 0.5 + 0.5) * innerHeight)}px)`;
        ui.passNameEl.textContent = `传球 → ${tp.name}`;
      } else ui.passEl.hidden = true;
    } else {
      targetRing.mesh.visible = false;
      if (ui) ui.passEl.hidden = true;
    }

    // 更新 2K 弧形投篮条位置与进度
    if (ui) {
      const showMeter = active && (state.charging || state.chargeLockTimer > 0);
      if (showMeter) {
        let sx = innerWidth * 0.56, sy = innerHeight * 0.44;
        if (!tour.first) {
          const rx = Math.cos(tour.yaw), rz = Math.sin(tour.yaw);
          const anchor = _v3.set(p.x + rx * 0.62, p.viewY + (tour.avatar.isFrog ? 1.15 : 1.72), p.z + rz * 0.62);
          anchor.project(camera);
          if (anchor.z < 1) {
            sx = clamp((anchor.x * 0.5 + 0.5) * innerWidth, 64, innerWidth - 110);
            sy = clamp((-anchor.y * 0.5 + 0.5) * innerHeight - 62, 68, innerHeight - 170);
          }
        }
        const locked = !state.charging;
        ui.setMeter({
          visible: true, x: sx, y: sy,
          value: locked ? state.chargeLockVal : state.chargeVal,
          sweet: locked ? state.chargeLockSweet : state.chargeSweet,
          halfWin: locked ? state.chargeLockWin : state.chargeHalfWin,
          label: locked ? state.chargeLockLabel : (state.chargeType === 'dunk' ? 'SLAM DUNK' : state.chargeType === 'euro' ? 'EURO-STEP' : state.chargeType === 'layup' ? 'LAYUP' : state.chargeType === 'stepback' ? 'STEP-BACK' : state.chargeHoop ? 'JUMP SHOT' : 'FREE SHOT'),
          locked,
          green: locked && state.chargeLockGreen
        });
      } else {
        ui.setMeter({visible: false});
      }

      // 2K 右上角转播级技术统计面板
      const showHud = active && (!!held || !!state.driveAnim || (!!state.activeCourt && (stats.fga > 0 || !!state.nearBall || !!state.nearHolder)));
      ui.hudEl.hidden = !showHud;
      if (showHud) {
        ui.courtNameEl.textContent = state.activeCourt?.label || '贵高校园 · 街头球场';
        syncStatsUI();
      }

      // 2K 底部键位操控栏（进入禁区自动动态高亮 暴扣 / 欧洲步 / 上篮！）
      const inPaint = !!(held && state.nearHoopInfo && state.nearHoopInfo.dist <= 6.2);
      const keysMode = !active ? '' : (held ? (inPaint ? 'paint' : 'offense') : (state.activeCourt && (state.nearHolder || state.nearBall)) ? 'defense' : '');
      ui.keysEl.hidden = !keysMode;
      if (keysMode !== lastKeysMode) {
        lastKeysMode = keysMode;
        if (keysMode === 'paint') {
          ui.keysEl.innerHTML = `
            <span class="k2kTag">⚡ 禁区终结范围</span>
            <span><kbd>Shift+左键/E</kbd>战斧暴扣</span>
            <span><kbd>A/D+左键/E</kbd>欧洲步上篮</span>
            <span><kbd>左键/E</kbd>三步飞身上篮</span>
            <span><kbd>W/S+C</kbd>转身/背后运球</span>
            <span><kbd>右键/Q</kbd>传球</span>
            <span><kbd>R</kbd>放球</span>`;
        } else if (keysMode === 'offense') {
          ui.keysEl.innerHTML = `
            <span class="k2kTag">2K 进攻模式</span>
            <span><kbd>左键/E</kbd>跳投(轻点假动作)</span>
            <span><kbd>S+投篮</kbd>后撤步跳投</span>
            <span><kbd>C</kbd>大变向 · <kbd>W+C</kbd>转身 · <kbd>S+C</kbd>背后运球</span>
            <span><kbd>右键/Q</kbd>传球</span>
            <span><kbd>R</kbd>放球</span>`;
        } else if (keysMode === 'defense') {
          ui.keysEl.innerHTML = `
            <span class="k2kTag def">2K 防守 / 球场</span>
            <span><kbd>E</kbd>拾取 / 抢断</span>
            <span><kbd>按住右键</kbd>贴身防守</span>
            <span><kbd>空格</kbd>起跳盖帽 / 抓板</span>`;
        }
      }
    }
  }

  function update(dt, active) {
    preUpdate(dt, active);
    postUpdate(dt, active);
  }

  // ----------------- 给 tour.js 用的底部交互提示 -----------------
  function getPrompt() {
    if (isHolding()) return null;
    if (state.nearHolder) {
      return {key: 'E', text: `抢断 ${state.nearHolder.peer.name} · 右键贴防`};
    }
    if (state.nearBall) {
      return {key: 'E', text: '拾取篮球 · 进入 NBA 2K 模式'};
    }
    return null;
  }

  // ----------------- 联机事件同步接收 -----------------
  function syncFromNetwork(list) {
    if (!Array.isArray(list) || !list.length) return;
    clearBalls();
    for (const item of list) createBallEntity(item);
  }

  function onNetworkEvent(m) {
    if (!m) return;
    if (m.event === 'ball_sync' && Array.isArray(m.balls)) {
      syncFromNetwork(m.balls);
      return;
    }
    if (m.event === 'ball_update' && m.ball) {
      const b = createBallEntity(m.ball);
      const wasMine = heldBallId === b.id;
      b.state = m.ball.state;
      b.holder = m.ball.holder || null;
      if (Array.isArray(m.ball.p)) b.pos.fromArray(m.ball.p);
      if (Array.isArray(m.ball.v)) b.vel.fromArray(m.ball.v);
      b.spin.set(0, 0, 0);
      b.scored = false;
      if (b.state === 'held' && b.holder === selfId()) {
        pickupLocal(b);
      } else if (wasMine && b.holder !== selfId()) {
        heldBallId = null;
        state.charging = false;
      }
      return;
    }
    if (m.event === 'ball_launch' && m.ballId) {
      if (m.by === selfId()) return; // 自己本地已即刻渲染，零延迟
      const b = balls.get(m.ballId);
      if (!b) return;
      b.state = 'flight';
      b.holder = null;
      b.pos.fromArray(m.p);
      b.prevPos.copy(b.pos);
      b.prevY = b.pos.y;
      b.vel.fromArray(m.v);
      b.spin.fromArray(m.spin || [0, 0, 0]);
      b.shooter = m.by;
      b.passFrom = m.kind === 'pass' ? m.by : b.passFrom;
      b.passFromAt = m.kind === 'pass' ? performance.now() : b.passFromAt;
      b.passTo = m.passTo || null;
      b.targetHoop = m.targetHoop ?? -1;
      b.green = !!m.green;
      b.forceMiss = !!m.forceMiss;
      b.shotType = m.shotType || 'jump';
      b.shotFrom3pt = !!m.from3pt;
      b.rimTouched = false;
      b.boardTouched = false;
      b.scored = false;
      b.flightTime = 0;
      if (Math.hypot(tour.player.x - b.pos.x, tour.player.z - b.pos.z) < 30) audio.pass();
      return;
    }
    if (m.event === 'ball_stolen' && m.ballId) {
      const b = balls.get(m.ballId);
      if (!b) return;
      const oldHolder = b.holder;
      b.state = 'held';
      b.holder = m.by;
      if (m.by === selfId()) {
        pickupLocal(b);
        stats.steals++;
        addTakeover(0.28);
        addGrade(0.45, '+ 精准抢断 STEAL');
        ui?.showBanner('STEAL!', '抢断成功！', '顺势快攻打反击', 'green');
        audio.slap();
      } else if (oldHolder === selfId()) {
        heldBallId = null;
        state.charging = false;
        state.driveAnim = null;
        addGrade(-0.25, '- 运球被断 TURNOVER');
        notify?.(`球被 ${m.byName || '对手'} 抢断了！`, 1500);
        audio.slap();
      }
      return;
    }
    if (m.event === 'ball_blocked' && m.ballId) {
      if (m.by === selfId()) return;
      const b = balls.get(m.ballId);
      if (!b) return;
      b.pos.fromArray(m.p);
      b.vel.fromArray(m.v);
      b.green = false;
      b.targetHoop = -1;
      b.rimTouched = true;
      if (b.shooter === selfId()) {
        ui?.showBanner('BLOCKED!', '投篮遭到封盖！', `${m.byName || '防守人'} 送出大帽`, 'bad');
      }
      if (Math.hypot(tour.player.x - b.pos.x, tour.player.z - b.pos.z) < 30) audio.slap();
      return;
    }
    if (m.event === 'ball_scored' && m.ballId) {
      const b = balls.get(m.ballId);
      const hoop = hoops[m.hoopId];
      if (!b || !hoop) return;
      handleScore(b, hoop, true, m);
    }
  }

  return {
    hoops,
    courts,
    balls,
    stats,
    get network() { return state.network; },
    set network(n) { state.network = n; },
    get holding() { return isHolding(); },
    get charging() { return state.charging; },
    get defending() { return state.defending; },
    get stamina() { return state.stamina; },
    get speedBoost() { return state.speedBoostTimer > 0; },
    get spinning() { return state.moveKind === 'spin' && state.moveTimer > 0; },
    get activeUI() { return isActiveUI(); },
    get faceYaw() {
      const p = tour.player;
      if (state.charging && state.chargeHoop && p) {
        return Math.atan2(state.chargeHoop.rim.x - p.x, -(state.chargeHoop.rim.z - p.z));
      }
      if (state.defending && state.nearHolder && p) {
        return Math.atan2(state.nearHolder.peer.p[0] - p.x, -(state.nearHolder.peer.p[2] - p.z));
      }
      return tour.yaw;
    },
    get courtCount() { return courts.length; },
    get hoopCount() { return hoops.length; },
    setDefending(on) {
      const next = !!on && !isHolding() && (!!state.activeCourt || !!state.nearHolder || !!state.nearBall);
      if (next && !state.defending) audio.squeak(0.85);
      state.defending = next;
    },
    unlockAudio() { audio.unlock(); },
    tryPickupOrSteal,
    dropBall,
    triggerCrossover,
    triggerPass,
    startShotCharge,
    releaseShotCharge,
    tryBlockOrReboundOnJump,
    cancelCharge() { state.charging = false; state.chargeBy = null; },
    getPrompt,
    syncFromNetwork,
    onNetworkEvent,
    resetLocal: spawnLocalBalls,
    preUpdate,
    postUpdate,
    update
  };
}
