// Mundo próprio de MATA (RS): floresta do Triássico que cai e vira pedra, praça com troncos fósseis, Jardim Paleobotânico, casas da cidade.
// Sem templos nem religião (regra do dono). Cada vídeo tem o SEU mundo: copie a estrutura, não o conteúdo.
export default async function (C) {
  const { THREE, scene, groundH, rng, ANCH, TL, clamp, sm } = C;
  const F = [-420, -60], P = [0, 0], J = [380, 40];
  // ---------- texturas de pedra-madeira ----------
  const cv = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return [c, c.getContext('2d')]; };
  const tex = (c, rx = 1, ry = 1) => { const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rx, ry); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
  const sideTex = (() => { const [c, g] = cv(256, 512), r = rng(7); const gr = g.createLinearGradient(0, 0, 256, 0); gr.addColorStop(0, '#7e4630'); gr.addColorStop(.5, '#b0714a'); gr.addColorStop(1, '#8a4e34'); g.fillStyle = gr; g.fillRect(0, 0, 256, 512);
    const cols = ['#6a3524', '#c48a5c', '#d8b48c', '#5a3226', '#e0c9a8', '#a2603f']; for (let i = 0; i < 90; i++) { g.strokeStyle = cols[i % cols.length]; g.globalAlpha = .18 + r() * .4; g.lineWidth = 2 + r() * 11; const x = r() * 256, cx = (r() - .5) * 30; g.beginPath(); g.moveTo(x, 0); g.bezierCurveTo(x + cx, 170, x - cx, 340, x + cx * .4, 512); g.stroke(); }
    g.globalAlpha = 1; g.strokeStyle = 'rgba(30,15,10,.75)'; for (let i = 0; i < 16; i++) { g.lineWidth = .8 + r() * 1.6; let x = r() * 256, y = r() * 512; g.beginPath(); g.moveTo(x, y); for (let k = 0; k < 7; k++) { x += (r() - .5) * 26; y += 16 + r() * 36; g.lineTo(x, y); } g.stroke(); }
    for (let i = 0; i < 700; i++) { g.fillStyle = `rgba(${r() > .5 ? 255 : 20},${r() > .5 ? 220 : 10},${r() > .5 ? 190 : 10},.08)`; g.fillRect(r() * 256, r() * 512, 1 + r() * 4, 1 + r() * 4); } return tex(c); })();
  const capTex = (() => { const [c, g] = cv(512, 512), r = rng(9); g.fillStyle = '#b98a62'; g.fillRect(0, 0, 512, 512); const cols = ['#8a4e34', '#c9996d', '#6a3524', '#dfc3a0', '#a2603f'];
    for (let i = 46; i > 0; i--) { g.fillStyle = cols[i % cols.length]; g.globalAlpha = .55 + r() * .4; g.beginPath(); g.ellipse(256 + (r() - .5) * 6, 256 + (r() - .5) * 6, i * 5.2, i * 5.0, 0, 0, 7); g.fill(); }
    g.globalAlpha = 1; g.strokeStyle = 'rgba(40,20,12,.8)'; for (let i = 0; i < 14; i++) { const a = r() * 6.28; g.lineWidth = 1 + r() * 2; g.beginPath(); g.moveTo(256, 256); let rr = 0; for (let k = 0; k < 8; k++) { rr += 26 + r() * 10; g.lineTo(256 + Math.cos(a + (r() - .5) * .2) * rr, 256 + Math.sin(a + (r() - .5) * .2) * rr); } g.stroke(); }
    g.fillStyle = '#4a2a1e'; g.beginPath(); g.arc(256, 256, 7, 0, 7); g.fill(); return tex(c); })();
  const sideM = new THREE.MeshStandardMaterial({ map: sideTex, bumpMap: sideTex, bumpScale: 2.2, roughness: 0.88, color: '#ffffff' }), capM = new THREE.MeshStandardMaterial({ map: capTex, bumpMap: capTex, bumpScale: 1.6, roughness: 0.85 });
  const trunkGeo = (L, r) => { const g = new THREE.CylinderGeometry(r * 0.9, r, L, 24, 10, false), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), a = Math.atan2(z, x), n = 1 + 0.07 * Math.sin(a * 3 + y * 0.9) + 0.04 * Math.sin(a * 7 - y * 1.7); if (Math.abs(Math.abs(y) - L / 2) > 1e-3 || true) { p.setX(i, x * n); p.setZ(i, z * n); } } g.computeVertexNormals();
    const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) { uv.setY(i, uv.getY(i) * Math.max(1, L / (r * 6))); } return g; };
  const stoneTrunk = (L, r) => { const m = new THREE.Mesh(trunkGeo(L, r), [sideM, capM, capM]); m.castShadow = m.receiveShadow = true; return m; };
  const lay = (x, z, L, r, ang) => { const m = stoneTrunk(L, r); m.rotation.order = 'YXZ'; m.rotation.set(0, ang, Math.PI / 2); m.position.set(x, groundH(x, z) + r * 0.82, z); scene.add(m); return m; };
  const rnd = rng(77);
  // ---------- 1) FLORESTA ANTIGA (cai, é soterrada) ----------
  const fy = groundH(F[0], F[1]); ANCH.floresta = [F[0], fy + 14, F[1]];
  const barkM = new THREE.MeshStandardMaterial({ color: '#4d3a2a', roughness: 1 }), leafM = new THREE.MeshStandardMaterial({ color: '#2d5a2c', roughness: 0.9 }), fernM = new THREE.MeshStandardMaterial({ color: '#4c8a3a', roughness: 0.9 });
  const trees = [];
  for (let i = 0; i < 74; i++) { const x = F[0] + (rnd() - 0.5) * 240, z = F[1] + (rnd() - 0.5) * 220, H = 26 + rnd() * 22, rr = 0.55 + rnd() * 0.55, gT = new THREE.Group(); const tr = new THREE.Mesh(new THREE.CylinderGeometry(rr * 0.6, rr, H, 9).translate(0, H / 2, 0), barkM); tr.castShadow = true; gT.add(tr);
    for (let k = 0; k < 4; k++) { const cr = new THREE.Mesh(new THREE.IcosahedronGeometry(1, 1), leafM); cr.scale.set(5 - k * 0.8, 1.7, 5 - k * 0.8); cr.position.set((rnd() - 0.5) * 2, H - 1 - k * 3.2, (rnd() - 0.5) * 2); cr.castShadow = true; gT.add(cr); }
    gT.position.set(x, groundH(x, z), z); gT.userData = { d: rnd() * 3.2, dir: rnd() * 6.28, H }; scene.add(gT); trees.push(gT); }
  for (let i = 0; i < 260; i++) { const x = F[0] + (rnd() - 0.5) * 260, z = F[1] + (rnd() - 0.5) * 240, f = new THREE.Mesh(new THREE.ConeGeometry(1.2, 2.6, 6).translate(0, 1.3, 0), fernM); f.position.set(x, groundH(x, z), z); f.scale.set(1 + rnd(), 0.6 + rnd() * 0.5, 1 + rnd()); scene.add(f); }
  const flood = new THREE.Mesh(new THREE.PlaneGeometry(700, 700).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: '#8a6238', roughness: 0.25, metalness: 0.1, transparent: true, opacity: 0.88 })); flood.position.set(F[0], fy - 2, F[1]); scene.add(flood);
  const sedT = (() => { const [c, g] = cv(256, 256), r = rng(3); for (let y = 0; y < 256; y += 8) { g.fillStyle = ['#b5651d', '#c98b4a', '#9a4a22', '#d4a373'][Math.floor(r() * 4)]; g.fillRect(0, y, 256, 8); } return tex(c, 6, 2); })();
  const sed = new THREE.Mesh(new THREE.BoxGeometry(420, 40, 400), new THREE.MeshStandardMaterial({ map: sedT, roughness: 1 })); sed.position.set(F[0], fy - 40, F[1]); scene.add(sed);
  const T0 = (n, d) => (TL.cue && TL.cue[n] != null ? TL.cue[n] : d);
  C.onUpdate.push((t) => { const tq = T0('queda', 4) + 2.6, te = T0('enterra', 10);
    for (const g of trees) { const p = clamp((t - tq - g.userData.d) / 2.4); const e = p * p; g.rotation.set(Math.cos(g.userData.dir) * e * 1.5, 0, Math.sin(g.userData.dir) * e * 1.5); g.position.y = groundH(g.position.x, g.position.z) - e * 0.6; }
    const fl = clamp((t - tq) / 5); flood.position.y = fy - 2 + sm(fl) * 6.5; flood.visible = t < te + 6;
    sed.position.y = fy - 40 + sm(clamp((t - te) / 5)) * 62; });
  // ---------- 2) TRONCO-HERÓI (mostra o anel) ----------
  const hx = J[0] - 40, hz = J[1] + 20; const hero = lay(hx, hz, 11, 1.5, 0.35); ANCH.tronco = [hx, groundH(hx, hz) + 2, hz];
  ANCH.anel = [hx - 5.5 * Math.cos(0.35), groundH(hx, hz) + 1.6, hz + 5.5 * Math.sin(0.35)];
  // ---------- 3) JARDIM PALEOBOTÂNICO ----------
  const jy = groundH(J[0], J[1]); ANCH.jardim = [J[0], jy + 2, J[1]];
  const lawn = new THREE.Mesh(new THREE.PlaneGeometry(190, 140, 40, 30).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ map: (() => { const t = C.T.grass.clone(); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(30, 22); t.needsUpdate = true; return t; })(), color: '#b9c79a', roughness: 1 })); { const p = lawn.geometry.attributes.position; for (let i = 0; i < p.count; i++) p.setY(i, groundH(J[0] + p.getX(i), J[1] + p.getZ(i)) + 0.06); lawn.geometry.computeVertexNormals(); } lawn.position.set(J[0], 0, J[1]); lawn.receiveShadow = true; scene.add(lawn);
  const path = new THREE.Mesh(new THREE.PlaneGeometry(4.5, 150, 1, 30).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: '#c9b79a', roughness: 1 })); { const p = path.geometry.attributes.position; for (let i = 0; i < p.count; i++) p.setY(i, groundH(J[0] + p.getX(i), J[1] + p.getZ(i)) + 0.14); path.geometry.computeVertexNormals(); } path.position.set(J[0] - 10, 0, J[1]); scene.add(path);
  for (let i = 0; i < 78; i++) { const x = J[0] + (rnd() - 0.5) * 170, z = J[1] + (rnd() - 0.5) * 120; if (Math.abs(x - (J[0] - 10)) < 5 || Math.hypot(x - hx, z - hz) < 16) continue; lay(x, z, 5 + rnd() * 13, 0.7 + rnd() * 1.0, rnd() * 6.28); }
  const post = new THREE.CylinderGeometry(0.12, 0.12, 1.2, 6).translate(0, 0.6, 0), wood = new THREE.MeshStandardMaterial({ color: '#7b5a3a', roughness: 1 });
  for (let i = 0; i <= 38; i++) for (const sz of [-1, 1]) { const x = J[0] - 95 + i * 5, z = J[1] + sz * 70, m = new THREE.Mesh(post, wood); m.position.set(x, groundH(x, z), z); scene.add(m); }
  const sh = new THREE.Group(); { const roof = new THREE.Mesh(new THREE.BoxGeometry(14, 0.5, 8), new THREE.MeshStandardMaterial({ color: '#8a3b22', roughness: 0.7 })); roof.position.y = 4; sh.add(roof); for (const [a, b] of [[-6, -3], [6, -3], [-6, 3], [6, 3]]) { const c = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 4, 8).translate(0, 2, 0), wood); c.position.set(a, 0, b); sh.add(c); } sh.position.set(J[0] + 60, groundH(J[0] + 60, J[1] - 30), J[1] - 30); scene.add(sh); ANCH.abrigo = [J[0] + 60, groundH(J[0] + 60, J[1] - 30) + 3, J[1] - 30]; }
  // ---------- 4) PRAÇA E CIDADE ----------
  const py = groundH(P[0], P[1]); ANCH.praca = [P[0], py + 2, P[1]];
  const wall = ['#efe6d2', '#d9c9a5', '#c7d9d4', '#e8c9a0', '#f2f2ec', '#d8b4a0'], roofC = ['#a8452a', '#8f3a24', '#b5562f', '#7a3a2a'];
  const RL = C.RL, roofT = ['#ffffff', '#f0d8cc', '#e2c4b4', '#ffe9dc'];
  const house = (x, z, w, d, h, ry) => { const fl = h > 4 ? 2 : 1; const g = RL.house({ w, d, floors: fl, pitch: 28 + rnd() * 12, wallColor: wall[Math.floor(rnd() * wall.length)], roofColor: roofT[Math.floor(rnd() * roofT.length)], balcony: fl > 1 && rnd() < 0.6, overhang: 0.7, seed: Math.floor(rnd() * 1e6), shutters: ['#2f6b3a', '#7a3a2a', '#2f4f7a', '#8a6a2a'][Math.floor(rnd() * 4)] }); g.rotation.y = ry; g.position.set(x, groundH(x, z), z); scene.add(g); return g; };
  for (let i = 0; i < 26; i++) { const side = i % 2 ? 1 : -1, k = Math.floor(i / 2), x = P[0] - 130 + k * 21 + (rnd() - 0.5) * 3, z = P[1] + side * (46 + rnd() * 4); house(x, z, 8 + rnd() * 3, 7 + rnd() * 2, 3.3 + (rnd() < 0.45 ? 1.4 : 0), side > 0 ? Math.PI : 0); }
  for (let i = 0; i < 10; i++) { const side = i % 2 ? 1 : -1, x = P[0] - 40 + Math.floor(i / 2) * 22, z = P[1] + side * (84 + rnd() * 8); house(x, z, 9, 8, rnd() < 0.5 ? 5 : 3.6, 0); }
  const road = new THREE.Mesh(new THREE.PlaneGeometry(320, 20).rotateX(-Math.PI / 2), (() => { const m = RL.pbr('road', 12).clone(); m.map = m.map.clone(); m.map.repeat.set(26, 2); m.normalMap = m.normalMap.clone(); m.normalMap.repeat.set(26, 2); m.roughnessMap = m.roughnessMap.clone(); m.roughnessMap.repeat.set(26, 2); m.color = new THREE.Color('#bbbbbb'); return m; })()); road.position.set(P[0], py + 0.1, P[1] - 30); scene.add(road); const road2 = road.clone(); road2.position.z = P[1] + 30; scene.add(road2);
  const plaza = new THREE.Mesh(new THREE.BoxGeometry(64, 0.5, 44), (() => { const m = RL.pbr('cobble', 4).clone(); for (const k of ['map', 'normalMap', 'roughnessMap']) { m[k] = m[k].clone(); m[k].repeat.set(14, 10); } m.color = new THREE.Color('#d8cdb8'); return m; })()); plaza.position.set(P[0], py + 0.2, P[1]); plaza.receiveShadow = true; scene.add(plaza);
  // calçada-mosaico de fatias de tronco fóssil
  const disc = new THREE.CylinderGeometry(0.5, 0.5, 0.22, 14), discI = new THREE.InstancedMesh(disc, [sideM, capM, capM], 900), o = new THREE.Object3D(); let nd = 0;
  for (let ix = -30; ix < 30 && nd < 900; ix++) for (let iz = 0; iz < 16 && nd < 900; iz++) { const sc = 0.55 + rnd() * 0.5; o.position.set(P[0] + ix * 1.05 + (rnd() - 0.5) * 0.15, py + 0.5, P[1] + 12 + iz * 1.05 + (rnd() - 0.5) * 0.15); o.scale.set(sc, 1, sc); o.rotation.set(0, rnd() * 6, 0); o.updateMatrix(); discI.setMatrixAt(nd++, o.matrix); } discI.count = nd; discI.receiveShadow = true; scene.add(discI);
  // escadaria de toras deitadas
  for (let st = 0; st < 7; st++) { const q = stoneTrunk(12, 0.72); q.rotation.set(0, 0, Math.PI / 2); q.position.set(P[0] - 8, py + 0.8 + st * 0.62, P[1] - 14 - st * 1.15); scene.add(q); }
  ANCH.escada = [P[0] - 8, py + 2.9, P[1] - 18];
  // canteiros redondos cercados de fatias + monumento de troncos em pé
  for (const [cx, cz] of [[-18, -8], [18, -8], [-18, 9], [18, 9]]) { const bed = new THREE.Mesh(new THREE.CylinderGeometry(4, 4, 0.6, 24), new THREE.MeshStandardMaterial({ map: C.T.grass, color: '#a8c27a', roughness: 1 })); bed.position.set(P[0] + cx, py + 0.8, P[1] + cz); scene.add(bed); for (let a = 0; a < 20; a++) { const an = a / 20 * 6.283, d = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.9, 12), [sideM, capM, capM]); d.position.set(P[0] + cx + Math.cos(an) * 4.2, py + 0.8, P[1] + cz + Math.sin(an) * 4.2); scene.add(d); } }
  for (const [dx, dz, H, r] of [[0, 0, 6.5, 1.1], [2.6, 1.2, 4.6, 0.8], [-2.4, 1.6, 3.3, 0.7]]) { const m = stoneTrunk(H, r); m.position.set(P[0] + dx, py + 0.5 + H / 2, P[1] + dz); scene.add(m); } ANCH.monumento = [P[0], py + 4, P[1]];
  ANCH.cidade = [P[0], py + 4, P[1]];
  // postes de luz simples
  for (let i = 0; i < 14; i++) { const x = P[0] - 63 + i * 9.5, z = P[1] + (i % 2 ? 36 : -38), g = new THREE.Group(); const pl = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.1, 5, 6).translate(0, 2.5, 0), new THREE.MeshStandardMaterial({ color: '#2b2b2b' })); const lp = new THREE.Mesh(new THREE.SphereGeometry(0.28, 10, 8), new THREE.MeshStandardMaterial({ color: '#fff4d0', emissive: '#ffd890', emissiveIntensity: 0.6 })); lp.position.y = 5.1; g.add(pl, lp); g.position.set(x, groundH(x, z), z); scene.add(g); }
}
