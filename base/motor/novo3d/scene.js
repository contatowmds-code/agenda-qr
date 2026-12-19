import * as THREE from 'three';
import { Sky } from 'three/addons/objects/Sky.js';
import { Water } from 'three/addons/objects/Water.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import * as RL from './real.js';

const W = innerWidth, H = innerHeight;
const renderer = new THREE.WebGLRenderer({ canvas: document.getElementById('c'), antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(1); renderer.setSize(W, H, false);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 0.62;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(40, W / H, 0.5, 9000);
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), lerp = (a, b, k) => a + (b - a) * k;
const sm = (x) => { x = clamp(x); return x * x * (3 - 2 * x); }, sm5 = (x) => { x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10); };
const eob = (x) => { x = clamp(x); const c = 1.70158, d = c + 1; return 1 + d * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); }; // easeOutBack
const rng = (s) => () => ((s = (s * 16807) % 2147483647) / 2147483647);
const TL = await (await fetch(new URLSearchParams(location.search).get('tl') || '/timeline.json')).json();
const WLD = Object.assign({ terrain: 'urban', bridge: false, traffic: false, boats: false, gulls: false, buoys: false, props: [] }, TL.world || {});
const ANCH = {}; // âncoras nomeadas: @nome nos planos de câmera
window.DURATION = TL.duration; TL.modeAt = (t) => { let m = TL.modes[0].mode; for (const q of TL.modes) if (t >= q.t) m = q.mode; return m; };

// ---------- texturas ----------
const tl = new THREE.TextureLoader(), tex = (u, srgb = true, rep = 1) => { const t = tl.load(u); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rep, rep); t.anisotropy = 8; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t; };
function waterNormals() { const N = 512, c = document.createElement('canvas'); c.width = c.height = N; const g = c.getContext('2d'), im = g.createImageData(N, N), h = new Float32Array(N * N), r = rng(7);
  const waves = Array.from({ length: 26 }, () => ({ kx: Math.round((r() - 0.5) * 22), ky: Math.round((r() - 0.5) * 22), a: 0.2 + r() * 0.8, p: r() * 6.28 })).filter(w => w.kx || w.ky);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { let s = 0; for (const w of waves) s += w.a / Math.hypot(w.kx, w.ky) * Math.sin(((w.kx * x + w.ky * y) / N) * 6.2832 + w.p); h[y * N + x] = s; }
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const dx = h[y * N + (x + 1) % N] - h[y * N + (x + N - 1) % N], dy = h[((y + 1) % N) * N + x] - h[((y + N - 1) % N) * N + x], nx = -dx * 13, ny = -dy * 13, nz = 1, l = Math.hypot(nx, ny, nz); const i = (y * N + x) * 4; im.data[i] = (nx / l * 0.5 + 0.5) * 255; im.data[i + 1] = (ny / l * 0.5 + 0.5) * 255; im.data[i + 2] = (nz / l * 0.5 + 0.5) * 255; im.data[i + 3] = 255; }
  g.putImageData(im, 0, 0); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; return t; }
function noiseTex(base, var1 = 24, N = 512, seed = 3, streak = 0) { const c = document.createElement('canvas'); c.width = c.height = N; const g = c.getContext('2d'), r = rng(seed); g.fillStyle = base; g.fillRect(0, 0, N, N);
  for (let i = 0; i < 9000; i++) { const v = (r() - 0.5) * var1 * 2; g.fillStyle = v > 0 ? `rgba(255,255,255,${Math.abs(v) / 255})` : `rgba(0,0,0,${Math.abs(v) / 255})`; const w = streak ? 1 + r() * 2 : 2 + r() * 6, h = streak ? 8 + r() * 40 : 2 + r() * 6; g.fillRect(r() * N, r() * N, w, h); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }
const T = { grass: tex('/assets/ph/grass_diff.jpg', true, 90), grassN: tex('/assets/ph/grass_nor.jpg', false, 90), rock: tex('/assets/ph/rock_diff.jpg', true, 30), road: tex('/assets/ph/road_diff.jpg', true, 1), roadN: tex('/assets/ph/road_nor.jpg', false, 1), roadR: tex('/assets/ph/road_rough.jpg', false, 1), wn: waterNormals() };
T.road.repeat.set(60, 2); T.roadN.repeat.set(60, 2); T.roadR.repeat.set(60, 2);
const steelTex = noiseTex('#8e949a', 26, 512, 5, 1), steelDark = noiseTex('#4c5258', 20, 512, 9, 1), concTex = noiseTex('#b9b6ad', 22, 512, 11, 0), rustTex = noiseTex('#6b4a38', 30, 256, 13, 1), paintTex = noiseTex('#a9afb5', 9, 512, 17, 1), paintTexD = noiseTex('#7d858d', 10, 512, 19, 1);
const M = {
  steel: new THREE.MeshStandardMaterial({ map: steelTex, color: '#cfd5da', metalness: 0.75, roughness: 0.42, envMapIntensity: 1.1 }),
  steelRed: new THREE.MeshStandardMaterial({ map: paintTex, color: '#ffffff', metalness: 0.35, roughness: 0.48, envMapIntensity: 1.0 }),
  steelD: new THREE.MeshStandardMaterial({ map: paintTexD, color: '#ffffff', metalness: 0.5, roughness: 0.4 }),
  conc: new THREE.MeshStandardMaterial({ map: concTex, color: '#cfccc2', roughness: 0.92 }),
  road: new THREE.MeshStandardMaterial({ map: T.road, normalMap: T.roadN, roughnessMap: T.roadR, color: '#9a9a9a', roughness: 1 }),
  bulb: new THREE.MeshStandardMaterial({ color: '#fff3c8', emissive: '#ffd890', emissiveIntensity: 0 }),
};

// ---------- ambiente ----------
const MODES = { day: { el: 38, az: 150, exp: 0.42, fog: '#9fc3e6', fogD: 0.00028, water: '#0a7a90', lamp: 0 }, gold: { el: 7, az: 215, exp: 0.5, fog: '#f1c9a3', fogD: 0.0007, water: '#1a5a66', lamp: 0.5 }, night: { el: -4, az: 215, exp: 0.9, fog: '#1b2842', fogD: 0.0006, water: '#06121f', lamp: 1 } };
const sky = new Sky(); sky.scale.setScalar(9000); scene.add(sky);
const sun = new THREE.DirectionalLight('#fff1da', 3.4); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); const sc_ = sun.shadow.camera; Object.assign(sc_, { left: -330, right: 330, top: 150, bottom: -80, near: 10, far: 1400 }); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.8; scene.add(sun, sun.target);
const hemi = new THREE.HemisphereLight('#a9c8ee', '#4a5a3a', 0.55); scene.add(hemi);
const pm = new THREE.PMREMGenerator(renderer);
let curMode = null; const sunDir = new THREE.Vector3();
function setMode(name) { if (curMode === name) return; curMode = name; const m = MODES[name]; const phi = THREE.MathUtils.degToRad(90 - m.el), th = THREE.MathUtils.degToRad(m.az); sunDir.setFromSphericalCoords(1, phi, th);
  const u = sky.material.uniforms; u.turbidity.value = name === 'day' ? 2.2 : 7; u.rayleigh.value = name === 'day' ? 1.9 : name === 'gold' ? 2.4 : 0.4; u.mieCoefficient.value = 0.004; u.mieDirectionalG.value = 0.82; u.sunPosition.value.copy(sunDir);
  sun.position.copy(sunDir).multiplyScalar(700); sun.target.position.set(0, 20, 0); sun.intensity = name === 'night' ? 0.25 : name === 'gold' ? 2.4 : 2.3; sun.color.set(name === 'gold' ? '#ffb070' : name === 'night' ? '#6f86c8' : '#fff1da');
  scene.fog = new THREE.FogExp2(m.fog, m.fogD); renderer.toneMappingExposure = m.exp; hemi.intensity = name === 'night' ? 0.25 : 0.3;
  const envScene = new THREE.Scene(); const s2 = sky.clone(); s2.material = sky.material.clone(); envScene.add(s2); if (scene.environment) scene.environment.dispose(); scene.environment = pm.fromScene(envScene, 0, 0.1, 5000).texture; scene.environmentIntensity = name === 'night' ? 0.3 : 0.45;
  water.material.uniforms.sunDirection.value.copy(sunDir).normalize(); water.material.uniforms.waterColor.value.set(m.water); water.material.uniforms.sunColor.value.set(name === 'gold' ? '#ffb070' : '#ffffff'); M.bulb.emissiveIntensity = m.lamp * 6; lampLights.forEach(l => l.visible = m.lamp > 0); }

// ---------- água ----------
const water = new Water(new THREE.PlaneGeometry(8000, 8000), { textureWidth: 512, textureHeight: 512, waterNormals: T.wn, sunDirection: new THREE.Vector3(0.7, 0.7, 0), sunColor: 0xffffff, waterColor: 0x0b4b66, distortionScale: 2.8, fog: true, alpha: 0.96 });
function foamTex() { const N = 512, c = document.createElement('canvas'); c.width = c.height = N; const g = c.getContext('2d'), r = rng(31); g.clearRect(0, 0, N, N); g.lineCap = 'round';
  for (let i = 0; i < 520; i++) { const x = r() * N, y = r() * N, L = 10 + r() * 38, a = 0.1 + r() * 0.35; for (const ox of [-N, 0, N]) for (const oy of [-N, 0, N]) { g.strokeStyle = `rgba(255,255,255,${a})`; g.lineWidth = 0.8 + r() * 1.6; g.beginPath(); g.moveTo(x + ox - L / 2, y + oy); g.quadraticCurveTo(x + ox, y + oy - L * 0.22, x + ox + L / 2, y + oy + (r() - .5) * 3); g.stroke(); } }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(110, 110); t.anisotropy = 8; t.colorSpace = THREE.SRGBColorSpace; return t; }
