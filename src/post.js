// post.js — film look: ambient occlusion, contact shadows, focus blur, haze, grade, glow
import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { FXAAShader } from 'three/examples/jsm/shaders/FXAAShader.js';
import { N8AOPass } from 'n8ao';
const VS = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }';
const LIN = 'float lin(float d){ float z = d * 2.0 - 1.0; return 2.0 * uNear * uFar / (uFar + uNear - z * (uFar - uNear)); }';
const SHADOW = { uniforms: { tDiffuse: { value: null }, tDepth: { value: null }, uNear: { value: 1 }, uFar: { value: 1000 }, uTan: { value: new THREE.Vector2(1, 1) }, uL: { value: new THREE.Vector3(0, 0, 1) }, uLen: { value: 20 }, uRes: { value: new THREE.Vector2(1, 1) } }, vertexShader: VS,
  fragmentShader: `uniform sampler2D tDiffuse, tDepth; uniform float uNear, uFar, uLen; uniform vec2 uTan, uRes; uniform vec3 uL; varying vec2 vUv; ${LIN}
  void main(){ vec4 c = texture2D(tDiffuse, vUv); float d = texture2D(tDepth, vUv).r;
    if (d < 0.99999) { float z = lin(d); vec3 P = vec3((vUv * 2.0 - 1.0) * uTan * z, -z); float j = fract(52.9829189 * fract(dot(floor(vUv * uRes), vec2(0.06711056, 0.00583715)))); float occ = 0.0;
      for (int i = 0; i < 14; i++) { float s = (float(i) + 0.35 + j) / 14.0; s *= s; vec3 Q = P + uL * uLen * s; if (Q.z > -uNear) break; vec2 q = (Q.xy / -Q.z / uTan) * 0.5 + 0.5; if (q.x < 0.0 || q.y < 0.0 || q.x > 1.0 || q.y > 1.0) break; float df = -Q.z - lin(texture2D(tDepth, q).r); if (df > uLen * (0.012 + 0.05 * s) && df < uLen * 0.8) occ = max(occ, 1.0 - 0.8 * s); }
      c.rgb *= mix(vec3(1.0), vec3(0.50, 0.50, 0.58), occ); }
    gl_FragColor = c; }` };
const CINEMA = { uniforms: { tDiffuse: { value: null }, tDepth: { value: null }, uNear: { value: 1 }, uFar: { value: 1000 }, uFocus: { value: 100 }, uBlur: { value: 8 }, uK: { value: 1.2 }, uRes: { value: new THREE.Vector2(1, 1) }, uHaze: { value: new THREE.Vector3(0.05, 0.033, 0.02) }, uHazeAmt: { value: 0.2 }, uVig: { value: 0.28 }, uTime: { value: 0 }, uDOF: { value: 1 }, uSat: { value: 1.22 }, uExp: { value: 1.0 }, uBg: { value: new THREE.Vector3(0.004, 0.006, 0.016) }, uSharp: { value: 0.25 }, uTaps: { value: 30 } }, vertexShader: VS,
  fragmentShader: `uniform sampler2D tDiffuse, tDepth; uniform float uNear, uFar, uFocus, uBlur, uK, uHazeAmt, uVig, uTime, uDOF, uSat, uExp, uSharp; uniform int uTaps; uniform vec2 uRes; uniform vec3 uHaze, uBg; varying vec2 vUv; ${LIN}
  float coc(float z){ return clamp(abs(1.0 - uFocus / z) * uK - 0.04, 0.0, 1.0) * uBlur; }
  void main(){ float d0 = texture2D(tDepth, vUv).r; float z0 = lin(d0); vec4 c0 = texture2D(tDiffuse, vUv); vec3 col = c0.rgb; bool bg = d0 >= 0.99999; vec2 px = 1.0 / uRes;
    float r0 = bg ? uBlur : coc(z0);
    if (uDOF > 0.5) { vec3 acc = col; float ws = 1.0; for (int i = 1; i < 30; i++) { if (i >= uTaps) break; float fi = float(i); float rr = sqrt(fi / float(uTaps - 1)) * uBlur; float an = fi * 2.39996323; vec2 uv = vUv + vec2(cos(an), sin(an)) * rr * px; float ds = texture2D(tDepth, uv).r; float zs = lin(ds); float rs = ds >= 0.99999 ? uBlur : coc(zs); float reach = (zs < z0 - 0.5) ? rs : min(rs, r0); float w = smoothstep(rr - 1.0, rr + 0.5, reach); acc += texture2D(tDiffuse, uv).rgb * w; ws += w; } col = acc / ws; }
    if (uSharp > 0.0 && r0 < 1.0) { vec3 bl = (texture2D(tDiffuse, vUv + vec2(px.x, 0.0)).rgb + texture2D(tDiffuse, vUv - vec2(px.x, 0.0)).rgb + texture2D(tDiffuse, vUv + vec2(0.0, px.y)).rgb + texture2D(tDiffuse, vUv - vec2(0.0, px.y)).rgb) * 0.25; col = max(col + (c0.rgb - bl) * uSharp, 0.0); }
    if (bg) { float rb = distance(vUv, vec2(0.5, 0.46)); col = mix(mix(vec3(0.0195, 0.0270, 0.0480), vec3(0.0085, 0.0120, 0.0230), smoothstep(0.0, 0.34, rb)), vec3(0.0022, 0.0030, 0.0062), smoothstep(0.34, 0.72, rb)); } else { float hz = 1.0 - exp(-max(z0 - uFocus, 0.0) / (uFocus * 1.6)); col = mix(col, uHaze, hz * uHazeAmt); }
    col *= uExp; float l = dot(col, vec3(0.2126, 0.7152, 0.0722)); col = max(mix(vec3(l), col, uSat), 0.0);
    float m = max(col.r, max(col.g, col.b)); if (m > 0.72) { float t = 0.72 + (1.0 - 0.72) * (1.0 - exp(-(m - 0.72) / (1.0 - 0.72))); col = mix(col * (t / m), vec3(t), 0.22 * smoothstep(0.9, 2.2, m)); }   // soft highlight shoulder that keeps hue
    vec2 q = vUv - 0.5; col *= 1.0 - uVig * dot(q, q) * 2.0; gl_FragColor = vec4(col, 1.0); }` };
