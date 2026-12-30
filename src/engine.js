// engine.js — molecule library, view atlas (relief impostors), near meshes, tubes, membranes and film lighting
import * as THREE from 'three';
import { G_SHADOW } from './shadow.js';
export const V = 8;                                   // V×V octahedral views per molecule
export const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const enc = (c) => Math.round(255 * Math.sqrt(clamp(c, 0, 1.5) / 1.5));      // tint/colour in linear light, 0..1.5
const s2l = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);

// ------------------------------------------------------------------ GLSL shared blocks
// what comes closer to the camera than a tenth of the viewing distance dissolves, so it never blocks the view or gets sliced open
export const G_LIGHT = /* glsl */`
uniform vec3 uView; uniform vec2 uCut; bool tooNear(vec3 p, vec3 cam){ float d = dot(cam - p, uView); if (d > uCut.y) return false; return (d - uCut.x) / (uCut.y - uCut.x) < fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))); }
uniform vec3 uCam, uSun, uSky; uniform float uFade; uniform vec4 uSpot, uLit, uTune; ${G_SHADOW}
vec3 film(vec3 b, vec3 N, vec3 V, float ao, float dark, float glow){
  float nl = dot(N, uSun), lit = max(nl, 0.0), key = clamp((nl + 0.10) / 1.10, 0.0, 1.0), sky = clamp(dot(N, uSky) * 0.5 + 0.5, 0.0, 1.0), nv = clamp(dot(N, V), 0.0, 1.0);
  float sh = key > 0.0 ? sunSeen(gP, N) : 0.0, a2 = ao * ao;
  vec3 c = b * (key * mix(key, 1.0, 0.45) * sh * uLit.x * vec3(1.13, 0.98, 0.80) * mix(0.55, 1.0, ao) + (uLit.y + uLit.z * sky) * mix(a2, ao, 0.35) * vec3(1.00, 1.00, 1.05));
  c += b * uTune.x * (1.0 - sky) * (1.0 - sky) * mix(a2, ao, 0.5) * vec3(1.10, 0.98, 0.86);                            // light thrown back up by everything underneath
  c += b * b * uLit.w * (0.35 + 0.65 * sh) * (1.0 - 0.6 * ao) * vec3(1.16, 0.96, 0.76);                 // light bounced between neighbours
  float fr = pow(1.0 - nv, 2.6); c += (b * 0.55 + 0.05) * fr * 0.45 * mix(0.4, 1.0, ao) * (0.5 + 0.5 * sh);   // soft translucent rim
  c *= dark; c += b * glow;
  return c;
}`;
export const G_NOISE = /* glsl */`
vec3 h3(vec3 p){ p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.xxy + p.yxx) * p.zyx); }
vec4 cells(vec3 p){ vec3 i = floor(p - 0.5); vec3 b = vec3(0.0); float md = 9.0;
  for (int n = 0; n < 8; n++) { vec3 c = i + vec3(float(n & 1), float((n >> 1) & 1), float((n >> 2) & 1)); vec3 d = p - c - 0.5 - (h3(c + 71.0) - 0.5) * 0.95; float l = dot(d, d); if (l < md) { md = l; b = d; } }
  return vec4(b, md); }
vec4 heads(vec3 p, out float id){ vec3 i = floor(p - 0.5); vec3 b = vec3(0.0); float md = 9.0; id = 0.0;
  for (int n = 0; n < 8; n++) { vec3 c = i + vec3(float(n & 1), float((n >> 1) & 1), float((n >> 2) & 1)); vec3 h = h3(c + 71.0); vec3 d = p - c - 0.5 - (h - 0.5) * 0.72; float l = dot(d, d); if (l < md) { md = l; b = d; id = fract(h.x * 7.3 + h.y * 3.1); } }
  return vec4(b, md); }`;