const foam = new THREE.Mesh(new THREE.PlaneGeometry(6000, 6000).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: foamTex(), transparent: true, opacity: 0.42, depthWrite: false, fog: true })); foam.position.y = 0.1; scene.add(foam); const foam2 = new THREE.Mesh(foam.geometry, new THREE.MeshBasicMaterial({ map: foamTex().clone(), transparent: true, opacity: 0.22, depthWrite: false, fog: true })); foam2.material.map.repeat.set(34, 34); foam2.material.map.needsUpdate = true; foam2.position.y = 0.16; scene.add(foam2);
water.rotation.x = -Math.PI / 2; water.material.uniforms.size.value = 6.0; scene.add(water); if (WLD.inland) { water.visible = false; foam.visible = false; foam2.visible = false; }

// ---------- terreno (cidade real: Florianópolis a leste, São José/Estreito a oeste) ----------
const SHORE = 178, DECK = 27, CELL = 46;
const PH = (WLD.seed | 0) * 1.7, hN = (x, z) => Math.sin(x * 0.011 + 1.3 + PH) * Math.cos(z * 0.013) * 7 + Math.sin(x * 0.031 + z * 0.027) * 3.2 + Math.sin(z * 0.006 + 0.4) * 9;
function groundH(x, z) { if (WLD.inland) return 14 + hN(x, z) * 0.5 + sm((Math.hypot(x, z) - 520) / 420) * 70; const ax = Math.abs(x), land = sm((ax - SHORE) / 30), base = lerp(-14, 4, land);
  const sx = WLD.flip ? -x : x, isl = sx > 0, hill = isl ? sm((sx - 560) / 380) * 150 + sm((sx - 300) / 300) * 14 : sm((-sx - 950) / 450) * 105 + sm((-sx - 450) / 400) * 8;
  const closure = sm((Math.abs(z) - 1150) / 650) * 120;
  const n = hN(x, z) * sm((ax - 560) / 260) * 0.9;
  return base + (hill + n) * land + closure; }
const greenAt = (x, z, h) => WLD.terrain === 'rural' ? clamp(sm((h - 2.5) / 1.2) * 0.97) : clamp(sm((h - 150) / 50) * 0.55);
function cityTile() { const N = 512, c = document.createElement('canvas'); c.width = c.height = N; const g = c.getContext('2d'); g.fillStyle = '#8b8984'; g.fillRect(0, 0, N, N);
  const r = rng(5); for (let i = 0; i < 2500; i++) { g.fillStyle = `rgba(${r() > .5 ? 255 : 0},${r() > .5 ? 255 : 0},${r() > .5 ? 255 : 0},0.04)`; g.fillRect(r() * N, r() * N, 3 + r() * 10, 3 + r() * 10); }
  g.fillStyle = '#b4b1aa'; g.fillRect(40, 40, N - 80, N - 80); g.fillStyle = '#7b8a6a'; g.fillRect(70, 70, N - 140, N - 140); // calçada + quintal
  for (const [a, b] of [[0, 40], [N - 40, 40]]) { g.fillStyle = '#34353a'; g.fillRect(a, 0, b, N); g.fillRect(0, a, N, b); }
  g.fillStyle = '#34353a'; g.fillRect(0, 0, 40, 40); g.fillStyle = '#d9d6c9'; for (let x = 0; x < N; x += 36) { g.fillRect(x, 0, 18, 3); g.fillRect(x, N - 3, 18, 3); g.fillRect(0, x, 3, 18); g.fillRect(N - 3, x, 3, 18); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }
{ const g = new THREE.PlaneGeometry(3600, 3600, 420, 420).rotateX(-Math.PI / 2), p = g.attributes.position, gr = new Float32Array(p.count);
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), h = groundH(x, z); p.setY(i, h); gr[i] = greenAt(x, z, h); }
  g.setAttribute('aGreen', new THREE.BufferAttribute(gr, 1)); g.computeVertexNormals();
  const m = new THREE.MeshStandardMaterial({ map: cityTile(), roughness: 0.95, color: '#ffffff' });
  m.onBeforeCompile = (sh) => { sh.uniforms.tGrass = { value: T.grass };
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float aGreen;varying float vG;varying vec2 vWU;varying float vH;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvG=aGreen;vWU=position.xz;vH=position.y;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D tGrass;varying float vG;varying vec2 vWU;varying float vH;').replace('#include <map_fragment>', 'vec4 cityC=texture2D(map,vWU/46.);vec4 grC=texture2D(tGrass,vWU/9.)*vec4(.62,.8,.5,1.)*mix(1.,.55,clamp((vH-110.)/120.,0.,1.));vec4 sand=vec4(.78,.7,.52,1.);vec4 earth=texture2D(tGrass,vWU/9.)*vec4(.95,.86,.72,1.);vec4 gc=mix(cityC,earth,smoothstep(28.,58.,vH));gc=mix(gc,grC,vG);gc=mix(sand,gc,smoothstep(-1.,2.5,vH));diffuseColor*=gc;'); };
  const mesh = new THREE.Mesh(g, m); mesh.receiveShadow = true; mesh.visible = WLD.terrain !== 'none'; scene.add(mesh); }
