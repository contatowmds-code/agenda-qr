// real.js — camada de realismo do novo3d (adaptada do motor stick3d aprovado pelo dono): árvores de galhos reais com cartões de folhas,
// capim por cartões, casas detalhadas (janelas com veneziana, telhado de telha PBR, chaminé, sacada), fumaça. Tudo procedural + texturas PBR CC0 de /assets/ph.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
const tl = new THREE.TextureLoader(), cacheT = new Map();
const rng = seed => { let s = seed >>> 0; return () => (s = (s * 1664525 + 1013904223) >>> 0) / 4294967296; };
export { rng, THREE };
export function pbr(name, tileM = 4) {
  const key = name + '|' + tileM; if (cacheT.has(key)) return cacheT.get(key);
  const L = (f, srgb) => { const t = tl.load(`/assets/ph/${name}_${f}.jpg`); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t; };
  const m = new THREE.MeshStandardMaterial({ map: L('diff', true), normalMap: L('nor'), roughnessMap: L('rough'), roughness: 1, metalness: 0 });
  cacheT.set(key, m); return m;
}
export function metricUV(geo, tileM = 4) {
  const g = geo.index ? geo.toNonIndexed() : geo; const p = g.attributes.position, n = g.attributes.normal; const uv = new Float32Array(p.count * 2);
  for (let i = 0; i < p.count; i++) { const nx = Math.abs(n.getX(i)), ny = Math.abs(n.getY(i)), nz = Math.abs(n.getZ(i));
    let u, v; if (ny >= nx && ny >= nz) { u = p.getX(i); v = p.getZ(i); } else if (nx >= nz) { u = p.getZ(i); v = p.getY(i); } else { u = p.getX(i); v = p.getY(i); }
    uv[i * 2] = u / tileM; uv[i * 2 + 1] = v / tileM; }
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); return g;
}