export const G_Q = /* glsl */`
vec3 qrot(vec4 q, vec3 v){ return v + 2.0 * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
vec4 qmul(vec4 a, vec4 b){ return vec4(a.w * b.xyz + b.w * a.xyz + cross(a.xyz, b.xyz), a.w * b.w - dot(a.xyz, b.xyz)); }
vec4 qax(vec3 ax, float an){ return vec4(ax * sin(an * 0.5), cos(an * 0.5)); }
float hh(float n){ return fract(sin(n) * 43758.5453123); }
vec3 rdir(float s){ float z = hh(s) * 2.0 - 1.0; float a = hh(s + 1.7) * 6.2831853; float r = sqrt(max(0.0, 1.0 - z * z)); return vec3(r * cos(a), r * sin(a), z); }
vec2 sgn2(vec2 v){ return vec2(v.x >= 0.0 ? 1.0 : -1.0, v.y >= 0.0 ? 1.0 : -1.0); }
vec2 octE(vec3 n){ n /= abs(n.x) + abs(n.y) + abs(n.z); vec2 p = n.z >= 0.0 ? n.xy : (1.0 - abs(n.yx)) * sgn2(n.xy); return p * 0.5 + 0.5; }
vec3 octD(vec2 f){ f = f * 2.0 - 1.0; vec3 n = vec3(f, 1.0 - abs(f.x) - abs(f.y)); if (n.z < 0.0) n.xy = (1.0 - abs(n.yx)) * sgn2(n.xy); return normalize(n); }
void basis(vec3 d, out vec3 r, out vec3 u){ vec3 a = abs(d.z) < 0.9 ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0); r = normalize(cross(a, d)); u = cross(d, r); }`;
// thermal motion + per-category state, identical in impostor and mesh paths
const G_INST = /* glsl */`
uniform float uTime, uJig, uTint; uniform highp sampler2D uSpec; uniform sampler2D uPal; uniform int uHide, uHero; uniform float uHeroAmt; uniform vec3 uFocusP; uniform float uFocusR;
const float AMP[16] = float[16](0.75, 0.6, 0.55, 0.22, 0.05, 0.06, 0.0, 0.25, 0.18, 0.12, 0.05, 0.4, 0.22, 0.4, 0.45, 0.06);
void state(vec3 C0, vec4 q0, vec4 info, out vec3 C, out vec4 q, out vec3 col, out float glow, out float dim, out bool hid){
  int cr = int(info.z + 0.5), cat = cr & 15; bool moved = (cr & 16) != 0, crowd = (cr & 32) != 0; hid = ((uHide >> cat) & 1) == 1; float jig = moved ? 0.0 : uJig;                       // machines moved by the page itself are not shaken on top
  ivec3 k3 = ivec3(floor(C0 * 16.0 + 0.5)); uint h3 = uint(k3.x) * 73856093u ^ uint(k3.y) * 19349663u ^ uint(k3.z) * 83492791u; h3 ^= h3 >> 13; h3 *= 1540483477u; h3 ^= h3 >> 15; float seed = float(h3 & 1023u) * 0.0974; float amp = AMP[cat] * jig, t = uTime;
  C = C0 + amp * vec3(sin(t * 1.7 + seed * 13.0) + 0.5 * sin(t * 3.9 + seed), sin(t * 1.31 + seed * 7.0 + 1.7) + 0.5 * sin(t * 4.3 + seed * 5.0), 0.7 * sin(t * 2.07 + seed * 3.0 + 0.5));
  q = normalize(qmul(qax(rdir(seed + 11.0), amp * (0.16 * sin(t * 0.9 + seed) + 0.10 * sin(t * 2.3 + seed * 2.0))), q0));
  if (cat <= 2 && !moved) { float g = crowd ? 0.42 : cat == 0 ? 1.0 : 0.62; C += uJig * g * vec3(2.6 * sin(t * 0.31 + seed * 3.1) + 1.4 * sin(t * 0.83 + seed * 9.0), 2.6 * sin(t * 0.27 + seed * 5.3 + 1.0) + 1.4 * sin(t * 0.91 + seed * 4.0), 1.1 * sin(t * 0.37 + seed * 7.7)); q = normalize(qmul(qax(rdir(seed + 3.0), uJig * (crowd ? 0.7 * sin(t * 0.23 + seed * 2.7) + 0.35 * sin(t * 0.61 + seed) : t * (hh(seed + 5.0) - 0.5) * 1.1)), q)); }
  vec3 c = texelFetch(uPal, ivec2(int(info.y + 0.5), 0), 0).rgb; col = pow(c, vec3(2.2)) * (0.90 + 0.20 * hh(seed + 2.0));
  if (crowd) { float l = dot(col, vec3(0.2126, 0.7152, 0.0722)); col = mix(vec3(l), col, cat == 1 ? 0.88 : cat == 0 ? 0.84 : 1.0) * (cat == 2 ? 1.0 : 0.84); if (cat == 0) col = mix(col, l * vec3(0.39, 0.92, 1.20), uTint); col *= 1.0 + uTint * 0.85; }
  glow = 0.0; dim = 1.0;
  if (uHeroAmt > 0.001) { bool h = ((uHero >> cat) & 1) == 1 && distance(C0, uFocusP) < uFocusR; if (h) glow = 0.30 * uHeroAmt; else dim = 1.0 - 0.34 * uHeroAmt; }
}`;

// ------------------------------------------------------------------ library decode
export function decodeLibrary(meta, u8) {
  let o = 0; const lib = {};
  const mesh = (m, nv, nf) => {
    const nt = nf * 3, idx = new (nv > 65535 ? Uint32Array : Uint16Array)(nt); let hw = 0;
    for (let i = 0; i < nt; i++) { const c = u8[o + i] | (u8[o + nt + i] << 8); const v = hw - c; idx[i] = v; if (c === 0) hw++; } o += nt * 2;
    const pos = new Float32Array(nv * 3); for (let k = 0; k < 3; k++) { let a = 0; for (let i = 0; i < nv; i++) { const z = u8[o + i] | (u8[o + nv + i] << 8); a = (a + ((z >>> 1) ^ -(z & 1))) << 16 >> 16; pos[i * 3 + k] = a * m.s; } o += nv * 2; }
    const col = new Uint8Array(nv * 4); for (let i = 0; i < nv; i++) { const p = m.pal[u8[o + i]]; const abs = p.length > 3; for (let k = 0; k < 3; k++) col[i * 4 + k] = enc(m.mono && !abs ? p[k] ** 1.6 : s2l(p[k])); col[i * 4 + 3] = (u8[o + nv + i] << 1) | ((abs || !m.mono) ? 1 : 0); } o += nv * 2;
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeVertexNormals();
    const n = g.getAttribute('normal'), n8 = new Int8Array(nv * 4); for (let i = 0; i < nv; i++) for (let k = 0; k < 3; k++) n8[i * 4 + k] = Math.round(n.array[i * 3 + k] * 127);
    g.deleteAttribute('normal'); g.setAttribute('normal', new THREE.BufferAttribute(n8, 4, true)); g.setAttribute('vc', new THREE.BufferAttribute(col, 4, true)); return g; };
  meta.forEach((m, si) => { const g = mesh(m, m.nv, m.nf), g1 = m.nv1 ? mesh(m, m.nv1, m.nf1) : g; lib[m.k] = { id: si, key: m.k, r: m.r, geo: g, geo1: g1, nf: m.nf, nf1: m.nf1, src: m.src }; });
  return lib;
}