// ----- fachadas (tileable): janelas vazadas e pele de vidro -----
function facadeTex(kind) { const N = 256, c = document.createElement('canvas'); c.width = c.height = N; const g = c.getContext('2d'), r = rng(kind === 'win' ? 3 : 4);
  if (kind === 'win') { g.fillStyle = '#efece6'; g.fillRect(0, 0, N, N); g.fillStyle = '#b9b5ac'; g.fillRect(0, N - 30, N, 30); g.fillStyle = '#e4e1da'; g.fillRect(0, N - 34, N, 5);
    const gl = g.createLinearGradient(0, 60, 0, 190); gl.addColorStop(0, '#9db6c6'); gl.addColorStop(1, '#3a566b'); g.fillStyle = '#ffffff'; g.fillRect(36, 48, 184, 148); g.fillStyle = gl; g.fillRect(42, 54, 172, 136); g.fillStyle = 'rgba(255,255,255,.35)'; g.beginPath(); g.moveTo(50, 62); g.lineTo(120, 62); g.lineTo(70, 188); g.lineTo(50, 188); g.fill(); g.fillStyle = '#eceae5'; g.fillRect(126, 62, 5, 126); g.fillStyle = 'rgba(120,150,165,.55)'; g.fillRect(24, 196, 208, 24); g.fillStyle = '#9aa3a8'; g.fillRect(24, 194, 208, 3); }
  else { const gl = g.createLinearGradient(0, 0, N, N); gl.addColorStop(0, '#7fa3b8'); gl.addColorStop(1, '#3f6178'); g.fillStyle = gl; g.fillRect(0, 0, N, N); for (let i = 0; i < 6; i++) { g.fillStyle = `rgba(255,255,255,${0.05 + r() * 0.1})`; g.fillRect(r() * N, r() * 200, 30 + r() * 80, 20 + r() * 150); }
    g.fillStyle = '#2f4658'; g.fillRect(0, N - 60, N, 60); g.fillStyle = '#cdd6dc'; g.fillRect(0, N - 64, N, 5); for (const x of [0, 128]) { g.fillStyle = '#b9c4cb'; g.fillRect(x, 0, 4, N); } g.fillStyle = 'rgba(255,255,255,.18)'; g.fillRect(0, 0, N, 3); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }
const FM = { win: new THREE.MeshStandardMaterial({ map: facadeTex('win'), vertexColors: true, roughness: 0.7, side: THREE.DoubleSide, envMapIntensity: 0.8 }), glass: new THREE.MeshStandardMaterial({ map: facadeTex('glass'), vertexColors: true, roughness: 0.18, metalness: 0.35, side: THREE.DoubleSide, envMapIntensity: 1.5 }) };
class GB { constructor() { this.p = []; this.n = []; this.u = []; this.c = []; this.i = []; }
  quad(a, b, c, d, n, uv, col) { const o = this.p.length / 3; for (const v of [a, b, c, d]) this.p.push(v[0], v[1], v[2]); for (let k = 0; k < 4; k++) { this.n.push(n[0], n[1], n[2]); this.c.push(col[0], col[1], col[2]); } for (const q of uv) this.u.push(q[0], q[1]); this.i.push(o, o + 1, o + 2, o, o + 2, o + 3); }
  tri(a, b, c, n, col) { const o = this.p.length / 3; for (const v of [a, b, c]) this.p.push(v[0], v[1], v[2]); for (let k = 0; k < 3; k++) { this.n.push(n[0], n[1], n[2]); this.c.push(col[0], col[1], col[2]); this.u.push(0.02, 0.02); } this.i.push(o, o + 1, o + 2); }
  build(mat) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(this.n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(this.u, 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(this.c, 3)); g.setIndex(this.i); const m = new THREE.Mesh(g, mat); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; scene.add(m); return m; } }
const hexc = (s) => { const c = new THREE.Color(s); return [c.r, c.g, c.b]; };
function bldg(G, cx, cz, y0, w, d, floors, fh, rot, col, tw, roofH, roofCol, uo = 0) { const h = floors * fh, cs = Math.cos(rot), sn = Math.sin(rot), hw = w / 2, hd = d / 2;
  const P = (lx, lz, y) => [cx + lx * cs - lz * sn, y, cz + lx * sn + lz * cs]; const C = [[-hw, -hd], [hw, -hd], [hw, hd], [-hw, hd]], NL = [[0, -1], [1, 0], [0, 1], [-1, 0]];
  for (let k = 0; k < 4; k++) { const a = C[k], b = C[(k + 1) % 4], len = Math.hypot(b[0] - a[0], b[1] - a[1]), nl = NL[k], n = [nl[0] * cs - nl[1] * sn, 0, nl[0] * sn + nl[1] * cs]; G.quad(P(a[0], a[1], y0), P(b[0], b[1], y0), P(b[0], b[1], y0 + h), P(a[0], a[1], y0 + h), n, [[uo, 0], [uo + len / tw, 0], [uo + len / tw, floors], [uo, floors]], col); }
  const top = y0 + h; if (roofH) { const ap = P(0, 0, top + roofH); for (let k = 0; k < 4; k++) { const a = C[k], b = C[(k + 1) % 4], A = P(a[0] * 1.08, a[1] * 1.08, top - 0.2), B = P(b[0] * 1.08, b[1] * 1.08, top - 0.2), nl = NL[k], n = [nl[0] * cs - nl[1] * sn, 0.6, nl[0] * sn + nl[1] * cs]; G.tri(A, B, ap, n, roofCol); } }
  else G.quad(P(-hw, -hd, top), P(hw, -hd, top), P(hw, hd, top), P(-hw, hd, top), [0, 1, 0], [[0.02, 0.02], [0.02, 0.02], [0.02, 0.02], [0.02, 0.02]], roofCol); }
if (WLD.terrain === 'urban') { const rb = rng(101 + (WLD.seed | 0) * 7919), WALL = ['#f0e0c2', '#d8cdb8', '#9fc1d6', '#f0c9a0', '#f5f1ea', '#7fa7c0', '#e8a98c', '#c5c0b4', '#f2d46a'], GLASS = ['#8fd0f0', '#b8e0f2', '#8fe0c0', '#f0d48a', '#7fb4e0'], HOUSE = ['#ffcf3f', '#ff7a4d', '#3fb4e0', '#f7f2e8', '#7ed06a', '#ee4b5a', '#ff9f2e', '#a77be0', '#27b59b', '#ffffff'], ROOF = ['#b5502f', '#a2452a', '#c46a3a', '#7d8084', '#8f4a36'];
  const GW = new GB(), GG = new GB(), GH = new GB(); let nB = 0, nH = 0;
  for (const sd of [-1, 1]) for (let ix = Math.ceil((SHORE + 30) / CELL); ix < 29; ix++) for (let iz = -34; iz < 34; iz++) { const x = sd * (ix * CELL + CELL / 2), z = iz * CELL + CELL / 2, ax = Math.abs(x), d0 = ax - SHORE; if (Math.abs(z) < 50 && ax < 480) continue; const h = groundH(x, z); if (h > 36 || h < 2) continue; const q = rb(); if (q < (d0 < 160 ? 0.1 : d0 < 520 ? 0.22 : 0.4)) continue;
    const zf = Math.exp(-Math.pow(z / 1000, 2)), core = d0 < 420 ? 1 : 0.35, jx = (rb() - .5) * 8, jz = (rb() - .5) * 8, rt = rb() < 0.25 ? (rb() - .5) * 0.25 : 0, fl = Math.round(6 + Math.pow(rb(), 1.8) * 22 * zf * core + rb() * 3 * core), w = 14 + rb() * 18, dd = 14 + rb() * 18, glass = fl > 13 && rb() < 0.55; const G = glass ? GG : GW;
    if (fl > 11) bldg(GW, x + jx, z + jz, h - 0.6, Math.min(w * 1.3, 34), Math.min(dd * 1.3, 34), 3, 3.4, rt, hexc(WALL[(rb() * 9) | 0]), 3.4, 0, hexc('#8f949a')); bldg(G, x + jx, z + jz, h - 0.6 + (fl > 11 ? 10 : 0), w, dd, fl, 3.1, rt, hexc(glass ? GLASS[(rb() * 5) | 0] : WALL[(rb() * 9) | 0]), 3.4, 0, hexc('#8f949a'), rb() * 3 | 0); if (fl > 9) bldg(G, x + jx + (rb() - .5) * 6, z + jz + (rb() - .5) * 6, h - 0.6 + fl * 3.1 + (fl > 11 ? 10 : 0), w * 0.42, dd * 0.42, 1, 3.4, 0, hexc('#aeb3b8'), 3.4, 0, hexc('#7f848a')); nB++; }
  for (const sd of [-1, 1]) for (let gx = 300; gx < 1500; gx += 15) for (let gz = -1500; gz < 1500; gz += 15) { const x = sd * (gx + (rb() - .5) * 8), z = gz + (rb() - .5) * 8, h = groundH(x, z); if (h < 36 || h > 185 || rb() < 0.2) continue; const e = 5, sl = Math.hypot(groundH(x + e, z) - groundH(x - e, z), groundH(x, z + e) - groundH(x, z - e)) / (2 * e); if (sl > 0.85) continue;
    const gxx = groundH(x + 4, z) - groundH(x - 4, z), gzz = groundH(x, z + 4) - groundH(x, z - 4), w = 5 + rb() * 8, d = 5 + rb() * 6, mn = Math.min(groundH(x - 4, z), groundH(x + 4, z), groundH(x, z - 4), groundH(x, z + 4)); bldg(GH, x, z, mn - 0.4, w, d, 1 + ((rb() * 3) | 0), 3.0, -Math.atan2(gzz, gxx) + Math.round(rb() * 2) * Math.PI / 2 + (rb() - .5) * 0.35, hexc(HOUSE[(rb() * 10) | 0]), 3.0, 2.0 + rb() * 0.8, hexc(ROOF[(rb() * 5) | 0]), (rb() * 3) | 0); nH++; }
  GW.build(FM.win); GG.build(FM.glass); GH.build(FM.win); console.log('predios', nB, 'casas', nH); }
// árvores reais (galhos de verdade + cartões de folhas) e capim por cartões — camada real.js
{ const r = rng(21 + (WLD.seed | 0) * 104729), rural = WLD.terrain === 'rural'; const broad = [], conif = [], araucaria = [];
  const pick = (x, y, z, s) => { const k = r(); const it = { x, y, z, s }; if (WLD.conifer) (k < 0.45 ? araucaria : k < 0.8 ? conif : broad).push(it); else (k < 0.8 ? broad : conif).push(it); };
  const lim = rural ? 3200 : 220; let k = 0;
  for (let i = 0; i < 40000 && k < lim; i++) { const x = (r() - 0.5) * 3000, z = (r() - 0.5) * 3000, h = groundH(x, z); if ((WLD.clear || []).some(([a_, b_, r_]) => Math.hypot(x - a_, z - b_) < r_)) continue; if (rural ? (h < 4 || (!WLD.inland && Math.abs(x) < SHORE + 20) || greenAt(x, z, h) < 0.5) : (h < 150 || greenAt(x, z, h) < 0.3)) continue; pick(x, h, z, 0.85 + r() * 0.7); k++; }
  if (!rural) for (const sd of [-1, 1]) for (let z = -1100; z < 1100; z += 24) { if (Math.abs(z) < 40) continue; const x = sd * (SHORE + 36), zz = z + r() * 6; broad.push({ x, y: groundH(x, zz), z: zz, s: 0.5 + r() * 0.25 }); }
  if (broad.length) scene.add(RL.treeField('broad', broad, { variants: 5, cell: 90, seed: (WLD.seed | 0) + 1 }));
  if (conif.length) scene.add(RL.treeField('pine', conif, { variants: 4, cell: 90, seed: (WLD.seed | 0) + 2 }));
  if (araucaria.length) scene.add(RL.treeField('araucaria', araucaria, { variants: 4, cell: 90, seed: (WLD.seed | 0) + 3 }));
  if (rural) { const gi = [], fi = []; for (let i = 0; i < 90000 && gi.length < 26000; i++) { const x = (r() - 0.5) * 900, z = (r() - 0.5) * 900, h = groundH(x, z); if (h < 3.5 || (!WLD.inland && Math.abs(x) < SHORE + 10)) continue; if ((WLD.clear || []).some(([a_, b_, r_]) => Math.hypot(x - a_, z - b_) < r_)) continue; (r() < 0.06 ? fi : gi).push({ x, y: h, z, s: 0.8 + r() * 0.9 }); }
    scene.add(RL.grassField(gi, { kind: 'grass', cell: 45, w: 1.3, h: 0.8 })); if (fi.length) scene.add(RL.grassField(fi, { kind: 'flower', cell: 45, w: 1.0, h: 0.8 })); } }
// ---------- ponte ----------
const bridge = new THREE.Group(); scene.add(bridge); bridge.visible = WLD.bridge; ANCH.ponte = [0, 40, 0]; ANCH.torreL = [-120, 60, 0]; ANCH.torreR = [120, 60, 0];
const Y = new THREE.Vector3(0, 1, 0);
function beam(a, b, r, mat, parent = bridge, sides = 6) { const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), d = B.clone().sub(A), L = d.length(); const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, L, sides), mat); m.position.copy(A).add(B).multiplyScalar(0.5); m.quaternion.setFromUnitVectors(Y, d.normalize()); m.castShadow = m.receiveShadow = true; parent.add(m); return m; }
function box(w, h, d, x, y, z, mat, parent = bridge) { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; parent.add(m); return m; }
const TX = 120, TOP = 88, ZC = 7.8, SPAN = 196;
// torres
for (const sx of [-1, 1]) { const x0 = sx * TX;
  box(22, 24, 30, x0, -2, 0, M.conc); const cyl = new THREE.Mesh(new THREE.CylinderGeometry(9.5, 12, 40, 12), M.conc); cyl.position.set(x0, -8, 0); cyl.castShadow = true; bridge.add(cyl); // pilar
  for (const sz of [-1, 1]) { const zc = sz * ZC; const wBot = 4.2, wTop = 2.2; const corner = (y) => { const w = lerp(wBot, wTop, (y - 8) / (TOP - 8)); return w; };
    for (const [ax, az] of [[-1, -1], [-1, 1], [1, -1], [1, 1]]) beam([x0 + ax * wBot / 2, 8, zc + az * wBot / 2], [x0 + ax * wTop / 2, TOP, zc + az * wTop / 2], 0.42, M.steelRed);
    for (let y = 8; y < TOP - 8; y += 10) { const w0 = corner(y) / 2, w1 = corner(y + 10) / 2; for (const az of [-1, 1]) { beam([x0 - w0, y, zc + az * w0], [x0 + w1, y + 10, zc + az * w1], 0.14, M.steelRed, bridge, 4); beam([x0 + w0, y, zc + az * w0], [x0 - w1, y + 10, zc + az * w1], 0.14, M.steelRed, bridge, 4); }
      for (const az of [-1, 1]) beam([x0 - w0, y, zc + az * w0], [x0 + w0, y, zc + az * w0], 0.12, M.steelRed, bridge, 4); beam([x0 - w0, y, zc - w0], [x0 - w0, y, zc + w0], 0.12, M.steelRed, bridge, 4); beam([x0 + w0, y, zc - w0], [x0 + w0, y, zc + w0], 0.12, M.steelRed, bridge, 4); }
    box(4.8, 3.2, 4.8, x0, TOP + 1.2, zc, M.steelRed); const sad = new THREE.Mesh(new THREE.CylinderGeometry(2.1, 2.1, 3.4, 16).rotateX(Math.PI / 2), M.steelD); sad.position.set(x0, TOP + 3.4, zc); bridge.add(sad); }
  for (const y of [34, 58, TOP - 4]) { box(3, 2.2, ZC * 2 - 1.4, x0, y, 0, M.steelRed); for (let z = -ZC + 1; z < ZC; z += 4) beam([x0, y - 1, z], [x0, y - 1, z + 4], 0.18, M.steelRed, bridge, 4); } }
