// EXEMPLO de mundo próprio (módulo de props). Copie a ESTRUTURA para worlds/<slug>.js e liste em cenas3d.json: "world":{"props":["<slug>"]}.
// Recebe o CTX do motor: THREE, scene, groundH, rng, ANCH (âncoras @nome para a câmera), onUpdate (animação por tempo), gltf, car, bus, boat, bldg/GB (prédios)...
// Regra do dono: se a voz fala de morango, o morango aparece em 3D, grande o bastante para a câmera chegar perto.
export default async function (C) {
  const { THREE, scene, groundH, rng, ANCH } = C, r = rng(11);
  const ox = 300, oz = -40, y0 = groundH(ox, oz); ANCH.morangal = [ox, y0 + 1, oz];
  const berryG = new THREE.SphereGeometry(0.4, 20, 16); { const p = berryG.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i); const k = 1 - 0.38 * Math.max(0, -y); p.setX(i, p.getX(i) * (0.8 + 0.2 * (y + 0.5)) ); p.setZ(i, p.getZ(i) * (0.8 + 0.2 * (y + 0.5))); p.setY(i, y * 1.15 * k); } berryG.computeVertexNormals(); }
  const berry = new THREE.InstancedMesh(berryG, new THREE.MeshStandardMaterial({ color: '#d6182a', roughness: 0.32, metalness: 0.05 }), 900), leaf = new THREE.InstancedMesh(new THREE.ConeGeometry(0.42, 0.18, 6).translate(0, 0.5, 0), new THREE.MeshStandardMaterial({ color: '#2f8f34', roughness: 0.7 }), 900);
  const bush = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 1), new THREE.MeshStandardMaterial({ color: '#3f9a3a', roughness: 0.85 }), 400); const o = new THREE.Object3D(); let nb = 0, nu = 0;
  for (let row = 0; row < 8; row++) for (let i = 0; i < 50; i++) { const x = ox - 40 + i * 1.6, z = oz - 14 + row * 4, h = groundH(x, z) + 0.2; o.position.set(x, h + 0.3, z); o.scale.set(0.9, 0.4, 0.9); o.rotation.set(0, r() * 6, 0); o.updateMatrix(); bush.setMatrixAt(nu++, o.matrix);
    for (let b = 0; b < 2 && nb < 900; b++) { o.position.set(x + (r() - .5) * 1.1, h + 0.95, z + (r() - .5) * 1.1); o.scale.setScalar(0.8 + r() * 0.6); o.rotation.set(0, r() * 6, Math.PI); o.updateMatrix(); berry.setMatrixAt(nb, o.matrix); leaf.setMatrixAt(nb++, o.matrix); } }
  berry.count = nb; leaf.count = nb; bush.count = nu; berry.castShadow = bush.castShadow = true; scene.add(bush, berry, leaf);
  C.onUpdate.push((t) => { berry.rotation.y = 0; });
}