// ------------------------------------------------------------------ view atlas
export function buildAtlas(renderer, lib, T = 64) {
  const L = Object.values(lib), n = L.length, S = T * V;
  const mk = (S) => { const rt = new THREE.WebGLArrayRenderTarget(S, S, n, { depthBuffer: true }); const t = rt.texture; t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = false; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; return rt; };
  const rtN = mk(S), rtC = mk(S / 2); const cam = new THREE.Camera(), scene = new THREE.Scene();
  const vs = /* glsl */`in vec3 position; in vec4 normal; in vec4 vc; uniform float uR; out vec3 vN; out vec4 vC; out float vD; ${G_Q}
    void main(){ int i = gl_InstanceID; vec2 cell = vec2(float(i % ${V}), float(i / ${V})); vec3 d = octD((cell + 0.5) / ${V}.0), r, u; basis(d, r, u);
      vec3 p = vec3(dot(position, r), dot(position, u), dot(position, d)) / uR; vN = vec3(dot(normal.xyz, r), dot(normal.xyz, u), dot(normal.xyz, d)); vC = vc; vD = p.z;
      vec2 c = (cell + 0.5 + p.xy * 0.47) / ${V}.0; gl_Position = vec4(c * 2.0 - 1.0, -p.z * 0.9, 1.0); }`;
  const fsN = 'precision highp float; in vec3 vN; in vec4 vC; in float vD; out vec4 o; void main(){ vec3 n = normalize(vN); o = vec4(n.xy * 0.5 + 0.5, vD * 0.5 + 0.5, 1.0); }';
  const fsC = 'precision highp float; in vec3 vN; in vec4 vC; in float vD; out vec4 o; void main(){ float a = floor(vC.a * 255.0 + 0.5); o = vec4(vC.rgb, floor(a * 0.5) / 127.0); }';
  const U = { uR: { value: 1 } }; const M = [fsN, fsC].map((fs) => new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: 'precision highp float; precision highp int;' + vs, fragmentShader: fs, uniforms: U, side: THREE.DoubleSide, blending: THREE.NoBlending }));
  const pr = renderer.getPixelRatio(), tm = renderer.toneMapping, cs = renderer.outputColorSpace, cc = new THREE.Color(), ca = renderer.getClearAlpha(); renderer.getClearColor(cc); renderer.toneMapping = THREE.NoToneMapping; renderer.setClearColor(0x000000, 0);                    // empty texels weigh nothing, so dividing by the coverage gives back the true normal, depth and colour at a silhouette
  for (const s of L) {
    const g = new THREE.InstancedBufferGeometry(); g.index = s.geo.index; g.setAttribute('position', s.geo.getAttribute('position')); g.setAttribute('normal', s.geo.getAttribute('normal')); g.setAttribute('vc', s.geo.getAttribute('vc')); g.instanceCount = V * V;
    const m = new THREE.Mesh(g, M[0]); m.frustumCulled = false; scene.add(m); U.uR.value = s.r;
    m.material = M[0]; renderer.setRenderTarget(rtN, s.id); renderer.clear(); renderer.render(scene, cam);
    m.material = M[1]; renderer.setRenderTarget(rtC, s.id); renderer.clear(); renderer.render(scene, cam); scene.remove(m);
  }
  renderer.setRenderTarget(null); renderer.setClearColor(cc, ca); renderer.toneMapping = tm; renderer.outputColorSpace = cs; renderer.setPixelRatio(pr);
  const gl = renderer.getContext(); for (const rt of [rtN, rtC]) { const t = renderer.properties.get(rt.texture).__webglTexture; gl.bindTexture(gl.TEXTURE_2D_ARRAY, t); gl.generateMipmap(gl.TEXTURE_2D_ARRAY); gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.bindTexture(gl.TEXTURE_2D_ARRAY, null); renderer.state.reset(); }
  return { N: rtN.texture, C: rtC.texture, T };
}

