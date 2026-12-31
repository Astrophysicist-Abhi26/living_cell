// speed.js — keeps the live model fluid on any computer. The look comes first: atoms and then sharpness give way before light and shadow do, whatever did not help is taken back at once, and everything returns as soon as the computer is quick again
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
export class Speed {
  // io: atoms (asked for by the picture), beads, capA, capT, dpr, maxDPR and step(k, off), which leaves out or brings back the k-th refinement (0: finer shading, 1: beaded threads, 2: focus blur, 3: glow, 4: sun shadows)
  constructor(io, big = false) { this.io = io; this.big = big; this.start = io.dpr; this.a0 = io.capA; this.t = []; this.sum = 0; this.q = 0; this.fast = false; this.skip = 0; this.cut = null; this.keep = 0; this.wait = 15000; this.top = 4e6; this.soft = null; this.hard = null; this.sharp = 0; this.pause = 15000; this.hold = 0; this.rest = 8000; this.back = -1e9; }
  reset() { this.t.length = 0; this.sum = 0; }
  // dt: seconds since the last frame; now: milliseconds; need: how long computing and drawing one frame really took, if known. When frames come far more slowly than that, the browser is holding the page back (covered window, battery saver), and leaving things out would not help
  frame(dt, now, need = 0) { if (dt > 0.7 || (need && dt > 2 * need + 0.015)) return; this.t.push(dt); this.sum += dt; const n = this.t.length; if (n < 36 && (n < 10 || this.sum < 1.5)) return; const m = this.t.sort((a, b) => a - b)[n >> 1]; this.reset(); return this.decide(m, now); }
  up(now) { this.io.step(this.q++, true); this.skip = 1; if (now - this.back < 20000) this.rest = Math.min(240000, this.rest * 3); this.hold = now + this.rest; return 'refinement ' + this.q + ' off'; }
  softer(m, lo, now) { const io = this.io; this.soft = { m, d: io.dpr }; io.dpr = Math.max(lo, io.dpr * clamp(Math.sqrt(0.034 / m), 0.72, 0.9)); this.sharp = now + 6000; return 'less sharp'; }
  decide(m, now) {
    const io = this.io, L = Math.min(io.atoms, io.capA), T = io.beads, c = this.cut, s = this.soft, h = this.hard; this.fast = this.big && m < 0.0178;
    if (this.skip) { this.skip--; return; }
    if (c) { this.cut = null; if (m > c.m * 0.9) { io.capA = c.a; io.capT = c.t; this.keep = now + this.wait; this.wait = Math.min(600000, this.wait * 4); return 'atoms back, they were not the reason'; } }
    if (s) { this.soft = null; if (m > s.m * 0.93 && m < s.m * 1.3) { io.dpr = s.d; this.firm = now + this.pause; this.pause = Math.min(600000, this.pause * 4); return 'sharp again, it was not the pixels'; } }
    if (h) { this.hard = null; if (m > 0.040 && m > h.m * 1.07) { io.dpr = h.d; this.sharp = now + this.pause; this.pause = Math.min(600000, this.pause * 4); return 'too sharp'; } }
    if (m > 0.024 && L + T > 60000 && now >= this.keep) { const f = clamp(0.017 / m, 0.25, 0.8); this.cut = { m, a: io.capA, t: io.capT }; this.skip = 1; this.top = L; io.capA = Math.max(25000, L * f); io.capT = Math.max(20000, Math.min(io.capT, T || 1e9) * f); this.sharp = now + 5000; return 'fewer atoms'; }
    const may = now >= (this.firm || 0);
    if (m > 0.040 && io.dpr > 1.01 && may) return this.softer(m, 1, now);
    if (m > 0.050 && this.q < 2 || m > 0.066 && this.q < 3) return this.up(now);
    if (m > 0.066) { if (io.dpr > 0.76 && may) return this.softer(m, 0.75, now); if (m > 0.10 && this.q < 5) return this.up(now); return; }
    if (this.q && m < 0.034 && now >= this.hold) { io.step(--this.q, false); this.skip = 1; this.back = now; this.top = 4e6; return 'refinement ' + (this.q + 1) + ' back'; }
    if (io.dpr < this.start - 0.01 && now >= this.sharp && m < 0.037) { this.hard = { m, d: io.dpr }; io.dpr = Math.min(this.start, io.dpr * 1.12); this.sharp = now + 2000; return 'sharper'; }
    if (m < (io.capA < this.a0 * 0.6 ? 0.022 : 0.0178) && io.atoms > io.capA * 0.95 && io.capA < Math.min(3.2e6, this.top * 0.8)) { io.capA *= 1.35; io.capT = Math.min(420000, io.capT * 1.35); return 'more atoms'; }
    if (io.dpr < io.maxDPR && now >= this.sharp && m < 0.0185) { io.dpr = Math.min(io.maxDPR, io.dpr * 1.12); this.sharp = now + 2500; return 'sharper'; }
  }
}
