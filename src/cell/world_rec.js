// world.js — decodes the packed scene and assembles molecules, tubes, membranes and floors
import * as THREE from 'three';
import { decodeLibrary, buildAtlas, Molecules, Tubes } from '../engine.js';
import { Membranes } from '../membrane.js';
const unzig16 = (z) => (z >>> 1) ^ -(z & 1);
export function decodeScene(M, u8) {
  const g = (n) => { const [t, sh, o] = M.man[n]; return { sh, o, n: sh[0], k: sh[1] || 1 }; };
  const rd16 = (n, delta) => { const { o, n: N, k } = g(n); const out = new Int16Array(N * k); let p = o; for (let c = 0; c < k; c++) { let a = 0; for (let i = 0; i < N; i++) { const v = unzig16(u8[p + i] | (u8[p + N + i] << 8)); if (delta) { a = (a + v) << 16 >> 16; out[i * k + c] = a; } else out[i * k + c] = v; } p += 2 * N; } return out; };
  const rd8 = (n, T = Uint8Array) => { const { o, n: N, k } = g(n); const out = new T(N * k); let p = o; for (let c = 0; c < k; c++) { for (let i = 0; i < N; i++) out[i * k + c] = u8[p + i]; p += N; } return out; };
  const mp = rd16('mP', true), ms = rd8('mS'), n = ms.length, P = new Int16Array(n * 4); for (let i = 0; i < n; i++) { P[i * 4] = mp[i * 3]; P[i * 4 + 1] = mp[i * 3 + 1]; P[i * 4 + 2] = mp[i * 3 + 2]; P[i * 4 + 3] = ms[i] * 52.5; }
  const ta = rd16('tA', true), td = rd16('tD', false), tr = rd8('tR'), tn = tr.length / 2, A = new Int16Array(tn * 4), B = new Int16Array(tn * 4); for (let i = 0; i < tn; i++) { for (let k = 0; k < 3; k++) { A[i * 4 + k] = ta[i * 3 + k]; B[i * 4 + k] = ta[i * 3 + k] + td[i * 3 + k]; } A[i * 4 + 3] = tr[i * 2] * 4; B[i * 4 + 3] = tr[i * 2 + 1] * 4; }
  const F = M.floor, lo = M.man.fL[2], fo = M.man.fD[2], sz = F.nx * F.ny; const lab = u8.slice(lo, lo + sz), dist = new Uint8Array(sz); for (let i = 0; i < F.nx; i++) { let a = 0; for (let j = 0; j < F.ny; j++) { a = (a + u8[fo + i * F.ny + j]) & 255; dist[i * F.ny + j] = a; } }
  const rd32 = (n) => { const { o, n: N0, k } = g(n), N = N0 * k, out = new Uint32Array(N); let a = 0; for (let i = 0; i < N; i++) { const z = (u8[o + i] | (u8[o + N + i] << 8) | (u8[o + 2 * N + i] << 16) | (u8[o + 3 * N + i] << 24)) >>> 0; a += (z >>> 1) ^ -(z & 1); out[i] = a; } return out; };
  const bn = rd8('bN', Int8Array);
  return { bV: rd16('bV', true), bN: bn, bF: rd32('bF'), kV: rd16('kV', true), kN: rd8('kN', Int8Array), kF: rd32('kF'), jV: rd16('jV', true), jN: rd8('jN', Int8Array), jF: rd32('jF'), n, P, Q: rd8('mQ', Int8Array), I: rd8('mI'), tn, A, B, TI: rd8('tI'), TK: rd8('tK'), cP: rd16('cP', true), lab, dist };
}
export function makeUniforms(pal) {
  const p = new Uint8Array(256 * 4).fill(255); pal.forEach((h, i) => { const v = parseInt(h.slice(1), 16); p.set([v >> 16, (v >> 8) & 255, v & 255, 255], i * 4); }); const pt = new THREE.DataTexture(p, 256, 1); pt.needsUpdate = true;
  return { uCam: { value: new THREE.Vector3() }, uCut: { value: new THREE.Vector2(0, 1e-3) }, uView: { value: new THREE.Vector3(0, 0, 1) }, uSun: { value: new THREE.Vector3(-0.62, 0.50, 0.92).normalize() }, uSky: { value: new THREE.Vector3(0, 0, 1) }, uFade: { value: 1 }, uSpot: { value: new THREE.Vector4(190, 0, 2060, 1980) }, uTime: { value: 0 }, uJig: { value: 1 }, uPal: { value: pt }, uHide: { value: 0 }, uHero: { value: 0 }, uHeroAmt: { value: 0 }, uFocusP: { value: new THREE.Vector3() }, uFocusR: { value: 1e9 }, uLam: { value: 46 }, uPick: { value: 0 }, uSh: { value: null }, uShM: { value: new THREE.Matrix4() }, uShQ: { value: new THREE.Vector4(0, 1, 1, 2) }, uShT: { value: new THREE.Vector2(0.2126, 0.5) }, uLit: { value: new THREE.Vector4(1.46, 0.10, 0.44, 0.46) }, uTune: { value: new THREE.Vector4(0.44, 0.78, 0.50, 0.60) } };
}
export function buildWorld(renderer, libMeta, libBin, M, bin, T = 56) {
  const lib = decodeLibrary(libMeta, libBin), atlas = buildAtlas(renderer, lib, T), S = decodeScene(M, bin), U = makeUniforms(M.pal); const mol = new Molecules(renderer, lib, atlas, U), tubes = new Tubes(U), mem = new Membranes(U, M.prof), scene = new THREE.Scene();
  mol.add(S.P, S.Q, S.I, S.n, M.mt); for (const [a, c, x, y, z, r] of M.tt) tubes.add(S.A.subarray(a * 4, (a + c) * 4), S.B.subarray(a * 4, (a + c) * 4), S.TI.subarray(a * 4, (a + c) * 4), c, false, new THREE.Sphere(new THREE.Vector3(x, y, z), r), S.TK.subarray(a, a + c));
  mem.walls(M.ch, S.cP); mem.bowls(M.bowls); mem.floors(M.floor, S.lab, S.dist); const tan = Math.max(0, M.pal.indexOf('#D9C6A0')), body = mem.body(S.bV, S.bN, S.bF, tan); mem.body(S.kV, S.kN, S.kF, tan); mem.body(S.jV, S.jN, S.jF, tan, true); mem.pit(); scene.add(mol.group, tubes.group, mem.group); const fr = new THREE.Frustum(), pm = new THREE.Matrix4();
  return { scene, U, mol, tubes, mem, S, lib, M, restore() { const a = buildAtlas(renderer, lib, T); U.uAN.value = a.N; U.uAC.value = a.C; mol.key = ''; mol.last = 0; }, update(cam, H) { cam.updateMatrixWorld(); U.uCam.value.copy(cam.position); fr.setFromProjectionMatrix(pm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); mol.update(cam, H, fr); mem.lod(cam); tubes.lod(cam); } };
}