// ------------------------------------------------------------------ molecules: impostor quads far away, real meshes near by
const IMP_VS = /* glsl */`precision highp float; precision highp int; precision highp sampler2D; precision highp sampler2DArray;
in vec3 position; in vec4 iPos; in vec4 iQuat; in vec4 iInfo; uniform mat4 viewMatrix, projectionMatrix; uniform vec3 uCam, uView; uniform float uProj, uPxMesh, uT; 
out vec2 vUv; flat out vec3 vR, vU, vD, vC, vCol; flat out float vRad, vLayer, vLod, vGlow, vDim, vKind; flat out vec2 vCell; flat out int vCat;
${G_Q}${G_INST}
void main(){
  vec3 C, col; vec4 q; float glow, dim; bool hid; vec4 sp = texelFetch(uSpec, ivec2(int(iInfo.x + 0.5), 0), 0); state(iPos.xyz * 0.0625, iQuat, iInfo, C, q, col, glow, dim, hid);
  float R = sp.x * iPos.w * 0.0001; vec3 tc = uCam - C; float dist = length(tc); float px = 2.0 * R * uProj / max(dot(tc, uView), 0.01);
  if (hid || px > uPxMesh || px < 0.5 || dot(tc, uView) < 0.0) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  vec3 d = tc / dist; vec4 qi = vec4(-q.xyz, q.w); vec2 cell = clamp(floor(octE(qrot(qi, d)) * ${V}.0), 0.0, ${V - 1}.0); vec3 dv = octD((cell + 0.5) / ${V}.0), r, u; basis(dv, r, u);
  vR = qrot(q, r); vU = qrot(q, u); vD = qrot(q, dv); vC = C; vCol = col; vRad = R; vLayer = iInfo.x; vKind = iInfo.w; vCell = cell; vGlow = glow; vDim = dim; vCat = int(iInfo.z + 0.5) & 15;
  vLod = clamp(log2(uT * 0.94 / px) - 0.35, 0.0, log2(uT) - 2.6); vUv = position.xy * 1.05;
  gl_Position = projectionMatrix * viewMatrix * vec4(C + (vR * vUv.x + vU * vUv.y) * R + vD * R * 0.0, 1.0);
}`;
export const G_DARK = /* glsl */`uniform float uLam; float depthDark(float z, int cat){ return cat == 11 ? 1.0 : (cat == 1 || cat == 3) ? 0.16 + 0.84 * exp(min(z + 7.0, 0.0) / (uLam * 1.25)) : 0.05 + 0.95 * exp(min(z + 7.0, 0.0) / uLam); }
float spot(vec3 p){ float d = length((p.xy - uSpot.xy) / uSpot.zw); return mix(1.0, 1.0 - smoothstep(0.90, 1.14, d), uFade); }`;
const IMP_FS = /* glsl */`precision highp float; precision highp int; precision highp sampler2DArray;
uniform sampler2DArray uAN, uAC; uniform mat4 viewMatrix, projectionMatrix; uniform float uT; in vec2 vUv; uniform int uPick; flat in vec3 vR, vU, vD, vC, vCol; flat in float vRad, vLayer, vLod, vGlow, vDim, vKind; flat in vec2 vCell; flat in int vCat; out vec4 o;
${G_LIGHT}${G_DARK}
void main(){
  vec2 uv = (vCell + 0.5 + vUv * 0.47) / ${V}.0; vec4 a = textureLod(uAN, vec3(uv, vLayer), vLod); if (a.a < 0.5) discard;
  a.xyz /= a.a; vec2 n2 = (a.xy - 0.5) * 2.0; float ln = length(n2), lc = max(vLod - 1.0, 0.0); vec2 uc = uv - n2 / max(ln, 1e-3) * smoothstep(0.5, 0.95, ln) * 2.4 * exp2(lc) / (uT * ${V}.0); vec4 c = textureLod(uAC, vec3(uc, vLayer), lc) / max(textureLod(uAN, vec3(uc, vLayer), max(vLod, 1.0)).a, 0.4);          // the colour sheet has half the resolution: read it a texel further in, so no empty texel darkens the outline
  float nz = sqrt(max(0.02, 1.0 - dot(n2, n2))); vec3 N = normalize(vR * n2.x + vU * n2.y + vD * nz); vec3 P = vC + (vR * vUv.x + vU * vUv.y + vD * (a.z * 2.0 - 1.0)) * vRad;
  if (tooNear(P, uCam)) discard; vec4 cp = projectionMatrix * viewMatrix * vec4(P, 1.0); gl_FragDepth = clamp(cp.z / cp.w * 0.5 + 0.5, 0.0, 1.0); if (uPick == 1) { o = vec4(1.0, vLayer, vKind, 255.0) / 255.0; return; }
  gP = P; vec3 b = c.rgb * c.rgb * 1.66 * vCol; o = vec4(film(b, N, normalize(uCam - P), clamp(c.a, 0.0, 1.0), depthDark(P.z, vCat) * spot(P) * vDim, vGlow), 1.0);
}`;
const MESH_VS = /* glsl */`precision highp float; precision highp int; precision highp sampler2D;
in vec3 position; in vec4 normal; in vec4 vc; in vec4 iPos; in vec4 iQuat; in vec4 iInfo; uniform mat4 viewMatrix, projectionMatrix;
out vec3 vN, vW, vL; out vec4 vCc; flat out vec3 vCol; flat out float vGlow, vDim; flat out vec2 vPk; flat out int vCat; flat out mat3 vRot;
${G_Q}${G_INST}
void main(){ vec3 C, col; vec4 q; float glow, dim; bool hid; state(iPos.xyz * 0.0625, iQuat, iInfo, C, q, col, glow, dim, hid); if (hid) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  vPk = iInfo.xw; vL = position; vW = C + qrot(q, position * iPos.w * 0.0001); vN = qrot(q, normal.xyz); float a = floor(vc.a * 255.0 + 0.5); float ab = mod(a, 2.0); vCc = vec4(vc.rgb, floor(a * 0.5) / 127.0); vCol = mix(col, vec3(1.0), 0.0); vCol = (ab > 0.5 && iInfo.y > 0.5) ? vec3(1.0) : col;
  vGlow = glow; vDim = dim; vCat = int(iInfo.z + 0.5) & 15; vRot = mat3(qrot(q, vec3(1.0, 0.0, 0.0)), qrot(q, vec3(0.0, 1.0, 0.0)), qrot(q, vec3(0.0, 0.0, 1.0))); gl_Position = projectionMatrix * viewMatrix * vec4(vW, 1.0); }`;