// pista (treliça)
{ const L = SPAN * 2; const slab = new THREE.Mesh(new THREE.BoxGeometry(L, 0.9, 15.4), M.road); slab.position.set(0, DECK, 0); slab.receiveShadow = slab.castShadow = true; bridge.add(slab);
  const mat = new THREE.MeshStandardMaterial({ color: '#c9c9c9', roughness: 0.8 }); box(L, 0.2, 0.25, 0, DECK + 0.62, 0, new THREE.MeshStandardMaterial({ color: '#e8c648', roughness: 0.6 })); // faixa central
  for (const sz of [-1, 1]) { const zz = sz * 8.2; box(L, 0.5, 0.5, 0, DECK + 3.6, zz, M.steelRed); box(L, 0.7, 0.9, 0, DECK - 3.2, zz, M.steelRed); box(L, 0.3, 2.2, 0, DECK + 1.2, sz * 7.7, mat); // guarda-corpo / calçada
    for (let x = -SPAN; x <= SPAN; x += 8) { box(0.3, 7.6, 0.3, x, DECK + 0.1, zz, M.steelRed); if (x < SPAN) { beam([x, DECK - 3.2, zz], [x + 8, DECK + 3.6, zz], 0.13, M.steelRed, bridge, 4); beam([x + 8, DECK - 3.2, zz], [x, DECK + 3.6, zz], 0.13, M.steelRed, bridge, 4); } }
    for (let x = -SPAN; x <= SPAN; x += 24) { box(0.18, 5, 0.18, x, DECK + 3, sz * 7.3, M.steelD); const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.42, 12, 8), M.bulb); bulb.position.set(x, DECK + 5.6, sz * 7.3); bridge.add(bulb); } }
  for (let x = -SPAN; x <= SPAN; x += 8) box(0.35, 0.6, 16.4, x, DECK - 0.7, 0, M.steelRed); }
const lampLights = []; for (let x = -144; x <= 144; x += 72) { const l = new THREE.PointLight('#ffd08a', 900, 60, 2); l.position.set(x, DECK + 6, 0); l.visible = false; bridge.add(l); lampLights.push(l); }
// ancoragens
for (const sx of [-1, 1]) { box(26, 24, 22, sx * (SPAN + 14), 11, 0, M.conc); box(10, 8, 20, sx * (SPAN + 2), 30, 0, M.conc);
  const x0 = SPAN, x1 = 470, dy = DECK - 5, ln = Math.hypot(x1 - x0, dy), ang = Math.atan2(dy, x1 - x0);
  const grp = new THREE.Group(); grp.position.set(sx * (x0 + x1) / 2, (DECK + 5) / 2 - 0.2, 0); grp.rotation.z = -sx * ang; bridge.add(grp);
  const slab = new THREE.Mesh(new THREE.BoxGeometry(ln, 0.9, 15.4), M.road); slab.receiveShadow = slab.castShadow = true; grp.add(slab);
  for (const sz of [-1, 1]) { box(ln, 1.1, 0.5, 0, 0.9, sz * 7.4, M.conc, grp); box(ln, 1.4, 0.8, 0, -0.9, sz * 7.3, M.conc, grp); }
  for (let x = x0 + 16; x < x1 - 8; x += 26) { const yd = DECK - (x - x0) * dy / (x1 - x0), gy = groundH(sx * x, 0), hh = yd - gy; if (hh > 1) box(3, hh, 11, sx * x, gy + hh / 2 - 0.5, 0, M.conc); } }
// correntes de barras de olhal (instanciadas)
const chainY = (x) => { const a = Math.abs(x); return a <= TX ? 36 + (TOP - 36) * Math.pow(x / TX, 2) : lerp(TOP, 33, (a - TX) / (SPAN + 4 - TX)) - 0 * 1; };
const linkGeo = new THREE.BoxGeometry(1, 0.95, 0.55), pinGeo = new THREE.CylinderGeometry(0.34, 0.34, 1.0, 10).rotateX(Math.PI / 2);
const chains = []; // {x[], mesh, pins}
function makeChain(z, side) { const pts = []; const x0 = side * (SPAN + 4), x1 = 0; const seg = (xa, xb) => { const n = Math.ceil(Math.abs(xb - xa) / 3.4); for (let i = 0; i <= n; i++) pts.push(lerp(xa, xb, i / n)); }; seg(-(SPAN + 4), -TX); pts.pop(); seg(-TX, TX); pts.pop(); seg(TX, SPAN + 4);
  const N = pts.length - 1, mesh = new THREE.InstancedMesh(linkGeo, M.steelD, N), pins = new THREE.InstancedMesh(pinGeo, M.steel, N + 1), o = new THREE.Object3D(), c = new THREE.Color('#ffffff'); const px = [];
  for (let i = 0; i < N; i++) { const a = new THREE.Vector3(pts[i], chainY(pts[i]), z), b = new THREE.Vector3(pts[i + 1], chainY(pts[i + 1]), z), d = b.clone().sub(a), L = d.length(); o.position.copy(a).add(b).multiplyScalar(0.5); o.quaternion.setFromUnitVectors(new THREE.Vector3(1, 0, 0), d.normalize()); o.scale.set(L * 0.9, 1, 1); o.updateMatrix(); mesh.setMatrixAt(i, o.matrix); mesh.setColorAt(i, c); px.push((a.x + b.x) / 2); }
  for (let i = 0; i <= N; i++) { o.position.set(pts[i], chainY(pts[i]), z); o.quaternion.identity(); o.scale.set(1, 1, 1); o.updateMatrix(); pins.setMatrixAt(i, o.matrix); }
  mesh.castShadow = pins.castShadow = true; bridge.add(mesh, pins); chains.push({ mesh, px, N, z }); }
