// shadow.js — soft sun shadows: the scene is drawn once more from the sun, and every visible point looks up how much of the wide sun it can see
import * as THREE from 'three';
export class SunShadow {
  constructor(renderer, W, size = 3072) { this.r = renderer; this.W = W; this.size = size; this.cam = new THREE.PerspectiveCamera(1, 1, 1, 10); this.cam.matrixAutoUpdate = true; this.make(size); this.on = true; this.key = ''; }
  make(size) { if (this.rt) this.rt.dispose(); this.size = size; this.old = null; const rt = this.rt = new THREE.WebGLRenderTarget(size, size, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, format: THREE.RedFormat, type: THREE.UnsignedByteType, depthBuffer: true, stencilBuffer: false, generateMipmaps: false }); rt.depthTexture = new THREE.DepthTexture(size, size, THREE.UnsignedIntType); rt.depthTexture.minFilter = rt.depthTexture.magFilter = THREE.NearestFilter; this.W.U.uSh.value = rt.depthTexture; }
  // target: what the camera looks at; R: half width of the lit region (nm)
  // skip: leave out up to this many frames as long as the view hardly changes
  update(target, R, camera, skip = 0) {
    const U = this.W.U, W = this.W; if (this.on && this.old && this.n++ < skip && U.uShQ.value.x > 0.5) { const o = this.old, s = U.uSun.value; if (Math.hypot(target.x - o.x, target.y - o.y) < o.R * 0.07 && Math.abs(R / o.R - 1) < 0.05 && Math.hypot(s.x - o.s.x, s.y - o.s.y) < 0.002) return; } this.n = 0; this.old = { x: target.x, y: target.y, R, s: U.uSun.value.clone() }; if (this.lit === undefined) this.lit = U.uLit.value.x; U.uLit.value.x = this.lit * (this.on ? 1 : 0.76); if (!this.on) { U.uShQ.value.x = 0; return; } const s = U.uSun.value, c = this.cam, d = 30 * R + 3000, deep = R * 0.75 + 190; const cz = Math.max(-60, Math.min(20, target.z)); const texel = 2 * R / this.size, tx = Math.round(target.x / (texel * 8)) * texel * 8, ty = Math.round(target.y / (texel * 8)) * texel * 8;        // whole-texel steps, so shadows do not crawl when the camera glides
    c.up.set(0, 1, 0); c.position.set(tx + s.x * d, ty + s.y * d, cz + s.z * d); c.lookAt(tx, ty, cz); c.fov = 2 * Math.atan(R / d) * 180 / Math.PI; c.aspect = 1; c.near = d - deep; c.far = d + deep; c.updateProjectionMatrix(); c.updateMatrixWorld(true);
    const keep = [U.uCam.value.clone(), U.uView.value.clone(), U.uProj.value, U.uPxMesh.value]; U.uCam.value.copy(c.position); U.uView.value.copy(s).normalize(); U.uProj.value = this.size / (2 * Math.tan(c.fov * Math.PI / 360)); U.uPxMesh.value = 1e9; U.uPick.value = 1;
    const hid = []; for (const k in W.mol.near) { const m = W.mol.near[k].m; if (m.visible) { m.visible = false; hid.push(m); } } for (const k in W.tubes.sets) { const m = W.tubes.sets[k].m; if (m.visible) { m.visible = false; hid.push(m); } } const bg = U.uBG.value; U.uBG.value = 0; for (const k in W.mol.asets) { const m = W.mol.asets[k].m; if (m.visible) { m.visible = false; hid.push(m); } } for (const m of W.mem.floorMeshes) if (m.visible) { m.visible = false; hid.push(m); }
    const r = this.r, cc = new THREE.Color(); r.getClearColor(cc); const ca = r.getClearAlpha(); U.uSh.value = null; r.setRenderTarget(this.rt); r.setClearColor(0x000000, 1); r.clear(); r.render(W.scene, c); r.setRenderTarget(null); r.setClearColor(cc, ca); U.uSh.value = this.rt.depthTexture; hid.forEach((m) => { m.visible = true; });
    U.uBG.value = bg; U.uCam.value.copy(keep[0]); U.uView.value.copy(keep[1]); U.uProj.value = keep[2]; U.uPxMesh.value = keep[3]; U.uPick.value = 0; U.uShM.value.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse); U.uShQ.value.set(1, 2 * R, c.near, c.far);
  }
}
export const G_SHADOW_R = /* glsl */`
uniform highp sampler2D uSh; uniform mat4 uShM; uniform vec4 uShQ; uniform vec2 uShT; vec3 gP;
float shLin(float d){ return uShQ.z * uShQ.w / (uShQ.w - d * (uShQ.w - uShQ.z)); }
float sunSeenR(vec3 P, vec3 N, float rot){                                          // share of the 24-degree-wide sun visible from P
  if (uShQ.x < 0.5) return 1.0; vec4 q = uShM * vec4(P + N * 0.75, 1.0); vec3 s = q.xyz / q.w * 0.5 + 0.5; float e = max(abs(s.x - 0.5), abs(s.y - 0.5)); if (e > 0.499) return 0.80;
  float z = shLin(s.z), R = 46.0 * uShT.x / uShQ.y, b = 0.0, n = 0.0;
  for (int i = 0; i < 9; i++) { float r = sqrt((float(i) + 0.5) / 9.0), a = float(i) * 2.39996 + rot; vec2 o = vec2(cos(a), sin(a)) * r * R; float h = z - shLin(texture(uSh, s.xy + o).r); if (h > 0.7 + r * R * uShQ.y * 0.10) { b += h; n += 1.0; } }
  if (n < 0.5) return mix(1.0, 0.80, smoothstep(0.42, 0.499, e)); float w = clamp(b / n * uShT.x, uShT.y, 46.0 * uShT.x) / uShQ.y, sum = 0.0;
  for (int i = 0; i < 14; i++) { float r = sqrt((float(i) + 0.5) / 14.0), a = float(i) * 2.39996 + rot; vec2 o = vec2(cos(a), sin(a)) * r * w; float h = z - shLin(texture(uSh, s.xy + o).r); sum += smoothstep(0.45, 1.2, h - r * w * uShQ.y * 0.22); }
  return mix(1.0 - sum / 14.0, 0.80, smoothstep(0.42, 0.499, e)); }`;
export const G_SHADOW = G_SHADOW_R + /* glsl */`
float sunSeen(vec3 P, vec3 N){ return sunSeenR(P, N, fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) * 6.2831853); }`;