const MESH_FS = /* glsl */`precision highp float; precision highp int; in vec3 vN, vW, vL; in vec4 vCc; uniform int uPick; flat in vec2 vPk; flat in vec3 vCol; flat in float vGlow, vDim; flat in int vCat; flat in mat3 vRot; out vec4 o;
${G_LIGHT}${G_NOISE}${G_DARK}
void main(){ if (tooNear(vW, uCam)) discard; if (uPick == 1) { o = vec4(1.0, vPk, 255.0) / 255.0; return; } vec3 N = normalize(vN), V = normalize(uCam - vW); vec3 b = vCc.rgb * vCc.rgb * 1.66 * vCol; float ao = vCc.a; float fw = length(fwidth(vL)); float k = clamp(1.6 - fw * 5.0, 0.0, 1.0);
  float k1 = clamp(1.7 - fw * 2.0, 0.0, 1.0); if (k1 > 0.0) { vec4 c = cells(vL * 1.22 + 7.0); vec3 g = vRot * c.xyz; N = normalize(N + k1 * uTune.y * (g - dot(g, N) * N)); ao *= 1.0 - k1 * 0.34 * smoothstep(0.10, 0.44, c.w); }
  if (k > 0.0) { vec4 c = cells(vL * 2.7 + 17.0); vec3 g = vRot * c.xyz; N = normalize(N + k * uTune.z * (g - dot(g, N) * N)); ao *= 1.0 - k * 0.26 * smoothstep(0.08, 0.42, c.w); }
  gP = vW; o = vec4(film(b, N, V, ao, depthDark(vW.z, vCat) * spot(vW) * vDim, vGlow), 1.0); }`;

