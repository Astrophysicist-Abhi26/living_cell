// node speedtest.mjs — tries the speed control on simulated computers
import { Speed } from './speed.js';
// a simple computer: base time, time per atom, time per pixel; a slow phase multiplies everything
function run(name, { base, atom, pix, mp, capA, hz = 60, big = false, maxDPR = 2, want = 900000, slow = () => 1, held = () => 0, secs = 180, show = 14 }) {
  const off = [0, 0, 0, 0, 0], io = { atoms: want, beads: 60000, capA, capT: 420000, dpr: Math.min(1.5, maxDPR), maxDPR, step(k, o) { off[k] = o ? 1 : 0; } }, s = new Speed(io, big); let t = 0, n = 0; const log = [], hist = [];
  const cost = (time) => { const px = mp * io.dpr * io.dpr * (1 - 0.12 * off[0] - 0.08 * off[2] - 0.05 * off[3] - 0.15 * off[4]); return Math.max(1 / hz, slow(time) * (base * (1 - 0.25 * off[4] - 0.15 * off[1]) + atom * Math.min(io.atoms, io.capA) + pix * px)); };
  while (t < secs) { const own = cost(t), dt = Math.max(own, held(t)) * (0.97 + 0.06 * Math.random()); t += dt; io.beads = off[1] ? 0 : Math.min(60000, io.capT); const r = s.frame(dt, t * 1000, own * 1.2); if (r) log.push(`${t.toFixed(0)}s ${(dt * 1000).toFixed(0)}ms ${r} (dpr ${io.dpr.toFixed(2)}, atoms ${Math.round(Math.min(io.atoms, io.capA) / 1000)}k, off ${off.join('')})`); if (Math.floor(t / 30) > n) { n++; hist.push(`${n * 30}s: ${(cost(t) * 1000).toFixed(0)} ms, dpr ${io.dpr.toFixed(2)}, ${Math.round(Math.min(io.atoms, io.capA) / 1000)}k, off ${off.join('')}`); } }
  console.log(`\n== ${name}: ${log.length} changes\n` + log.slice(0, show).join('\n') + '\n-- ' + hist.join(' | '));
}
run('RTX, window at dpr 1', { base: 0.006, atom: 4e-9, pix: 1.0e-3, mp: 1.8, capA: 900000, big: true, maxDPR: 1, want: 1.4e6 });
run('MacBook Pro M4, quick', { base: 0.012, atom: 6e-9, pix: 4.0e-3, mp: 1.48, capA: 900000, hz: 120 });
run('MacBook Pro M4, throttled 5 times', { base: 0.012, atom: 6e-9, pix: 4.0e-3, mp: 1.48, capA: 900000, hz: 120, slow: () => 5 });
run('MacBook Pro M4, throttled for the first minute', { base: 0.012, atom: 6e-9, pix: 4.0e-3, mp: 1.48, capA: 900000, hz: 120, slow: (t) => (t < 60 ? 5 : 1), show: 40 });
run('MacBook, whole cell, not held up by pixels', { base: 0.030, atom: 6e-9, pix: 0.9e-3, mp: 1.1, capA: 900000, hz: 120, want: 0, show: 30 });
run('MacBook, a short rush of other work', { base: 0.012, atom: 6e-9, pix: 4.0e-3, mp: 1.48, capA: 900000, hz: 120, want: 0, slow: (t) => (t > 20 && t < 35 ? 3 : 1), show: 30 });
run('MacBook, window covered from 20 s to 60 s', { base: 0.012, atom: 6e-9, pix: 4.0e-3, mp: 1.48, capA: 900000, hz: 120, want: 0, held: (t) => (t > 20 && t < 60 ? 0.25 : 0) });
run('Intel laptop', { base: 0.035, atom: 5e-8, pix: 1.6e-2, mp: 1.3, capA: 126000 });