for (const z of [-ZC, ZC]) makeChain(z, 1);
// hastes verticais (aparecem em sequência)
const hangers = []; for (let x = -112; x <= 112; x += 8) for (const z of [-ZC, ZC]) { const y0 = chainY(x), y1 = DECK + 0.4; const m = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, 1, 6), M.steel); m.castShadow = true; bridge.add(m); hangers.push({ m, x, z, y0, y1, order: 1 - Math.abs(x) / 112 }); }
// setas de força
function arrow(color) { const g = new THREE.Group(), mat = new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 2.2, roughness: 0.4, transparent: true, opacity: 0.96 }); const sh = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.28, 1, 10).translate(0, 0.5, 0), mat), hd = new THREE.Mesh(new THREE.ConeGeometry(0.75, 1.5, 12), mat); g.add(sh, hd); g.userData = { sh, hd }; scene.add(g); return g; }
const arrowsDeck = [], arrowsChain = [], arrowsTower = [];
for (let x = -104; x <= 104; x += 16) arrowsDeck.push({ a: arrow('#ff4a3a'), x });
for (const x of [-96, -64, -32, 32, 64, 96]) arrowsChain.push({ a: arrow('#ffa21f'), x });
for (const sx of [-1, 1]) for (const sz of [-1, 1]) arrowsTower.push({ a: arrow('#3aa8ff'), x: sx * TX, z: sz * ZC });
function setArrow(o, from, to, k) { if (!WLD.bridge) { o.visible = false; return; } const A = new THREE.Vector3(...from), B = new THREE.Vector3(...to), d = B.clone().sub(A), L = d.length() * clamp(k); o.visible = k > 0.001; if (!o.visible) return; o.position.copy(A); o.quaternion.setFromUnitVectors(Y, d.clone().normalize()); const { sh, hd } = o.userData; const body = Math.max(0.01, L - 1.5); sh.scale.set(1, body, 1); hd.position.y = body + 0.75; }
// carros (silhueta extrudada, vidros, rodas com aro, faróis) e ônibus
var car, bus; const cars = []; { const PR = { sedan: { L: 4.5, body: [[-2.25, .4], [-2.25, .85], [-1.75, 1.0], [-.9, 1.05], [-.5, 1.5], [.7, 1.5], [1.2, 1.05], [2.0, .95], [2.25, .7], [2.25, .4]], win: [[-.8, 1.1], [-.47, 1.45], [.65, 1.45], [1.05, 1.1]] },
    hatch: { L: 4.0, body: [[-2, .4], [-2, 1.0], [-1.9, 1.45], [.5, 1.5], [1.1, 1.0], [1.85, .9], [2, .65], [2, .4]], win: [[-1.75, 1.05], [-1.7, 1.42], [.45, 1.45], [.95, 1.05]] },
    suv: { L: 4.7, body: [[-2.35, .45], [-2.35, 1.3], [-2.15, 1.75], [.8, 1.8], [1.3, 1.25], [2.2, 1.12], [2.35, .8], [2.35, .45]], win: [[-2.05, 1.35], [-1.98, 1.68], [.75, 1.72], [1.15, 1.35]] } };
  const COL = ['#f4f4f2', '#f4f4f2', '#f4f4f2', '#c9cdd1', '#c9cdd1', '#1c1d20', '#1c1d20', '#6c7075', '#a3231f', '#26457e', '#f4f4f2', '#3a3d42'];
  const glassM = new THREE.MeshStandardMaterial({ color: '#0c1218', metalness: 0.6, roughness: 0.08, envMapIntensity: 1.6 }), tireM = new THREE.MeshStandardMaterial({ color: '#0d0d0e', roughness: 0.95 }), rimM = new THREE.MeshStandardMaterial({ color: '#c4c8cc', metalness: 0.9, roughness: 0.3 }), blk = new THREE.MeshStandardMaterial({ color: '#15161a', roughness: 0.7 });
  const head = new THREE.MeshStandardMaterial({ color: '#fff', emissive: '#fff4d0', emissiveIntensity: 1.2 }), tail = new THREE.MeshStandardMaterial({ color: '#7a0a0a', emissive: '#ff1a1a', emissiveIntensity: 0.9 });
  const wheel = (g, x, z, rad = 0.37) => { const t = new THREE.Mesh(new THREE.CylinderGeometry(rad, rad, 0.26, 18).rotateX(Math.PI / 2), tireM), rm = new THREE.Mesh(new THREE.CylinderGeometry(rad * .62, rad * .62, 0.28, 14).rotateX(Math.PI / 2), rimM); t.position.set(x, rad, z); rm.position.set(x, rad, z); g.add(t, rm); };
  car = function (type, color) { const g = new THREE.Group(), pr = PR[type], sh = new THREE.Shape(); pr.body.forEach(([x, y], i) => i ? sh.lineTo(x, y) : sh.moveTo(x, y)); sh.closePath();
    const paint = new THREE.MeshStandardMaterial({ color, metalness: 0.65, roughness: 0.28, envMapIntensity: 1.3 }), W = 1.82;
    const body = new THREE.Mesh(new THREE.ExtrudeGeometry(sh, { depth: W - 0.24, bevelEnabled: true, bevelSize: 0.12, bevelThickness: 0.12, bevelSegments: 2, curveSegments: 4 }).translate(0, 0, -(W - 0.24) / 2), paint); g.add(body);
    const ws = new THREE.Shape(); pr.win.forEach(([x, y], i) => i ? ws.lineTo(x, y) : ws.moveTo(x, y)); ws.closePath(); const wg = new THREE.ShapeGeometry(ws);
    for (const z of [-1, 1]) { const m = new THREE.Mesh(wg, glassM); m.position.z = z * (W / 2 + 0.005); if (z < 0) m.rotation.y = Math.PI; g.add(m); }
    const [a, b, c, d] = pr.win, quad = (p0, p1) => { const gm = new THREE.BufferGeometry(), zz = W / 2 - 0.12; gm.setAttribute('position', new THREE.Float32BufferAttribute([p0[0], p0[1], -zz, p1[0], p1[1], -zz, p1[0], p1[1], zz, p0[0], p0[1], zz], 3)); gm.setIndex([0, 1, 2, 0, 2, 3]); gm.computeVertexNormals(); const m = new THREE.Mesh(gm, glassM); m.material = glassM.clone(); m.material.side = THREE.DoubleSide; return m; };
    g.add(quad(d, c), quad(a, b));
    const L2 = pr.L / 2; const bum = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.28, W - 0.1), blk); bum.position.set(L2 + 0.02, 0.5, 0); const bum2 = bum.clone(); bum2.position.x = -L2 - 0.02; g.add(bum, bum2);
    for (const z of [-1, 1]) { const hl = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.16, 0.42), head); hl.position.set(L2 + 0.1, 0.78, z * 0.62); const tl2 = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.16, 0.42), tail); tl2.position.set(-L2 - 0.1, 0.9, z * 0.62); g.add(hl, tl2); }
    for (const [x, z] of [[L2 - 0.75, -1], [L2 - 0.75, 1], [-L2 + 0.85, -1], [-L2 + 0.85, 1]]) wheel(g, x, z * (W / 2 - 0.1)); g.traverse(o => { o.castShadow = true; }); return g; }
  bus = function (color) { const g = new THREE.Group(), body = new THREE.Mesh(new THREE.BoxGeometry(11, 2.7, 2.5), new THREE.MeshStandardMaterial({ color, roughness: 0.4, metalness: 0.3 })); body.position.y = 2.0; g.add(body); const band = new THREE.Mesh(new THREE.BoxGeometry(10.9, 0.95, 2.56), glassM); band.position.y = 2.55; g.add(band); const stripe = new THREE.Mesh(new THREE.BoxGeometry(11.02, 0.28, 2.52), new THREE.MeshStandardMaterial({ color: '#d4a62a', roughness: 0.5 })); stripe.position.y = 1.35; g.add(stripe); const fr = new THREE.Mesh(new THREE.BoxGeometry(0.06, 1.0, 2.3), glassM); fr.position.set(5.5, 2.55, 0); g.add(fr); for (const x of [-3.6, 3.4]) for (const z of [-1, 1]) wheel(g, x, z * 1.15, 0.5); g.traverse(o => { o.castShadow = true; }); return g; }
  const types = ['sedan', 'hatch', 'suv', 'hatch', 'sedan', 'suv'];
  for (let i = 0; i < 20; i++) { const isBus = i % 9 === 4, g = isBus ? bus(i % 2 ? '#f2f2ee' : '#2d6db0') : car(types[i % 6], COL[(i * 5) % COL.length]), dir = i % 2 ? -1 : 1, lane = dir * (2.4 + (i % 4 < 2 ? 0 : 2.9)); g.rotation.y = dir > 0 ? 0 : Math.PI; g.visible = WLD.bridge || WLD.traffic; scene.add(g); cars.push({ g, lane, dir, off: (i * 83) % 392, sp: 10 + (i % 4 < 2 ? 0 : 4) + (isBus ? -2 : 0) }); } }