export class Molecules {
  constructor(renderer, lib, atlas, U, pal) {
    this.lib = lib; this.list = Object.values(lib); this.U = U; const n = this.list.length; const sp = new Float32Array(n * 4); this.list.forEach((s) => { sp[s.id * 4] = s.r; });
    const st = new THREE.DataTexture(sp, n, 1, THREE.RGBAFormat, THREE.FloatType); st.needsUpdate = true; Object.assign(U, { uSpec: { value: st }, uAN: { value: atlas.N }, uAC: { value: atlas.C }, uT: { value: atlas.T }, uPxMesh: { value: atlas.T * 1.25 }, uProj: { value: 800 }, uView: { value: new THREE.Vector3(0, 0, 1) } });
    this.impMat = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: IMP_VS, fragmentShader: IMP_FS, uniforms: U }); this.meshMat = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: MESH_VS, fragmentShader: MESH_FS, uniforms: U });
    this.group = new THREE.Group(); this.sets = []; this.near = {}; this.pal = pal;
    this.quad = new THREE.PlaneGeometry(2, 2); this.capN = 2200; this.lodPx = 230; this.throttle = 0;
  }
  geom(P, Q, I, n, dyn) { const g = new THREE.InstancedBufferGeometry(); g.index = this.quad.index; g.setAttribute('position', this.quad.getAttribute('position')); const a = [new THREE.InstancedBufferAttribute(P, 4), new THREE.InstancedBufferAttribute(Q, 4, true), new THREE.InstancedBufferAttribute(I, 4)]; if (dyn) a.forEach((x) => x.setUsage(THREE.DynamicDrawUsage)); g.setAttribute('iPos', a[0]); g.setAttribute('iQuat', a[1]); g.setAttribute('iInfo', a[2]); g.instanceCount = n; g.userData.a = a; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e5); return g; }
  // P int16×4 (xyz·16, scale·1e4→w), Q int8×4, I uint8×4 (species, colour, category, kind)
  add(P, Q, I, n, tiles) { const set = { P, Q, I, n }; if (tiles) set.tiles = tiles.filter((t) => t[1]).map(([a, c, x, y, z, r]) => { let R = 0; for (let i = a; i < a + c; i++) R = Math.max(R, this.list[I[i * 4]].r * P[i * 4 + 3] * 1e-4); return [a, c, x, y, z, r + 6, R]; }); if (tiles) for (const [a, c, x, y, z, r] of tiles) { if (!c) continue; const g = this.geom(P.subarray(a * 4, (a + c) * 4), Q.subarray(a * 4, (a + c) * 4), I.subarray(a * 4, (a + c) * 4), c); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(x, y, z), r); const m = new THREE.Mesh(g, this.impMat); this.group.add(m); } else { const m = new THREE.Mesh(this.geom(P, Q, I, n), this.impMat); m.frustumCulled = false; this.group.add(m); } this.sets.push(set); return set; }
  dynamic(cap) { const d = { P: new Int16Array(cap * 4), Q: new Int16Array(cap * 4), I: new Uint8Array(cap * 4), n: 0, cap }; d.g = this.geom(d.P, d.Q, d.I, 0, true); const m = new THREE.Mesh(d.g, this.impMat); m.frustumCulled = false; this.group.add(m); this.sets.push(d); this.dyn = d; const lib = this.lib;
    d.add = function (key, x, y, z, q, col, cat, kind, s = 1, jit = 0) { if (this.n >= cap) return; const i = this.n++ * 4; const P = this.P, Q = this.Q, I = this.I; P[i] = Math.round(x * 16); P[i + 1] = Math.round(y * 16); P[i + 2] = Math.round(z * 16); P[i + 3] = s * 10500; Q[i] = Math.round(q[0] * 32000); Q[i + 1] = Math.round(q[1] * 32000); Q[i + 2] = Math.round(q[2] * 32000); Q[i + 3] = Math.round(q[3] * 32000); I[i] = lib[key].id; I[i + 1] = col; I[i + 2] = (cat & 15) | (jit ? 0 : 16); I[i + 3] = kind; };
    d.commit = function () { this.g.instanceCount = this.n; for (const a of this.g.userData.a) { a.clearUpdateRanges(); a.addUpdateRange(0, this.n * 4); a.needsUpdate = true; } }; return d; }
  nearMesh(s, l) { const key = s.id * 2 + l; let e = this.near[key]; if (e) return e; e = this.near[key] = this.mkNear(s, 48, l); return e; }
  mkNear(s, cap, l) { const geo = l ? s.geo1 : s.geo; const g = new THREE.InstancedBufferGeometry(); g.index = geo.index; for (const k of ['position', 'normal', 'vc']) g.setAttribute(k, geo.getAttribute(k)); const P = new Int16Array(cap * 4), Q = new Int16Array(cap * 4), I = new Uint8Array(cap * 4); const a = [new THREE.InstancedBufferAttribute(P, 4), new THREE.InstancedBufferAttribute(Q, 4, true), new THREE.InstancedBufferAttribute(I, 4)]; a.forEach((x) => x.setUsage(THREE.DynamicDrawUsage)); g.setAttribute('iPos', a[0]); g.setAttribute('iQuat', a[1]); g.setAttribute('iInfo', a[2]); g.instanceCount = 0; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e5); const m = new THREE.Mesh(g, this.meshMat); m.frustumCulled = false; this.group.add(m); return { s, l, nf: l ? s.nf1 : s.nf, g, m, P, Q, I, a, n: 0, cap }; }
  // pick the instances big enough on screen to deserve real geometry
  update(cam, H, frustum) {
    const U = this.U, proj = H / (2 * Math.tan(cam.fov * Math.PI / 360)); U.uProj.value = proj; const vd = new THREE.Vector3(); cam.getWorldDirection(vd).negate(); U.uView.value.copy(vd); const cx = cam.position.x, cy = cam.position.y, cz = cam.position.z, L = this.list; let thr = U.uT.value * 1.25;
    const pl = frustum.planes.map((p) => [p.normal.x, p.normal.y, p.normal.z, p.constant]); const hide = U.uHide.value; const now = performance.now();
    // every frame, no waiting: tiles that are too far away or out of the picture are skipped whole, so this stays cheap. The limit is a little lower than the one on the graphics card: near the limit a molecule is drawn both ways, never neither way
    const lim = thr * 0.90, scan = (S, hits) => { const { P, I } = S, T = S.tiles || [[0, S.n]]; for (const t of T) { if (t.length > 2) { const dc = (cx - t[2]) * vd.x + (cy - t[3]) * vd.y + (cz - t[4]) * vd.z; if (dc < -t[5] || 2 * t[6] * proj / Math.max(dc - t[5], 0.01) < lim) continue; let ok = true; for (const p of pl) if (p[0] * t[2] + p[1] * t[3] + p[2] * t[4] + p[3] < -t[5] - t[6]) { ok = false; break; } if (!ok) continue; } for (let i = t[0], e = t[0] + t[1]; i < e; i++) { const j = i * 4, x = P[j] * 0.0625, y = P[j + 1] * 0.0625, z = P[j + 2] * 0.0625; const R = L[I[j]].r * P[j + 3] * 1e-4; const d = (cx - x) * vd.x + (cy - y) * vd.y + (cz - z) * vd.z; const px = 2 * R * proj / Math.max(d - 4, 0.01); if (d < -R - 6 || px < lim) continue; if ((hide >> (I[j + 2] & 15)) & 1) continue; let ok = true; for (const p of pl) if (p[0] * x + p[1] * y + p[2] * z + p[3] < -R * 1.2 - 6) { ok = false; break; } if (ok) hits.push([px, S, i]); } } };
    const hits = []; for (const S of this.sets) scan(S, hits);
    hits.sort((a, b) => b[0] - a[0]); if (hits.length > this.capN) { hits.length = this.capN; thr = Math.max(thr, hits[hits.length - 1][0] * 1.11); } U.uPxMesh.value = thr; for (const k in this.near) this.near[k].n = 0;
    for (const [px, S, i] of hits) { const s = L[S.I[i * 4]], l = px < Math.min(330, this.lodPx * Math.sqrt(s.nf / 5000)) ? 1 : 0; let e = this.nearMesh(s, l); if (e.n >= e.cap) { const f = this.mkNear(s, e.cap * 3, l); f.P.set(e.P); f.Q.set(e.Q); f.I.set(e.I); f.n = e.n; this.group.remove(e.m); e.g.dispose(); this.near[s.id * 2 + l] = e = f; } const a = e.n++ * 4, b = i * 4; const qk = S.cap ? 1 : 252; for (let k = 0; k < 4; k++) { e.P[a + k] = S.P[b + k]; e.Q[a + k] = S.Q[b + k] * qk; e.I[a + k] = S.I[b + k]; } }
    let tris = 0; for (const k in this.near) { const e = this.near[k]; e.g.instanceCount = e.n; e.m.visible = e.n > 0; if (e.n) { e.a.forEach((x) => { x.needsUpdate = true; }); tris += e.n * e.nf; } } this.stats = { near: hits.length, tris };
  }
}