export function makePost(renderer, scene, camera, w, h, opt = {}) {
  const composer = new EffectComposer(renderer); const ao = new N8AOPass(scene, camera, w, h); Object.assign(ao.configuration, { aoRadius: 8, distanceFalloff: 1, intensity: 3, color: new THREE.Color(0.02, 0.01, 0.0), gammaCorrection: false, halfRes: !!opt.half, transparencyAware: false }); ao.setQualityMode(opt.q || 'Medium');
  const shadow = new ShaderPass(SHADOW), cinema = new ShaderPass(CINEMA), bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.30, 0.5, 0.86), fxaa = new ShaderPass(FXAAShader);
  composer.addPass(ao); composer.addPass(shadow); composer.addPass(cinema); composer.addPass(bloom); composer.addPass(new OutputPass()); composer.addPass(fxaa);
  const vm = new THREE.Matrix3();
  function update(D, sun, o = {}) { const el = renderer.domElement, H = el.height, W = el.width, dt = ao.beautyRenderTarget.depthTexture; vm.setFromMatrix4(camera.matrixWorldInverse); const t = Math.tan(camera.fov * Math.PI / 360);
    for (const u of [shadow.uniforms, cinema.uniforms]) { u.tDepth.value = dt; u.uNear.value = camera.near; u.uFar.value = camera.far; u.uRes.value.set(W, H); } shadow.uniforms.uTan.value.set(t * camera.aspect, t); shadow.uniforms.uL.value.copy(sun).applyMatrix3(vm).normalize(); shadow.uniforms.uLen.value = Math.max(6, Math.min(18, D * 0.028));
    const c = Math.max(0, Math.min(1, (Math.log10(D) - 2.1) / 1.2)); const cu = cinema.uniforms; cu.uFocus.value = o.focus || D; cu.uK.value = (2.3 - 2.0 * c) * (0.42 + 0.26 * Math.max(0, Math.min(1, (D - 60) / 200))); cu.uBlur.value = H * (0.0135 - 0.0095 * c); cu.uHazeAmt.value = 0.16 * (1 - c); cu.uDOF.value = o.dof === false ? 0 : 1; cu.uSharp.value = 0.10 + 0.35 * c;
    ao.configuration.aoRadius = Math.max(4, Math.min(34, D * 0.011)); ao.configuration.distanceFalloff = Math.max(0.5, Math.min(12, D * 0.004)); ao.configuration.intensity = o.ao || (2.1 - 0.8 * c); fxaa.uniforms.resolution.value.set(1 / W, 1 / H); }
  return { composer, ao, shadow, cinema, bloom, fxaa, update };
}