// barcos
function boat(color = '#f4f4f0', sc = 1) { const g = new THREE.Group(); const sh = new THREE.Shape(); sh.moveTo(-6, 0); sh.quadraticCurveTo(-6, 1.7, -3, 1.9); sh.lineTo(5, 1.9); sh.quadraticCurveTo(9, 1.2, 11, 0.2); sh.lineTo(5, -0.9); sh.lineTo(-3, -0.9); sh.quadraticCurveTo(-6, -0.6, -6, 0); const hull = new THREE.Mesh(new THREE.ExtrudeGeometry(sh, { depth: 3.6, bevelEnabled: true, bevelSize: 0.35, bevelThickness: 0.35, bevelSegments: 3 }).rotateX(-Math.PI / 2).rotateY(Math.PI / 2).translate(-1.8, 0, 0), new THREE.MeshStandardMaterial({ color, roughness: 0.35, metalness: 0.1 })); g.add(hull); const stripe = new THREE.Mesh(new THREE.BoxGeometry(3.7, 0.3, 17), new THREE.MeshStandardMaterial({ color: '#c8402f', roughness: 0.5 })); stripe.position.set(0, 1.15, 2.4); g.add(stripe); const cab = new THREE.Mesh(new THREE.BoxGeometry(3, 2.2, 5), new THREE.MeshStandardMaterial({ color: '#e9ecee', roughness: 0.4 })); cab.position.set(0, 2.6, -1.6); g.add(cab); const win = new THREE.Mesh(new THREE.BoxGeometry(3.05, 0.8, 3.6), new THREE.MeshStandardMaterial({ color: '#1b2630', roughness: 0.1, metalness: 0.4 })); win.position.set(0, 2.9, -1.6); g.add(win); const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.14, 7, 6), M.steel); mast.position.set(0, 6.2, -2); g.add(mast); g.traverse(o => { o.castShadow = true; }); g.scale.setScalar(sc); scene.add(g); return g; }
const boats = [{ g: boat('#f4f4f0', 1.1), x0: -520, z: -110, sp: 6 }, { g: boat('#d8d8d0', 0.8), x0: 380, z: 95, sp: -4 }, { g: boat('#f0e6d0', 1.4), x0: -300, z: 190, sp: 3 }];
const wakes = boats.map(() => { const m = new THREE.Mesh(new THREE.PlaneGeometry(60, 16).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: wakeTex(), transparent: true, opacity: 0.55, depthWrite: false, fog: true })); m.position.y = 0.35; scene.add(m); return m; });
function wakeTex() { const c = document.createElement('canvas'); c.width = 256; c.height = 64; const g = c.getContext('2d'); const gr = g.createRadialGradient(40, 32, 2, 128, 32, 128); gr.addColorStop(0, 'rgba(255,255,255,0.95)'); gr.addColorStop(0.35, 'rgba(255,255,255,0.35)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 256, 64); g.globalCompositeOperation = 'destination-in'; const m = g.createLinearGradient(0, 0, 0, 64); m.addColorStop(0, 'rgba(0,0,0,0)'); m.addColorStop(0.5, 'rgba(0,0,0,1)'); m.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = m; g.fillRect(0, 0, 256, 64); const t = new THREE.CanvasTexture(c); return t; }
// gaivotas
const gulls = Array.from({ length: 9 }, (_, i) => { const g = new THREE.Group(), mat = new THREE.MeshStandardMaterial({ color: '#f5f5f5', roughness: 0.7, side: THREE.DoubleSide }); const wing = (s) => { const sh = new THREE.Shape(); sh.moveTo(0, 0); sh.quadraticCurveTo(0.6 * s, 0.35, 1.6 * s, -0.1); sh.quadraticCurveTo(0.8 * s, -0.25, 0, -0.35); return new THREE.Mesh(new THREE.ShapeGeometry(sh), mat); }; const wl = wing(1), wr = wing(-1); wl.rotation.x = wr.rotation.x = -Math.PI / 2; const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.12, 0.45, 4, 8).rotateZ(Math.PI / 2), mat); g.add(wl, wr, body); g.userData = { wl, wr, ph: i * 1.7, r: 40 + i * 14, h: 14 + (i % 4) * 7, cx: -40 + i * 20, sp: 0.18 + (i % 3) * 0.05 }; g.scale.setScalar(2.2); scene.add(g); return g; });
// boias (modelos reais CC0 do Poly Haven)
const buoys = []; new GLTFLoader().load('/assets/models/ocean_buoy/ocean_buoy_1k.gltf', (gl) => { const b = gl.scene; b.updateMatrixWorld(true); const bb = new THREE.Box3().setFromObject(b), sz = bb.getSize(new THREE.Vector3()), s = 2.6 / sz.y; b.scale.setScalar(s); const pivot = new THREE.Group(); b.position.y = -bb.min.y * s - 0.9; pivot.add(b); b.traverse(o => { o.castShadow = true; }); for (let i = 0; i < 7; i++) { const p = pivot.clone(); p.position.set(-150 + i * 46 + (i % 2) * 14, 0, -80 - (i % 3) * 30); p.userData.ph = i; scene.add(p); buoys.push(p); } }, undefined, () => { });