// ------------------------------------------------------------------ tubes: FG strands, baskets, DNA, golgins, coiled coils
const TUBE_VS = /* glsl */`precision highp float; precision highp int; precision highp sampler2D; in vec3 position; in vec4 iA, iB, iI; in float iK; uniform mat4 viewMatrix, projectionMatrix; flat out float vKind, vHi;
out vec3 vN, vW; out vec2 vT; flat out vec3 vCol, vAx; flat out float vGlow, vDim, vStyle, vRad; flat out int vCat; ${G_Q}${G_INST}
void main(){ vKind = iK; vec3 A = iA.xyz * 0.0625, B = iB.xyz * 0.0625; float ra = iA.w * 0.01, rb = iB.w * 0.01; vec3 C, col; vec4 q; float glow, dim; bool hid; int cat = int(iI.y + 0.5) & 15; float st = floor((iI.y + 0.5) / 16.0); bool still = st > 7.5; if (still) st -= 8.0;
  float s1 = dot(A, vec3(0.031, 0.027, 0.037)), s2 = dot(B, vec3(0.031, 0.027, 0.037)); float am = still ? 0.0 : (st > 2.5 && st < 4.5 ? 1.1 : 0.5) * uJig; vec3 ja = am * vec3(sin(uTime * 1.3 + s1 * 9.0), sin(uTime * 1.1 + s1 * 7.0 + 1.0), sin(uTime * 0.9 + s1 * 8.0 + 2.0)), jb = am * vec3(sin(uTime * 1.3 + s2 * 9.0), sin(uTime * 1.1 + s2 * 7.0 + 1.0), sin(uTime * 0.9 + s2 * 8.0 + 2.0)); if (cat == 4 || cat == 15) { ja *= 0.1; jb *= 0.1; } A += ja; B += jb;
  state(A, vec4(0.0, 0.0, 0.0, 1.0), vec4(0.0, iI.x, float(cat | 16), 0.0), C, q, col, glow, dim, hid); vec3 cc = pow(texelFetch(uPal, ivec2(int(iI.x + 0.5), 0), 0).rgb, vec3(2.2)); vec3 cb = pow(texelFetch(uPal, ivec2(int(iI.w + 0.5), 0), 0).rgb, vec3(2.2));
  if (hid) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; } vec3 ax = B - A; float len = max(length(ax), 1e-4); ax /= len; vec3 r, u; basis(ax, r, u); float t = position.z; float rr = mix(ra, rb, t); bool cap = dot(position.xy, position.xy) < 0.01; bool hi = dot(position.xy, position.xy) > 2.0; vec3 n = normalize(r * position.x + u * position.y), nn = n; float a0 = atan(position.y, position.x), arc = iI.z * (st > 0.5 && st < 1.5 ? 0.01328125 : st > 1.5 && st < 2.5 ? (ra < 3.0 ? 0.0283203125 : 2.0) : 0.25) + t * len;
  if (hi && st > 1.5 && st < 2.5 && rr < 3.0) { float th = -arc * 0.4333; vec3 e = r * cos(th) + u * sin(th); float c2 = dot(n, e); vec3 cs = e * (c2 < 0.0 ? -0.44 : 0.44) * rr; float R0 = rr; rr *= 0.44 * abs(c2) + sqrt(max(0.0, 0.3136 - 0.1936 * (1.0 - c2 * c2))); nn = normalize(n * rr - cs); }          // coiled coil: two chains, left-handed, 14.5 nm per turn
  else if (hi && st > 0.5 && st < 1.5) { float ph = a0 - arc * 1.848, w = max(cos(ph), cos(ph + 2.3)); rr *= 0.54 + 0.46 * smoothstep(-0.10, 0.70, w); }                                                                                                                                                      // DNA: right-handed, wide and narrow groove
  else if (hi && st < 5.5 && rr < 3.0) rr *= 0.92 + 0.13 * sin(arc * 2.7 + 1.9 * sin(2.0 * a0 + arc * 0.8)) + 0.09 * sin(arc * 5.1 + 3.0 * a0);
  if (cap) nn = ax * (t < 0.5 ? -1.0 : 1.0); vec3 p = mix(A, B, t) + ax * (t - 0.5) * rr * (cap ? 1.5 : 0.55) + (cap ? vec3(0.0) : n * rr); vN = nn; vW = p; vT = vec2(arc, a0); vHi = hi ? 1.0 : 0.0; vCol = mix(cc, cb, 0.5); vAx = ax; vGlow = glow; vDim = dim; vStyle = st; vRad = rr; vCat = cat; gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0); }`;
