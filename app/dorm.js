import * as T from 'three';

const DOOR_OPEN_RAD = -84 * Math.PI / 180; // swings inward (+X in SD-202 local coords)

function tuneMaterials(scene) {
  const stripMats = [];
  const wetLampMats = [];
  const seen = new Set();
  scene.traverse(obj => {
    if (!obj.isMesh) return;
    obj.castShadow = !obj.material.transparent;
    obj.receiveShadow = true;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    for (const m of mats) {
      if (!m || seen.has(m)) continue;
      seen.add(m);
      const name = m.name || '';
      if (name === '清玻璃') {
        m.transparent = true;
        m.depthWrite = false;
        m.roughness = 0.08;
        m.envMapIntensity = 1.2;
      } else if (name === '银镜') {
        m.metalness = 0.96;
        m.roughness = 0.04;
        m.envMapIntensity = 1.45;
      } else if (name === '条灯漫射罩') {
        m.emissive.setRGB(1.0, 0.96, 0.86);
        m.emissiveIntensity = 1.25;
        stripMats.push(m);
      } else if (name === '防潮灯') {
        m.emissive.setRGB(0.88, 0.94, 1.0);
        m.emissiveIntensity = 1.0;
        wetLampMats.push(m);
      } else {
        m.envMapIntensity = 0.72;
      }
      if (m.map) m.map.anisotropy = 4;
    }
  });
  return { stripMats, wetLampMats };
}

export function createDormSystem(tour, gltf, plates, nav) {
  const group = new T.Group();
  group.name = '尚德园1栋202精修样板间';

  if (plates) {
    plates.receiveShadow = true;
    group.add(plates);
  }
  if (!gltf || !nav?.residence?.center) {
    return { group, rooms: 0, platesCount: plates?.userData?.count || 0, inside: () => false, update() {} };
  }

  const center = new T.Vector3(...nav.residence.center);
  const { stripMats, wetLampMats } = tuneMaterials(gltf.scene);

  // Exact 1045 mount for 尚德园1栋202 bespoke 3.75m bay:
  // T=[155.785, 4.261, -196.49], rotY=PI, scale=(1, 1, 0.906)
  const roomRoot = new T.Group();
  roomRoot.name = 'SD-1-202-Interior';
  roomRoot.position.set(center.x, center.y + 0.021, center.z);
  roomRoot.rotation.y = Math.PI;
  roomRoot.scale.set(1, 1, 0.906);

  const envRoot = new T.Group();
  envRoot.name = 'SD-1-202-Envelope';
  envRoot.position.copy(roomRoot.position);
  envRoot.rotation.copy(roomRoot.rotation);
  envRoot.scale.copy(roomRoot.scale);

  const envNode = gltf.scene.getObjectByName('Dorm_Envelope');
  const intNode = gltf.scene.getObjectByName('Dorm_Interior');
  const door1 = gltf.scene.getObjectByName('Dorm_Bath1Door');
  const door2 = gltf.scene.getObjectByName('Dorm_Bath2Door');

  if (envNode) envRoot.add(envNode);
  if (intNode) roomRoot.add(intNode);
  if (door1) roomRoot.add(door1);
  if (door2) roomRoot.add(door2);

  group.add(envRoot, roomRoot);
  group.updateMatrixWorld(true);

  // Three localized ceiling point lights inside 202 (culled smoothly beyond 26m)
  const lamps = [
    [0, 2.68, -1.37, 0xffeed4],
    [0, 2.62, 1.53, 0xfff2de],
    [0.44, 2.64, 3.36, 0xf3f8ff],
  ].map(([x, y, z, col]) => {
    const lamp = new T.PointLight(col, 0, 5.8, 1.75);
    lamp.position.copy(center).add(new T.Vector3(x, y, z));
    lamp.visible = false;
    group.add(lamp);
    return lamp;
  });

  // Compute world centers of the two bathroom doors & interiors for smooth proximity auto-swing
  const b1DoorPos = new T.Vector3(0.30, 1.05, -3.16).applyMatrix4(roomRoot.matrixWorld);
  const b2DoorPos = new T.Vector3(0.30, 1.05, -4.38).applyMatrix4(roomRoot.matrixWorld);
  const b1InsidePos = new T.Vector3(1.15, 1.05, -3.16).applyMatrix4(roomRoot.matrixWorld);
  const b2InsidePos = new T.Vector3(1.15, 1.05, -4.38).applyMatrix4(roomRoot.matrixWorld);
  const _p = new T.Vector3();
  let a1 = 0, a2 = 0;

  function inside(p) {
    return Math.abs(p.x - center.x) < 1.88 && p.z > center.z - 4.32 && p.z < center.z + 4.72 && p.y >= 4.19 && p.y < 7.21;
  }

  function update(eye, player, dt, lampGlow = 0, rain = 0) {
    const dist = eye.distanceTo(center);
    roomRoot.visible = dist < 145;
    if (plates) plates.visible = dist < 320;

    // Emissive sync for the 90°-rotated ceiling strip lamps & damp-proof bathroom lights
    const stripInt = 0.75 + lampGlow * 2.25 + rain * 0.35;
    const wetInt = 0.65 + lampGlow * 1.85 + rain * 0.25;
    for (const m of stripMats) m.emissiveIntensity = stripInt;
    for (const m of wetLampMats) m.emissiveIntensity = wetInt;

    // Warm indoor fill lights (active only when near/inside 202)
    const fade = 1 - T.MathUtils.smoothstep(dist, 10, 26);
    const boost = 1 + 0.95 * lampGlow + 0.18 * rain;
    for (let i = 0; i < lamps.length; i++) {
      lamps[i].visible = fade > 0.01;
      lamps[i].intensity = fade * (i === 2 ? 2.4 : 3.2) * boost;
    }

    // Smooth proximity auto-swing on both white bathroom doors (closed at vanity view, open when stepping close!)
    if (dist < 14 && (door1 || door2)) {
      _p.set(player ? player.x : eye.x, (player ? player.y : eye.y) + 1.05, player ? player.z : eye.z);
      const sameFloor = Math.abs(_p.y - (center.y + 1.05)) < 1.9;
      const open1 = sameFloor && (_p.distanceTo(b1DoorPos) < 0.85 || _p.distanceTo(b1InsidePos) < 1.05);
      const open2 = sameFloor && (_p.distanceTo(b2DoorPos) < 0.85 || _p.distanceTo(b2InsidePos) < 1.05);
      const t1 = open1 ? DOOR_OPEN_RAD : 0;
      const t2 = open2 ? DOOR_OPEN_RAD : 0;
      const k = Math.min(1, dt * 7.5);
      if (door1 && Math.abs(a1 - t1) > 0.002) {
        a1 += (t1 - a1) * k;
        if (Math.abs(a1 - t1) <= 0.002) a1 = t1;
        door1.rotation.y = a1;
      }
      if (door2 && Math.abs(a2 - t2) > 0.002) {
        a2 += (t2 - a2) * k;
        if (Math.abs(a2 - t2) <= 0.002) a2 = t2;
        door2.rotation.y = a2;
      }
    }
  }

  return {
    group,
    rooms: 720,
    platesCount: plates?.userData?.count || 720,
    inside,
    update,
  };
}