// ---------- terreno 3 camadas (PBR splat) com malha densa ----------
// atlas procedural: metade esquerda = ramo de conífera (agulhas), direita = cacho de folhas largas
let _atlas = null;
function leafAtlas() { if (_atlas) return _atlas; const c = document.createElement('canvas'); c.width = 1024; c.height = 512; const x = c.getContext('2d'); const Rn = rng(77); x.clearRect(0, 0, 1024, 512);
  // ramo de conífera: haste central + agulhas densas dos dois lados
  x.save(); x.translate(256, 500);
  x.strokeStyle = '#3d2a1a'; x.lineWidth = 5; x.beginPath(); x.moveTo(0, 0); x.quadraticCurveTo(6, -250, 0, -470); x.stroke();
  for (let i = 0; i < 95; i++) { const t = i / 95, y = -t * 460, side = i % 2 ? 1 : -1, len = (1 - t * .72) * 200 * (.75 + Rn() * .4); const g = 48 + t * 40 + Rn() * 30; x.strokeStyle = `rgb(${34 + Rn() * 26 | 0},${g + 70 | 0},${28 + Rn() * 20 | 0})`; x.lineWidth = 3.4 + Rn() * 2; x.lineCap = 'round';
    x.beginPath(); x.moveTo(0, y); x.quadraticCurveTo(side * len * .5, y - 12 - len * .12, side * len, y - 30 - len * .3); x.stroke(); }
  x.restore();
  // cacho de folhas largas (elipses sobrepostas, nervura clara)
  for (let i = 0; i < 80; i++) { const px = 530 + Rn() * 470, py = 40 + Rn() * 440, a = Rn() * 6.283, w = 30 + Rn() * 34, h = 14 + Rn() * 16, k = Rn();
    x.save(); x.translate(px, py); x.rotate(a); x.fillStyle = `rgb(${46 + k * 60 | 0},${110 + k * 80 | 0},${34 + k * 34 | 0})`; x.beginPath(); x.ellipse(0, 0, w, h, 0, 0, 7); x.fill(); x.strokeStyle = 'rgba(210,235,150,.55)'; x.lineWidth = 1.6; x.beginPath(); x.moveTo(-w, 0); x.lineTo(w, 0); x.stroke(); x.restore(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; _atlas = t; return t; }
const leafMatCache = {};
function leafM(kind) { if (leafMatCache[kind]) return leafMatCache[kind]; const m = new THREE.MeshStandardMaterial({ map: leafAtlas(), alphaTest: .5, side: THREE.DoubleSide, roughness: .9, metalness: 0, color: kind === 'broad' ? '#e8ffd0' : '#ffffff' }); m.emissive = new THREE.Color('#1c3410'); m.emissiveMap = m.map; m.emissiveIntensity = .55; leafMatCache[kind] = m; return m; }
let _bark = null; function barkM() { if (_bark) return _bark; _bark = pbr('timber', 2.5).clone(); _bark.color = new THREE.Color('#6b5240'); _bark.map = _bark.map.clone(); _bark.map.repeat.set(1, 1); return _bark; }
const CARD_A = [0.0, 0.0, 0.5, 1.0], CARD_B = [0.52, 0.0, 1.0, 1.0];

function card(w, h, uvr, pos, dirOut, droop, roll, seedv) { // cartão com base no ponto pos e ponta para dirOut
  const g = new THREE.PlaneGeometry(w, h, 1, 2); g.translate(0, h / 2, 0); const p = g.attributes.position, uv = g.attributes.uv;
  for (let i = 0; i < p.count; i++) { const v = p.getY(i) / h; p.setZ(i, p.getZ(i) + Math.sin(v * 3 + seedv) * .05 * h - v * v * droop * h); uv.setXY(i, uvr[0] + uv.getX(i) * (uvr[2] - uvr[0]), uvr[1] + uv.getY(i) * (uvr[3] - uvr[1])); }
  g.rotateZ(roll); g.rotateX(Math.PI / 2 - .12); g.rotateY(Math.atan2(dirOut.x, dirOut.z)); g.translate(pos.x, pos.y, pos.z); return g; }
function tube(pts, r0, r1, seg = 6, tile = 3) { const c = new THREE.CatmullRomCurve3(pts); const g = new THREE.TubeGeometry(c, Math.max(4, pts.length * 3), r0, seg, false); const p = g.attributes.position, n = g.attributes.normal; // afunila
  const N = Math.max(4, pts.length * 3); for (let i = 0; i <= N; i++) for (let j = 0; j <= seg; j++) { const k = i * (seg + 1) + j; const u = i / N; const sc = (r0 + (r1 - r0) * u) / r0; const q = c.getPoint(u); p.setXYZ(k, q.x + (p.getX(k) - q.x) * sc, q.y + (p.getY(k) - q.y) * sc, q.z + (p.getZ(k) - q.z) * sc); }
  g.computeVertexNormals(); const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 2, uv.getY(i) * (c.getLength() / tile)); return g; }
export function makeTree(kind = 'araucaria', seed = 1) {
  const Rn = rng(seed * 7919 + 3), tr = [], fo = []; const V = (x, y, z) => new THREE.Vector3(x, y, z);
  if (kind === 'broad') { // árvore folhosa: tronco com bifurcações e copa de cachos de folhas
    const Ht = 8 + Rn() * 5, bw = .3 + Rn() * .12, lean = (Rn() - .5) * .6;
    tr.push(tube([V(0, 0, 0), V(lean * .3, Ht * .35, 0), V(lean * .6, Ht * .62, lean * .2)], bw, bw * .55, 8));
    const nb = 7 + Math.floor(Rn() * 3), cl = (c, sz) => { const g = new THREE.PlaneGeometry(sz, sz * .9); g.rotateX((Rn() - .5) * 1.6); g.rotateY(Rn() * 6.283); g.rotateZ((Rn() - .5) * 1.2); const p = g.attributes.uv; for (let i = 0; i < p.count; i++) p.setXY(i, CARD_B[0] + p.getX(i) * (CARD_B[2] - CARD_B[0]), CARD_B[1] + p.getY(i) * (CARD_B[3] - CARD_B[1])); g.translate(c.x, c.y, c.z); return g; };
    for (let i = 0; i < nb; i++) { const a = i / nb * 6.283 + Rn() * .5, y0 = Ht * (.5 + Rn() * .22), len = Ht * (.32 + Rn() * .2); const b = V(lean * .6, y0, 0), tip = V(b.x + Math.cos(a) * len, y0 + len * (.45 + Rn() * .4), Math.sin(a) * len);
      tr.push(tube([b, V((b.x + tip.x) / 2, y0 + len * .15, (b.z + tip.z) / 2), tip], .12, .035, 5, 2));
      for (let c = 0; c < 13; c++) { const u = .3 + Rn() * .85; fo.push(cl(V(b.x + (tip.x - b.x) * u + (Rn() - .5) * 2.2, b.y + (tip.y - b.y) * u + (Rn() - .2) * 1.8, b.z + (tip.z - b.z) * u + (Rn() - .5) * 2.2), 2.2 + Rn() * 1.6)); } }
    for (let c = 0; c < 22; c++) fo.push(cl(V(lean * .6 + (Rn() - .5) * 4, Ht * (.78 + Rn() * .35), (Rn() - .5) * 4), 2.6 + Rn() * 1.6)); }
  else if (kind === 'araucaria') { const Ht = 17 + Rn() * 8, bw = .34 + Rn() * .12; const lean = (Rn() - .5) * .8;
    tr.push(tube([V(0, 0, 0), V(lean * .3, Ht * .35, lean * .2), V(lean * .6, Ht * .72, -lean * .3), V(lean, Ht, 0)], bw, bw * .35, 8));
    const nb = 11 + Math.floor(Rn() * 5); for (let i = 0; i < nb; i++) { const f = i / nb, y0 = Ht * (.62 + f * .38), a0 = Rn() * 6.283, nbr = 5 + Math.floor(Rn() * 2);
      for (let k = 0; k < nbr; k++) { const a = a0 + k / nbr * 6.283 + Rn() * .4, len = (1.8 + (1 - Math.abs(f - .35) * 1.1) * 3.6) * (.9 + Rn() * .3) * (1.15 - f * .55); const up = .6 + f * 1.4; const base = V(lean * (y0 / Ht), y0, 0);
        const mid = V(base.x + Math.cos(a) * len * .5, y0 + .25, Math.sin(a) * len * .5), tip = V(base.x + Math.cos(a) * len, y0 + up * .8, Math.sin(a) * len); tr.push(tube([base, mid, tip], .09, .03, 4, 2));
        const d = V(Math.cos(a), 0, Math.sin(a)); for (let c = 0; c < 6; c++) { const u = .35 + c * .13; const pt = V(base.x + Math.cos(a) * len * u, y0 + up * .8 * u * u + .1, Math.sin(a) * len * u); fo.push(card(1.5 + Rn() * .7, 1.9 + Rn() * .8, Rn() < .5 ? CARD_B : CARD_A, pt, d.clone().add(V((Rn() - .5) * .8, 0, (Rn() - .5) * .8)), .12, (Rn() - .5) * 1.4, Rn() * 6)); }
        for (let c = 0; c < 3; c++) fo.push(card(1.8, 1.3, CARD_B, V(tip.x + (Rn() - .5), tip.y + c * .12, tip.z + (Rn() - .5)), d, .02, Rn() * 6.283, Rn() * 6)); } }
    for (let i = 0; i < 6; i++) { const y0 = Ht * (.35 + Rn() * .25), a = Rn() * 6.283; tr.push(tube([V(0, y0, 0), V(Math.cos(a) * .9, y0 - .3, Math.sin(a) * .9), V(Math.cos(a) * 1.7, y0 - 1.2, Math.sin(a) * 1.7)], .05, .015, 4, 2)); } }
  else { // pinus / conífera de reflorestamento
    const Ht = 14 + Rn() * 7; tr.push(tube([V(0, 0, 0), V((Rn() - .5) * .3, Ht * .5, 0), V((Rn() - .5) * .3, Ht, (Rn() - .5) * .3)], .26, .05, 7));
    const nb = 20; for (let i = 0; i < nb; i++) { const f = i / nb, y0 = Ht * (.22 + f * .76), len = (3.2 * (1 - f) + .7) * (.85 + Rn() * .3); const nbr = 5; const a0 = Rn() * 6.283;
      for (let k = 0; k < nbr; k++) { const a = a0 + k / nbr * 6.283 + Rn() * .5, d = V(Math.cos(a), 0, Math.sin(a)); const pt = u => V(Math.cos(a) * len * u, y0 - u * u * .5 + (1 - f) * .3, Math.sin(a) * len * u);
        tr.push(tube([V(0, y0, 0), pt(.5), pt(1)], .06, .02, 4, 2)); for (let c = 0; c < 4; c++) fo.push(card(1.4 + Rn() * .6, 1.6 + Rn() * .5, Rn() < .6 ? CARD_B : CARD_A, pt(.28 + c * .2), d.clone().add(V((Rn() - .5) * .5, 0, (Rn() - .5) * .5)), .18, (Rn() - .5), Rn() * 6)); } } }
  const Mg = a => mergeGeometries(a.map(g => { const q = g.index ? g.toNonIndexed() : g; for (const k of Object.keys(q.attributes)) if (!['position', 'normal', 'uv'].includes(k)) q.deleteAttribute(k); if (!q.attributes.normal) q.computeVertexNormals(); return q; }));
  const F = Mg(fo); { const p = F.attributes.position, n = F.attributes.normal; const bb = new THREE.Box3().setFromBufferAttribute(p); const cy = (bb.min.y + bb.max.y) / 2 - (bb.max.y - bb.min.y) * .2; for (let i = 0; i < p.count; i++) { const v = new THREE.Vector3(p.getX(i), (p.getY(i) - cy) * .6 + .25, p.getZ(i)).normalize(); n.setXYZ(i, v.x, v.y, v.z); } }
  return { trunk: Mg(tr), foliage: F };
}
// campo de árvores em células (culling por célula): items [{x,y,z,s,ry}]
export function treeField(kind, items, { variants = 4, cell = 70, seed = 1 } = {}) {
  const V = Array.from({ length: variants }, (_, i) => makeTree(kind, seed * 31 + i)); const grp = new THREE.Group();
  const bark = barkM(), fol = leafM(kind === 'broad' ? 'broad' : 'conif'); const cells = new Map();
  items.forEach((it, i) => { const k = Math.floor(it.x / cell) + ',' + Math.floor(it.z / cell) + ',' + (i % variants); (cells.get(k) || cells.set(k, []).get(k)).push(it); });
  const M = new THREE.Matrix4(), q = new THREE.Quaternion(), S = new THREE.Vector3(), P = new THREE.Vector3(), col = new THREE.Color(); const Rr = rng(seed + 9);
  for (const [k, arr] of cells) { const vi = +k.split(',')[2]; for (const [geo, mat, isF] of [[V[vi].trunk, bark, false], [V[vi].foliage, fol, true]]) { const im = new THREE.InstancedMesh(geo, mat, arr.length);
      arr.forEach((it, i) => { q.setFromEuler(new THREE.Euler(0, it.ry ?? Rr() * 6.283, 0)); const s = it.s || 1; S.set(s, s, s); P.set(it.x, it.y - .15, it.z); M.compose(P, q, S); im.setMatrixAt(i, M); const v = .82 + Rr() * .3; col.setRGB(isF ? v * .95 : v, v, isF ? v * .9 : v); im.setColorAt(i, col); });
      im.castShadow = true; im.receiveShadow = true; im.computeBoundingSphere(); grp.add(im); } }
  return grp;
}
// ---------- capim e flores por cartões (textura de lâminas gerada com alfa) ----------
function grassTex(kind) { const c = document.createElement('canvas'); c.width = 256; c.height = 256; const x = c.getContext('2d'); const Rn = rng(kind === 'flower' ? 91 : 17); x.clearRect(0, 0, 256, 256);
  const n = kind === 'flower' ? 14 : 70; for (let i = 0; i < n; i++) { const bx = 10 + Rn() * 236, h = 70 + Rn() * 170, lean = (Rn() - .5) * 60; const t = Rn(); const gcol = kind === 'dry' ? [170 + Rn() * 40, 150 + Rn() * 30, 80] : [70 + t * 70, 130 + t * 70, 40 + t * 30];
    x.strokeStyle = `rgb(${gcol[0]|0},${gcol[1]|0},${gcol[2]|0})`; x.lineWidth = 1.6 + Rn() * 2.6; x.lineCap = 'round'; x.beginPath(); x.moveTo(bx, 256); x.quadraticCurveTo(bx + lean * .2, 256 - h * .6, bx + lean, 256 - h); x.stroke();
    if (kind === 'flower' && i % 2) { const col = ['#fff7e0', '#f6e04a', '#e86aa0', '#ffffff', '#b58ae8'][i % 5]; x.fillStyle = col; for (let k = 0; k < 6; k++) { x.beginPath(); x.ellipse(bx + lean + Math.cos(k) * 9, 256 - h + Math.sin(k) * 9, 6, 4, k, 0, 7); x.fill(); } x.fillStyle = '#d9a200'; x.beginPath(); x.arc(bx + lean, 256 - h, 4, 0, 7); x.fill(); } }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; }
export function grassField(items, { kind = 'grass', cell = 40, w = 1.1, h = .75 } = {}) {
  const tex = grassTex(kind); const mat = new THREE.MeshStandardMaterial({ map: tex, alphaTest: .5, side: THREE.DoubleSide, roughness: 1 });
  const g1 = new THREE.PlaneGeometry(w, h); g1.translate(0, h / 2, 0); const g2 = g1.clone().rotateY(Math.PI / 3), g3 = g1.clone().rotateY(-Math.PI / 3); const geo = mergeGeometries([g1, g2, g3]);
  const grp = new THREE.Group(), cells = new Map(); items.forEach(it => { const k = Math.floor(it.x / cell) + ',' + Math.floor(it.z / cell); (cells.get(k) || cells.set(k, []).get(k)).push(it); });
  const M = new THREE.Matrix4(), q = new THREE.Quaternion(), S = new THREE.Vector3(), P = new THREE.Vector3(), col = new THREE.Color(), Rr = rng(5);
  for (const arr of cells.values()) { const im = new THREE.InstancedMesh(geo, mat, arr.length); arr.forEach((it, i) => { q.setFromEuler(new THREE.Euler(0, Rr() * 6.283, 0)); const s = it.s || 1; S.set(s, s * (.8 + Rr() * .6), s); P.set(it.x, it.y - .02, it.z); M.compose(P, q, S); im.setMatrixAt(i, M); const v = .75 + Rr() * .45; col.setRGB(v, v * (.95 + Rr() * .1), v * .85); im.setColorAt(i, col); }); im.receiveShadow = true; im.computeBoundingSphere(); grp.add(im); }
  return grp; }

// ---------- gente proporcional (1,55-1,85 m): corpo articulado com roupa em tecido PBR, cabelo, chapéu; ciclo de caminhada ----------
const SKINS = ['#f1c9a5', '#e0ac82', '#c68a5e', '#a8714a', '#8a5a3a', '#f4d6b8'], HAIR = ['#2b1d14', '#4a3020', '#7a5230', '#c9a15a', '#1c1c1c', '#8a8a8a'];
export function house({ w = 9, d = 7, floors = 2, pitch = 40, wall = 'wall', wood = 'timber', roof = 'roof', base = 'rock', wallColor = '#f1ead9', roofColor = '#c9b9b0', balcony = true, overhang = 1.1, seed = 1, shutters = '#2f6b3a' } = {}) {
  const R = rng(seed), G = new THREE.Group(); const fh = 2.8, H = floors * fh, bh = 0.7;
  const mWall = pbr(wall, 3).clone(); mWall.color = new THREE.Color(wallColor); const mWood = pbr(wood, 2.5), mRoof = pbr(roof, 2.2).clone(); mRoof.color = new THREE.Color(roofColor); const mBase = pbr(base, 2.5);
  const add = (geo, mat, x, y, z, tile, cast = true) => { const g2 = metricUV(geo, tile); const m = new THREE.Mesh(g2, mat); m.position.set(x, y, z); m.castShadow = cast; m.receiveShadow = true; G.add(m); return m; };
  add(new THREE.BoxGeometry(w + .24, bh, d + .24), mBase, 0, bh / 2 - .1, 0, 2.5);
  // andar térreo em alvenaria e superior em madeira (chalé alpino); com 1 andar tudo em reboco
  const lowH = floors > 1 ? fh : H; add(new THREE.BoxGeometry(w, lowH, d), mWall, 0, bh - .1 + lowH / 2, 0, 3);
  if (floors > 1) add(new THREE.BoxGeometry(w + .1, H - fh, d + .1), mWood, 0, bh - .1 + fh + (H - fh) / 2, 0, 2.5);
  const yTop = bh - .1 + H;
  // telhado: duas águas com beiral largo; geometria extrudada (triângulo) + duas placas
  const run = w / 2 + overhang, rise = Math.tan(pitch * Math.PI / 180) * (w / 2), len = d + overhang * 1.6, slope = Math.hypot(run, rise * run / (w / 2));
  const ang = Math.atan2(rise * run / (w / 2), run);
  for (const s of [-1, 1]) { const pl = new THREE.BoxGeometry(slope, .14, len); const g2 = metricUV(pl, 2.2); const m = new THREE.Mesh(g2, mRoof); m.castShadow = m.receiveShadow = true; m.position.set(s * run / 2, yTop + rise * (run / (w / 2)) / 2 + .02, 0); m.rotation.z = -s * ang; G.add(m); }
  const gab = new THREE.Shape([new THREE.Vector2(-w / 2, 0), new THREE.Vector2(w / 2, 0), new THREE.Vector2(0, rise)]); const gg = new THREE.ExtrudeGeometry(gab, { depth: d, bevelEnabled: false }); gg.translate(0, 0, -d / 2); add(gg, floors > 1 ? mWood : mWall, 0, yTop, 0, 2.5);
  // cumeeira
  const rid = new THREE.Mesh(new THREE.BoxGeometry(.3, .22, len), mRoof); rid.position.set(0, yTop + rise + .04, 0); rid.castShadow = true; G.add(rid);
  // chaminé
  const ch = add(new THREE.BoxGeometry(.7, 2.2, .7), pbr('brick', 1.2), w * .22, yTop + rise * .55 + .7, -d * .18, 1.2); add(new THREE.BoxGeometry(.9, .12, .9), mBase, w * .22, yTop + rise * .55 + 1.85, -d * .18, 1);
  // aberturas
  const glass = new THREE.MeshStandardMaterial({ color: '#2b3b48', roughness: .06, metalness: .1, envMapIntensity: 1.6 }); const frameM = new THREE.MeshStandardMaterial({ color: '#f4f1ea', roughness: .6 }); const shutM = new THREE.MeshStandardMaterial({ color: shutters, roughness: .75 });
  const win = (x, y, z, ry, ww = 1.2, hh = 1.35) => { const gp = new THREE.Group(); gp.add(new THREE.Mesh(new THREE.BoxGeometry(ww + .16, hh + .16, .1), frameM)); const gl2 = new THREE.Mesh(new THREE.BoxGeometry(ww, hh, .08), glass); gl2.position.z = .02; gp.add(gl2);
    const cr = new THREE.Mesh(new THREE.BoxGeometry(.05, hh, .1), frameM); gp.add(cr); const cr2 = new THREE.Mesh(new THREE.BoxGeometry(ww, .05, .1), frameM); gp.add(cr2); const sill = new THREE.Mesh(new THREE.BoxGeometry(ww + .3, .08, .28), frameM); sill.position.set(0, -hh / 2 - .1, .1); gp.add(sill);
    for (const s of [-1, 1]) { const sh = new THREE.Mesh(new THREE.BoxGeometry(ww * .48, hh, .05), shutM); sh.position.set(s * (ww / 2 + ww * .26), 0, .02); gp.add(sh); }
    gp.position.set(x, y, z); gp.rotation.y = ry; gp.traverse(o => { o.castShadow = true; }); G.add(gp); };
  const nW = Math.max(2, Math.round(w / 3.1)), nD = Math.max(2, Math.round(d / 3.3));
  for (let f = 0; f < floors; f++) { const y = bh - .1 + f * fh + 1.55;
    for (let i = 0; i < nW; i++) { const x = (i - (nW - 1) / 2) * (w / nW); if (f === 0 && Math.abs(x) < .8 && true) continue; win(x, y, d / 2 + (f ? .07 : .01), 0); win(x, y, -d / 2 - .01, Math.PI); }
    for (let i = 0; i < nD; i++) { const z = (i - (nD - 1) / 2) * (d / nD); win(w / 2 + (f ? .07 : .01), y, z, Math.PI / 2); win(-w / 2 - .01, y, z, -Math.PI / 2); } }
  // porta com moldura e degraus
  const door = new THREE.Mesh(new THREE.BoxGeometry(.95, 2.1, .08), new THREE.MeshStandardMaterial({ color: '#5a3820', roughness: .55 })); door.position.set(0, bh - .1 + 1.05, d / 2 + .04); door.castShadow = true; G.add(door);
  const dfr = new THREE.Mesh(new THREE.BoxGeometry(1.2, 2.3, .06), frameM); dfr.position.set(0, bh - .1 + 1.15, d / 2 + .01); G.add(dfr);
  add(new THREE.BoxGeometry(1.8, .16, 1.0), mBase, 0, .08, d / 2 + .6, 2); add(new THREE.BoxGeometry(1.5, .16, .6), mBase, 0, -.0, d / 2 + 1.2, 2);
  // sacada de madeira com guarda-corpo e vasos (chalé alpino)
  if (balcony && floors > 1) { const y0 = bh - .1 + fh; add(new THREE.BoxGeometry(w * .8, .12, 1.5), mWood, 0, y0, d / 2 + .75, 2.5); const rail = (x0, z0, l, ry) => { const rg = new THREE.Group(); const top = new THREE.Mesh(new THREE.BoxGeometry(l, .07, .07), mWood); top.position.y = 1.02; rg.add(top); for (let i = 0; i <= Math.round(l / .13); i++) { const b = new THREE.Mesh(new THREE.BoxGeometry(.035, .95, .035), mWood); b.position.set(-l / 2 + i * l / Math.round(l / .13), .55, 0); rg.add(b); } rg.position.set(x0, y0, z0); rg.rotation.y = ry; rg.traverse(o => { o.castShadow = true; }); G.add(rg); };
    rail(0, d / 2 + 1.45, w * .8, 0); rail(-w * .4, d / 2 + .75, 1.5, Math.PI / 2); rail(w * .4, d / 2 + .75, 1.5, Math.PI / 2);
    for (const s of [-1, 1]) { const pot = new THREE.Mesh(new THREE.CylinderGeometry(.16, .12, .22, 10), new THREE.MeshStandardMaterial({ color: '#a4552f', roughness: .8 })); pot.position.set(s * w * .3, y0 + 1.15, d / 2 + 1.45); G.add(pot); const fl = new THREE.Mesh(new THREE.IcosahedronGeometry(.28, 1), new THREE.MeshStandardMaterial({ color: ['#d62c3a', '#e8a317', '#e6498d'][(seed + s) % 3 | 0] || '#d62c3a', roughness: .9 })); fl.scale.y = .6; fl.position.set(s * w * .3, y0 + 1.42, d / 2 + 1.45); G.add(fl); } }
  G.userData = { w, d, H, ridge: yTop + rise, chimney: new THREE.Vector3(w * .22, yTop + rise * .55 + 2, -d * .18) };
  return G;
}

export function smokePuffs(n = 10) { const g = new THREE.Group(); const mat = new THREE.MeshBasicMaterial({ color: '#e9edf1', transparent: true, opacity: .4, depthWrite: false, fog: true }); for (let i = 0; i < n; i++) { const m = new THREE.Mesh(new THREE.IcosahedronGeometry(1, 2), mat.clone()); m.userData.k = i; g.add(m); } g.userData.update = (t, rise = 7) => g.children.forEach(m => { const k = m.userData.k, u = ((t * .22 + k / n) % 1); m.position.set(Math.sin(u * 4 + k) * .5 + u * 2.5, u * rise, Math.cos(u * 3 + k) * .4); m.scale.setScalar(.35 + u * 1.9); m.material.opacity = .42 * (1 - u) * Math.min(1, u * 8); }); return g; }