const TUBE_FS = /* glsl */`precision highp float; precision highp int; in vec3 vN, vW; in vec2 vT; uniform int uPick; flat in float vKind, vHi; flat in vec3 vCol, vAx; flat in float vGlow, vDim, vStyle, vRad; flat in int vCat; out vec4 o; ${G_LIGHT}${G_NOISE}${G_DARK}
void main(){ if (tooNear(vW, uCam)) discard; if (uPick == 1) { o = vec4(2.0, 0.0, vKind, 255.0) / 255.0; return; } vec3 N = normalize(vN), V = normalize(uCam - vW); vec3 b = vCol; float ao = 1.0; float fw = length(fwidth(vW)); int st = int(vStyle + 0.5);
  if (st == 1) { float ph = vT.y - vT.x * 1.848; float w = cos(ph) , w2 = cos(ph + 2.3); float g = max(w, w2); float k = clamp(1.6 - fw * 1.4, 0.0, 1.0); ao = mix(0.82, 0.38 + 0.62 * smoothstep(-0.1, 0.75, g), k); N = normalize(N - vAx * k * 0.45 * (sin(ph) * step(w2, w) + sin(ph + 2.3) * step(w, w2))); }   // DNA: two backbones, right-handed, 3.4 nm per turn
  if (st == 2) { bool thick = vRad > 3.0; float ns = thick ? 4.0 : 1.0; float ph = (vT.y + vT.x * (thick ? 0.13 : 0.4333)) * ns / 3.14159; float id = floor(ph + 0.5), l = (ph - id) * 2.0; float k = clamp(1.6 - fw * (thick ? 0.55 : 1.0), 0.0, 1.0); ao = mix(0.86, 1.0 - 0.58 * l * l, k); vec3 tg = normalize(cross(vAx, N)); if (vHi < 0.5 || thick) N = normalize(N + tg * k * 0.85 * l); if (thick) { float bd = sin(vT.x * 1.35 + id * 2.1); N = normalize(N + vAx * k * 0.30 * bd); ao *= 1.0 - k * 0.12 * (1.0 - bd * bd); } }                       // ropes: two strands, or eight protofilaments when thick
  float k = clamp(1.6 - fw * 2.6, 0.0, 1.0); if (k > 0.0 && st != 5) { vec4 c = cells(vW * 1.7 + 3.0); N = normalize(N + k * 0.7 * (c.xyz - dot(c.xyz, N) * N)); ao *= 1.0 - k * 0.30 * smoothstep(0.08, 0.42, c.w); }
  gP = vW; ao *= 0.72 + 0.28 * clamp(N.z * 0.5 + 0.5, 0.0, 1.0); o = vec4(film(b, N, V, ao, depthDark(vW.z, vCat) * spot(vW) * vDim, vGlow), 1.0); }`;
export class Tubes {
  constructor(U) { this.mat = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: TUBE_VS, fragmentShader: TUBE_FS, uniforms: U }); const mk = (n, m = 1, R = 1) => { const p = [], ix = []; for (let i = 0; i < n; i++) { const a = i / n * 2 * Math.PI; for (let j = 0; j <= m; j++) p.push(R * Math.cos(a), R * Math.sin(a), j / m); } for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) { const a = i * (m + 1) + j, b = ((i + 1) % n) * (m + 1) + j; ix.push(a, b, a + 1, b, b + 1, a + 1); } const c0 = p.length / 3; p.push(0.001, 0, 0, 0.001, 0, 1); for (let i = 0; i < n; i++) { const a = i * (m + 1), b = ((i + 1) % n) * (m + 1); ix.push(c0, b, a, c0 + 1, a + m, b + m); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); return g; }; this.base = mk(7); this.low = mk(4); this.fine = mk(14, 8, 2); this.finest = true; this.group = new THREE.Group(); this.tiles = []; }
  lod(cam) { for (const t of this.tiles) { const d = t.sp ? cam.position.distanceTo(t.sp.center) - t.sp.radius : t.d ?? 0, L = d > 520 ? 0 : d > 110 || !this.finest ? 1 : 2; if (L !== t.L) { t.L = L; const b = [this.low, this.base, this.fine][L]; t.g.index = b.index; t.g.setAttribute('position', b.getAttribute('position')); } } }
  // A,B int16×4 (xyz·16, radius·100), I uint8×4 (colour, category|style<<4, arc/2, colour2)
  add(A, B, I, n, dyn, sphere, K = new Uint8Array(I.length / 4)) { const g = new THREE.InstancedBufferGeometry(); g.index = this.base.index; g.setAttribute('position', this.base.getAttribute('position')); const a = [new THREE.InstancedBufferAttribute(A, 4), new THREE.InstancedBufferAttribute(B, 4), new THREE.InstancedBufferAttribute(I, 4), new THREE.InstancedBufferAttribute(K, 1)]; if (dyn) a.forEach((x) => x.setUsage(THREE.DynamicDrawUsage)); g.setAttribute('iK', a[3]); g.setAttribute('iA', a[0]); g.setAttribute('iB', a[1]); g.setAttribute('iI', a[2]); g.instanceCount = n; const m = new THREE.Mesh(g, this.mat); if (sphere) { g.boundingSphere = sphere; this.tiles.push({ g, sp: sphere, L: 1 }); } else { g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e5); m.frustumCulled = false; } this.group.add(m); return { g, a, A, B, I, K, n, m }; }
  dynamic(cap) { const d = this.add(new Int16Array(cap * 4), new Int16Array(cap * 4), new Uint8Array(cap * 4), 0, true); d.cap = cap; this.tiles.push(d.lod = { g: d.g, L: 1, d: 0 });
    d.seg = function (a, b, ra, rb, c, cat, style, arc, c2, kd) { if (this.n >= cap) return; this.K[this.n] = kd || 0; const i = this.n++ * 4; this.A[i] = Math.round(a.x * 16); this.A[i + 1] = Math.round(a.y * 16); this.A[i + 2] = Math.round(a.z * 16); this.A[i + 3] = ra * 100; this.B[i] = Math.round(b.x * 16); this.B[i + 1] = Math.round(b.y * 16); this.B[i + 2] = Math.round(b.z * 16); this.B[i + 3] = rb * 100; this.I[i] = c; this.I[i + 1] = (cat & 15) | ((style | 8) << 4); this.I[i + 2] = arc & 255; this.I[i + 3] = c2 === undefined ? c : c2; };
    d.commit = function () { this.g.instanceCount = this.n; for (const a of this.a) { a.clearUpdateRanges(); a.addUpdateRange(0, this.n * a.itemSize); a.needsUpdate = true; } }; return d; }
}