// ---------- pós ----------
const comp = new EffectComposer(renderer, new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 })); comp.setSize(W, H); comp.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), 0.12, 0.5, 4.0); comp.addPass(bloom);
const gradeShader = { uniforms: { tDiffuse: { value: null }, uBlur: { value: new THREE.Vector2(0, 0) }, uVig: { value: 0.28 }, uCA: { value: 0.0003 }, uSat: { value: 1.32 }, uCon: { value: 1.12 }, uSharp: { value: 0.75 }, uTex: { value: new THREE.Vector2(1 / W, 1 / H) }, uFlash: { value: 0 }, uWarm: { value: 0 } }, vertexShader: 'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: `uniform sampler2D tDiffuse;uniform vec2 uBlur;uniform float uVig,uCA,uSat,uCon,uFlash,uWarm,uSharp;uniform vec2 uTex;varying vec2 vUv;
void main(){vec2 d=vUv-.5;vec3 c=vec3(0.);float n=0.;
 for(int i=-6;i<=6;i++){float t=float(i)/6.;vec2 o=uBlur*t;vec2 ca=d*uCA*(1.+abs(t)*0.);c.r+=texture2D(tDiffuse,vUv+o+ca).r;c.g+=texture2D(tDiffuse,vUv+o).g;c.b+=texture2D(tDiffuse,vUv+o-ca).b;n+=1.;}
 c/=n;vec3 nb=(texture2D(tDiffuse,vUv+vec2(uTex.x,0.)).rgb+texture2D(tDiffuse,vUv-vec2(uTex.x,0.)).rgb+texture2D(tDiffuse,vUv+vec2(0.,uTex.y)).rgb+texture2D(tDiffuse,vUv-vec2(0.,uTex.y)).rgb)*.25;c+=clamp(c-nb,-.12,.12)*uSharp*(1.-clamp(length(uBlur)*30.,0.,1.));float l=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(l),c,uSat);c=(c-.18)*uCon+.18;c*=mix(vec3(1.),vec3(1.06,1.0,.92),uWarm);float v=1.-uVig*dot(d,d)*3.2;c*=v;c+=uFlash;gl_FragColor=vec4(c,1.);}` };
const grade = new ShaderPass(gradeShader); comp.addPass(grade); comp.addPass(new OutputPass());

// ---------- câmera ----------
const V = (a) => { if (typeof a === 'string') { const [n, ...o] = a.split(/\s+/); const b = ANCH[n.slice(1)] || [0, 0, 0]; return new THREE.Vector3(b[0] + (+o[0] || 0), b[1] + (+o[1] || 0), b[2] + (+o[2] || 0)); } return new THREE.Vector3(...a); };
let shots; const buildShots = () => { shots = TL.shots.map(s => ({ ...s, P: new THREE.CatmullRomCurve3(s.pos.length === 1 ? [V(s.pos[0]), V(s.pos[0]).add(new THREE.Vector3(0.001, 0, 0))] : s.pos.map(V), false, 'centripetal'), L: new THREE.CatmullRomCurve3(s.tgt.length === 1 ? [V(s.tgt[0]), V(s.tgt[0]).add(new THREE.Vector3(0.001, 0, 0))] : s.tgt.map(V), false, 'centripetal') })); };
const subEl = document.getElementById('sub'), wmEl = document.getElementById('wm'); wmEl.textContent = TL.mark || '';
function placeCamera(t) { let s = shots.find(q => t >= q.t0 && t < q.t1) || shots[shots.length - 1]; const u0 = clamp((t - s.t0) / (s.t1 - s.t0)); const u = s.ease === 'in' ? u0 * u0 : s.ease === 'out' ? 1 - (1 - u0) * (1 - u0) : s.ease === 'lin' ? u0 : sm5(u0); const p = s.P.getPoint(u), l = s.L.getPoint(u);
  const sh = s.shake ?? 0.12, tt = t * 1.7; p.x += Math.sin(tt * 2.1 + s.t0) * sh; p.y += Math.sin(tt * 2.7 + 1) * sh * 0.8; p.z += Math.cos(tt * 1.9) * sh;
  camera.position.copy(p); camera.lookAt(l); camera.fov = lerp(s.fov[0], s.fov[1], sm(u0)); camera.rotateZ(THREE.MathUtils.degToRad(lerp(s.roll?.[0] ?? 0, s.roll?.[1] ?? 0, sm(u0)))); camera.updateProjectionMatrix();
  // desfoque de movimento só perto dos cortes (whip) e cortes secos com flash
  let bl = 0, fl = 0; for (const c of TL.cuts || []) { const d = t - c.t; if (d > -0.14 && d < 0.1) { const k = 1 - Math.abs(d + 0.02) / 0.12; bl = Math.max(bl, clamp(k) * (c.blur ?? 0.03)); fl = Math.max(fl, clamp(1 - Math.abs(d) / 0.05) * (c.flash ?? 0)); } }
  const dir = s.blurDir ?? 0; grade.uniforms.uBlur.value.set(bl * Math.cos(dir), bl * Math.sin(dir) * (W / H)); grade.uniforms.uFlash.value = fl; return s; }

// ---------- cena por tempo ----------
let lastW = -1;
const PF = await fetch('/perfil/PERFIL.json').then(r => r.json()).catch(() => ({}));
{ const lg = '/assets/logo.png';  document.getElementById('ctalogo').src = lg;  const ct = document.getElementById('cta'); ct.style.setProperty('--c', PF.cor || '#fdcf06'); ct.style.setProperty('--k', PF.ink || '#000'); wmEl.textContent = PF.arroba || TL.mark || ''; }

const SCOPE = { SC: ['42'], RS: ['43'], PR: ['41'], MG: ['31'], MT: ['51'], SP: ['35'], NO: ['11', '12', '13', '14', '15', '16', '17'], BR: null };
await document.fonts.load('700 40px Oswald').catch(() => {});
const GEO = await fetch('/perfil/geo/ufs.json').then(r => r.json()).catch(() => null);
const MUN = PF.sigla === 'SC' ? await fetch('/perfil/geo/sc_mun.json').then(r => r.json()).catch(() => null) : null;
const LCX = 272, LCY = 1130, LR = 205;
let MAPC = null, MAPG = null;
const shade = (hex, k) => { const n = parseInt(hex.slice(1), 16); return `rgb(${Math.round((n >> 16) * k)},${Math.round((n >> 8 & 255) * k)},${Math.round((n & 255) * k)})`; };
function buildMap() {
  MAPC = document.createElement('canvas'); MAPC.width = 1080; MAPC.height = 1920; const g = MAPC.getContext('2d'); const sc = SCOPE[PF.sigla] === undefined ? null : SCOPE[PF.sigla];
  if (!GEO) return; const keys = (sc || Object.keys(GEO)).filter(k => GEO[k]); let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (const k of keys) for (const r of GEO[k]) for (const [x, y] of r) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  const SQ = 0.62, cl = Math.cos((y0 + y1) / 2 * Math.PI / 180), ZX = 40, ZW = 1000, ZT = 470, ZH = 560, s = Math.min(ZW / ((x1 - x0) * cl), ZH / ((y1 - y0) * SQ)), ox = ZX + (ZW - (x1 - x0) * cl * s) / 2, oy = ZT + (ZH - (y1 - y0) * SQ * s) / 2;
  const P = (lon, lat) => [ox + (lon - x0) * cl * s, oy + (y1 - lat) * SQ * s]; MAPG = { P };
  const path = (rings, dy) => { g.beginPath(); for (const r of rings) { r.forEach(([x, y], i) => { const [px, py] = P(x, y); i ? g.lineTo(px, py + dy) : g.moveTo(px, py + dy); }); g.closePath(); } };
  const all = keys.flatMap(k => GEO[k]); const cor = PF.cor || '#fdcf06', D = 34;
  g.lineJoin = 'round'; g.save(); g.shadowColor = cor; g.shadowBlur = 50; g.fillStyle = shade(cor, 0.6); path(all, D); g.fill(); g.restore();
  for (let d = D; d >= 1; d -= 2) { g.fillStyle = shade(cor, 0.34 + 0.3 * (1 - d / D)); path(all, d); g.fill(); }
  g.strokeStyle = cor; g.lineWidth = 3; path(all, D); g.stroke();
  const gr = g.createLinearGradient(0, ZT, 0, ZT + ZH); gr.addColorStop(0, shade(cor, 1)); gr.addColorStop(1, shade(cor, 0.78)); g.fillStyle = gr; path(all, 0); g.fill();
  if (MUN) { g.strokeStyle = 'rgba(0,0,0,.55)'; g.lineWidth = 1; for (const f of MUN.features) { const gm = f.geometry, PP = gm.type === 'Polygon' ? [gm.coordinates] : gm.coordinates; for (const poly of PP) { path([poly[0]], 0); g.stroke(); } } }
  g.strokeStyle = 'rgba(255,255,255,.9)'; g.lineWidth = 2.6; path(all, 0); g.stroke();
}
function drawCoverMap(cvv, t) {
  const cv = document.getElementById('cvmap'), g = cv.getContext('2d'); g.clearRect(0, 0, 1080, 1920); if (!MAPC) buildMap(); g.drawImage(MAPC, 0, 0); const cor = PF.cor || '#fdcf06';
  const ll = MAPG && cvv.lonlat ? MAPG.P(cvv.lonlat[0], cvv.lonlat[1]) : null;
  if (ll) { const [bx, by] = ll, an = Math.atan2(by - LCY, bx - LCX), sx = LCX + Math.cos(an) * (LR + 22), sy = LCY + Math.sin(an) * (LR + 22);
    g.save(); g.setLineDash([22, 16]); g.lineDashOffset = -t * 80; g.strokeStyle = '#fff'; g.lineWidth = 6; g.lineCap = 'round'; g.beginPath(); g.moveTo(sx, sy); g.lineTo(bx, by); g.stroke(); g.restore();
    for (let k = 0; k < 2; k++) { const ph = (t * 0.8 + k / 2) % 1; g.strokeStyle = '#fff'; g.globalAlpha = 1 - ph; g.lineWidth = 4; g.beginPath(); g.ellipse(bx, by, 14 + ph * 46, (14 + ph * 46) * 0.62, 0, 0, 7); g.stroke(); } g.globalAlpha = 1;
    g.fillStyle = '#fff'; g.strokeStyle = '#000'; g.lineWidth = 4; g.beginPath(); g.arc(bx, by, 14, 0, 7); g.fill(); g.stroke(); g.fillStyle = cor; g.beginPath(); g.arc(bx, by, 7, 0, 7); g.fill(); }
  g.save(); g.shadowColor = cor; g.shadowBlur = 40; g.lineWidth = 16; g.strokeStyle = cor; g.beginPath(); g.arc(LCX, LCY, LR + 10, 0, 7); g.stroke(); g.restore(); g.lineWidth = 5; g.strokeStyle = '#000'; g.beginPath(); g.arc(LCX, LCY, LR + 19, 0, 7); g.stroke(); g.beginPath(); g.arc(LCX, LCY, LR + 1, 0, 7); g.stroke();
}
const coverOn = (t) => TL.cover && t < (TL.cover.dur ?? 0.3) + 0.25;
function setOverlay(t) { const cv = document.getElementById('cover'), ct = document.getElementById('cta'); const cvv = TL.cover; if (cvv) { document.getElementById('cvcity').textContent = cvv.city || ''; document.getElementById('cvsub').textContent = cvv.subject || ''; cv.style.setProperty('--c', PF.cor || '#fdcf06'); cv.style.setProperty('--k', PF.ink || '#000'); const fit = (txt, mx, k, w = 88) => Math.min(mx, w / (Math.max(4, txt.length) * k)) + 'vw';
  { document.getElementById('cvcity').textContent = cvv.city || ''; document.getElementById('cvsub').textContent = cvv.subject || ''; document.getElementById('cvtop').textContent = PF.nome || ''; document.getElementById('cvcity').style.fontSize = fit(cvv.city || '', 13, 0.5, 80); const sb = document.getElementById('cvsub'), n = (cvv.subject || '').length; sb.style.fontSize = (n > 22 ? 11 : n > 14 ? 14 : 17) + 'vw'; }
  drawCoverMap(cvv, t); const f0 = cvv.lens || { fx: 50, fy: 50, zoom: 1 }, kk = 1 - clamp((t - (cvv.dur ?? 0.3)) / 0.25), zm = 1 + ((f0.zoom || 1) - 1) * kk, cnv = document.getElementById('c'); cnv.style.transformOrigin = `${f0.fx}% ${f0.fy}%`; cnv.style.transform = coverOn(t) ? `translate(${(25.2 - f0.fx) * kk}%, ${(LCY / 19.2 - f0.fy) * kk}%) scale(${zm})` : ''; wmEl.style.visibility = coverOn(t) ? 'hidden' : 'visible';
  const d = cvv.dur ?? 0.3, on = coverOn(t); cv.style.display = on ? 'block' : 'none'; if (on) { const out = clamp((t - d) / 0.25), pop = eob(clamp(t / 0.18)); cv.style.opacity = 1 - out; document.getElementById('sub').style.opacity = 0; } } else { cv.style.display = 'none'; document.getElementById('c').style.transform = ''; }
  const c = (TL.ctas || []).find(q => t >= q.t0 && t < q.t1); if (!c) { ct.style.display = 'none'; return; } drawCTA(ct, c, t - c.t0, c.t1 - t); }
const $ = (id) => document.getElementById(id);
function drawCTA(ct, c, a, rem) { const full = c.kind !== 'seguir'; ct.style.display = 'flex'; ct.style.opacity = clamp(a / 0.1) * clamp(rem / 0.25); const pop = eob(clamp(a / 0.45)); ct.style.transform = `translateY(${(1 - pop) * -110}px) scale(${0.75 + 0.25 * pop})`;
  $('ctattl').textContent = c.text || (full ? 'Qual cidade vem agora?' : 'Segue o perfil!'); const pulse = 1 + 0.045 * Math.sin(a * 5); $('ctalogo').style.transform = `scale(${(0.6 + 0.4 * eob(clamp((a - 0.1) / 0.5))) * pulse})`; $('ctanm').textContent = PF.nome || ''; $('ctaat').textContent = PF.arroba || '';
  const tapT = full ? 1.3 : 1.2, ft = $('ctafing'), btn = $('ctabtn'), fo = clamp((a - tapT + 0.9) / 0.7), press = a > tapT && a < tapT + 0.18, done = a >= tapT + 0.12;
  btn.className = 'btn' + (done ? ' on' : ''); btn.textContent = done ? 'Seguindo ✓' : 'Seguir'; btn.style.transform = `scale(${press ? 0.9 : 1 + (done ? 0.08 * Math.max(0, 1 - (a - tapT - 0.12) * 5) : 0)})`;
  ft.style.opacity = clamp(fo * 3) * (1 - clamp((a - tapT - 0.7) / 0.3)); ft.style.transform = `translate(${(1 - sm(fo)) * 38}vw, ${(1 - sm(fo)) * 16}vw) scale(${press ? 0.85 : 1})`;
  const cm = $('ctacm'); cm.style.display = full ? 'block' : 'none'; if (!full) return; const ca = a - 2.5; cm.style.opacity = clamp(ca / 0.3); cm.style.transform = `translateY(${(1 - eob(clamp(ca / 0.4))) * 60}px)`;
  const word = (c.proxima || '').toUpperCase(), n = Math.max(0, Math.min(word.length, Math.floor((a - 3.0) / 0.1))), typing = a >= 3.0 && n < word.length; $('ctatype').textContent = a < 3.0 ? '' : word.slice(0, n); $('ctaph').style.display = a < 3.0 ? 'inline' : 'none'; $('ctacaret').style.opacity = (a < 3.0 || typing || Math.floor(a * 3) % 2 === 0) ? 1 : 0;
  const sendT = 3.0 + word.length * 0.1 + 0.35, sp = a > sendT && a < sendT + 0.2; $('ctasend').style.transform = `scale(${sp ? 0.8 : 1})`; $('ctasend').style.background = a > sendT - 0.3 ? 'var(--c)' : '#3a4152';
  const ba = a - sendT - 0.2, bub = $('ctabub'); bub.style.display = ba > 0 ? 'flex' : 'none'; bub.style.opacity = clamp(ba / 0.2); bub.style.transform = `translateY(${(1 - eob(clamp(ba / 0.35))) * 40}px) scale(${0.9 + 0.1 * eob(clamp(ba / 0.35))})`; $('ctabubt').textContent = word + ' 🔥'; $('ctaheart').style.transform = `scale(${ba > 0.35 ? eob(clamp((ba - 0.35) / 0.3)) * 1.1 : 0})`;
  const ch = $('ctachip'), cha = ba - 0.6; ch.style.display = c.proxima && cha > 0 ? 'block' : 'none'; ch.style.opacity = clamp(cha / 0.2); ch.style.transform = `scale(${0.7 + 0.3 * eob(clamp(cha / 0.4))})`; ch.textContent = 'Próximo vídeo: ' + (c.sugestao || c.proxima); }
function setSub(t) { const i = TL.subs.findIndex(l => t >= l.t0 && t < l.t1); if (i < 0) { subEl.style.opacity = 0; return; } const l = TL.subs[i], a = t - l.t0, rem = l.t1 - t;
  if (i !== lastW) { subEl.textContent = l.txt; subEl.className = l.key ? 'key' : ''; subEl.style.fontSize = Math.min(12.5, 90 / (Math.max(5, l.txt.length) * 0.66)) + 'vw'; lastW = i; }
  const op = clamp(a / 0.045) * clamp(rem / 0.05), q = clamp(a / 0.2), e = eob(q), st = (i * 7 + (l.txt.length | 0)) % 4; let tr;
  if (st === 0) tr = `translateY(${(1 - sm(q)) * 40}px) scale(${0.5 + 0.5 * e}) rotate(${(i % 2 ? 1 : -1) * (1 - sm(q)) * 5}deg)`;
  else if (st === 1) tr = `translateX(${(1 - eob(q)) * -260}px) skewX(${(1 - sm(q)) * -14}deg) scale(${0.9 + 0.1 * e})`;
  else if (st === 2) tr = `translateY(${(1 - eob(q)) * -150}px) scale(${1 + (1 - e) * 0.25})`;
  else tr = `scale(${1 + (1 - sm(q)) * 1.1}) rotate(${(1 - sm(q)) * (i % 2 ? 8 : -8)}deg)`;
  subEl.style.opacity = op; subEl.style.filter = `blur(${(1 - sm(q)) * 6}px)`; subEl.style.transform = tr + ` scale(${1 + 0.05 * (1 - sm(a / 0.5))})`; }
const hint = (x) => x; const T0 = (k) => TL.cue[k] ?? 0;
function update(t) {
  setMode(TL.modeAt(t));
  water.material.uniforms.time.value = t * 0.55; foam.material.map.offset.set(t * 0.012, t * 0.007); foam2.material.map.offset.set(-t * 0.006, t * 0.01);
  // correntes: pulso de carga viaja ao longo dos elos (aparece quando a fala chega nas correntes/ carros)
  const pulse = clamp((t - T0('carga')) / 2.6);
  for (const ch of chains) { const c = new THREE.Color(); for (let i = 0; i < ch.N; i++) { const x = ch.px[i]; const front = lerp(-SPAN, SPAN, sm5(pulse)) ; const w = pulse > 0 && pulse < 1.001 ? Math.exp(-Math.pow((x - front * 0.0 - (lerp(SPAN, -SPAN, pulse))) / 22, 2)) : (pulse >= 1 ? 0.55 : 0); c.setRGB(1 + w * 3.2, 1 + w * 1.1, 1 + w * 0.1); ch.mesh.setColorAt(i, c); } ch.mesh.instanceColor.needsUpdate = true; }
  // hastes
  const t0h = T0('hastes'); for (const h of hangers) { const k = eob(clamp((t - t0h - h.order * 1.7) / 0.5)); const L = Math.max(0.001, (h.y0 - h.y1) * clamp(k)); h.m.visible = k > 0.001; h.m.scale.set(1, L, 1); h.m.position.set(h.x, h.y0 - L / 2, h.z); }
  // setas
  const ta = T0('carga'); for (const o of arrowsDeck) setArrow(o.a, [o.x, DECK + 14 + 2.5 * Math.sin(t * 3 + o.x), 0], [o.x, DECK + 1.4, 0], eob(clamp((t - ta - Math.abs(o.x) / 140) / 0.5)));
  for (const o of arrowsChain) { const y = chainY(o.x), sl = (chainY(o.x + 1) - chainY(o.x - 1)) / 2; const d = new THREE.Vector3(1, sl, 0).normalize().multiplyScalar(18); setArrow(o.a, [o.x - d.x, y - d.y + 3.2, -ZC - 2.2], [o.x + d.x, y + d.y + 3.2, -ZC - 2.2], eob(clamp((t - ta - 0.9 - Math.abs(o.x) / 160) / 0.5))); }
  for (const o of arrowsTower) setArrow(o.a, [o.x, TOP + 34 + Math.sin(t * 2.4) * 1.5, o.z * 2.1], [o.x, TOP + 4, o.z * 2.1], eob(clamp((t - ta - 1.8) / 0.5)));
  // carros
  for (const c of cars) { const x = ((c.off + c.sp * t * c.dir) % 392 + 392) % 392 - 196; c.g.position.set(x, DECK + 0.45, c.lane); }
  // barcos
  boats.forEach((b, i) => { b.g.visible = WLD.boats; wakes[i].visible = WLD.boats; const x = b.x0 + b.sp * t; b.g.position.set(x, 0.55 + Math.sin(t * 1.3 + i) * 0.12, b.z); b.g.rotation.set(Math.sin(t * 0.9 + i) * 0.015, Math.sign(b.sp) > 0 ? Math.PI / 2 : -Math.PI / 2, Math.sin(t * 1.1 + i) * 0.02); wakes[i].position.set(x - Math.sign(b.sp) * 28, 0.4, b.z); wakes[i].rotation.y = Math.sign(b.sp) > 0 ? 0 : Math.PI; });
  buoys.forEach(p => { p.visible = WLD.buoys || WLD.bridge; p.position.y = Math.sin(t * 1.5 + p.userData.ph) * 0.18; p.rotation.z = Math.sin(t * 1.1 + p.userData.ph) * 0.07; p.rotation.x = Math.cos(t * 0.9 + p.userData.ph) * 0.05; });
  gulls.forEach(g => { g.visible = WLD.gulls; const u = g.userData, a = t * u.sp * 1 + u.ph, x = u.cx + Math.cos(a) * u.r, z = -60 + Math.sin(a) * u.r * 0.6; g.position.set(x, u.h + Math.sin(a * 2) * 2, z); g.rotation.y = -a - Math.PI / 2; g.rotation.z = Math.sin(a) * 0.25; const f = Math.sin(t * 5 + u.ph) * 0.45; u.wl.rotation.z = f; u.wr.rotation.z = -f; });
}
const CTX = { THREE, scene, camera, renderer, M, T, groundH, greenAt, GB, bldg, hexc, car, bus, boat, rng, clamp, lerp, sm, eob, ANCH, TL, WLD, FM, SHORE, onUpdate: [], gltf: new GLTFLoader() }; CTX.RL = RL; window.NOVO3D = CTX;
for (const p of WLD.props || []) { const mod = await import('/worlds/' + p + '.js'); await mod.default(CTX); }
buildShots();
window.renderAt = (t) => { const ts = coverOn(t) ? (TL.cover.hero ?? t) : t; const s = placeCamera(ts); if (coverOn(t) && TL.cover.cam) { const cc = TL.cover.cam; camera.position.copy(V(cc.pos)); camera.up.set(0, 1, 0); camera.lookAt(V(cc.tgt)); camera.fov = cc.fov || 40; camera.updateProjectionMatrix(); grade.uniforms.uBlur.value.set(0, 0); } update(ts); for (const f of CTX.onUpdate) f(ts); grade.uniforms.uWarm.value = TL.modeAt(coverOn(t) ? (TL.cover.hero ?? t) : t) === 'gold' ? 1 : 0; setSub(t); setOverlay(t); comp.render(); };
setTimeout(() => { window.renderAt(0); window.__ok(); }, 2500);
