"""Brownian motion of the free molecules of the interactive cell, with their real shapes (clusters of balls), on the GPU.
Every step: a random thermal move and turn of the size that water at 37 C gives a body of that mass (Stokes-Einstein), then
overlaps with other molecules, threads and walls are pushed apart. Lanes of the moving machines stay free (as in fill7.py).
move7.py cell OUT.npz        the cell
move7.py test PHI OUT.json   equal spheres, to compare with known results"""
import sys, os, json, math, time
HOME = os.path.expanduser('~/living_cell'); sys.path[:0] = [HOME + '/real']
import numpy as np, torch
from phys import *
KT = 1.380649e-23 * 310.15; ETA = 0.69e-3
DT = lambda r: KT / (6 * np.pi * ETA * r * 1e-9) * 1e12              # nm2/us
DR = lambda r: KT / (8 * np.pi * ETA * (r * 1e-9) ** 3) * 1e-6       # rad2/us

def bd(X, Dt, Dr, dt, n, zcap=None, relax=1, rec=None, every=0):
    st, sr = torch.sqrt(2 * Dt * dt)[:, None], torch.sqrt(2 * Dr * dt)[:, None]; ov = []
    for i in range(1, n + 1):
        X.P = X.P + torch.randn_like(X.P) * st
        if Dr.max() > 0: X.Q = qmul(qexp(torch.randn_like(X.P) * sr), X.Q); X.Q = X.Q / X.Q.norm(dim=1, keepdim=True)
        for _ in range(relax):
            o = X.step(gain=.9, maxd=1.0)
            if zcap is not None: X.P[:, 2] = torch.minimum(X.P[:, 2], zcap)
        ov.append(o[0])
        if every and i % every == 0: rec()
    return float(np.mean(ov))

def test(phi, out):
    N, r, D, T0 = 16000, 2.5, 100.0, time.time(); L = (4 / 3 * math.pi * r ** 3 * N / phi) ** (1 / 3); h = 2.5; n = int(L / h) + 9; rg = np.random.default_rng(3)
    ax = (np.arange(n) - 4) * h; g = np.minimum(ax, L - ax); d = np.minimum(np.minimum(g[:, None, None], g[None, :, None]), g[None, None, :])
    W = Walls(dict(lab=np.where(d > 0, 1, 255), dist=np.abs(d) + 3.2, x0=ax[0] - 2, y0=ax[0] - 2, z0=ax[0], h=h))   # Walls keeps 3.2 nm clear, so the distance is given 3.2 more
    W.lab[:] = 1; W.d = torch.tensor((d + 3.2).astype(np.float32), device=D_)
    m = int(round(N ** (1 / 3))) + 1; q = np.stack(np.meshgrid(*[np.linspace(r, L - r, m)] * 3, indexing='ij'), -1).reshape(-1, 3); q = q[rg.permutation(len(q))[:N]]
    X = Crowd({'s': (np.zeros((1, 3), np.float32), np.array([r], np.float32))}, ['s'], np.zeros(N, int), q, np.tile([0, 0, 0, 1.], (N, 1)), np.ones(N, int), W, cell=5.2, ztop=1e9, zbot=-1e9)
    Dt, Dr = torch.full((N,), D, device=D_), torch.zeros(N, device=D_); tau = 25 / D; res = {}
    for dt in (0.0005, 0.00025):
        bd(X, Dt, Dr, dt, int(3 * tau / dt)); F = []; ov = bd(X, Dt, Dr, dt, int(16 * tau / dt), rec=lambda: F.append(X.P.cpu().numpy()), every=int(.5 * tau / dt)); F = np.array(F)
        mid = (np.abs(F - L / 2).max(2) < L / 2 - 14).all(0); lg = np.arange(8, 21, 3); ms = [((F[l:, mid] - F[:-l, mid]) ** 2).sum(2).mean(0) for l in lg]; sl = np.polyfit(lg * .5 * tau, np.array(ms), 1)[0] / 6 / D
        res[dt] = dict(D=float(sl.mean()), err=float(sl.std() / len(sl) ** .5), n=int(mid.sum()), overlap_nm=ov); print(phi, dt, res[dt], round(time.time() - T0), 's', flush=True)
    json.dump(dict(phi=phi, runs=res), open(out, 'w'))

def cell(out):
    src = open(HOME + '/f72/fill7.py').read().split('\n'); a = next(i for i, l in enumerate(src) if l.startswith('# ----') and 'what is there already' in l)
    b = next(i for i, l in enumerate(src) if l.startswith('top=')); e = next(i for i, l in enumerate(src) if l.startswith('FX=np.r_[FX,TX]'))
    head = '\n'.join(src[:a] + src[a:b]).replace('data/geo2/film_scene.npz', 'data/geo73/film_scene.npz'); G = {'__name__': 'fill'}; exec(head, G)
    S, KEYS, lab, dist, LAB, H, X0, Y0, zz, h, log, load, balls_of = [G[k] for k in ('S', 'KEYS', 'lab', 'dist', 'LAB', 'H', 'X0', 'Y0', 'zz', 'h', 'log', 'load', 'balls_of')]
    use = [k for k in KEYS if k not in ('dot', 'atpm', 'npc') and os.path.exists(f'{HOME}/atoms/{k}.npz')]; B = load(use); have = np.array([k in B for k in KEYS]); P = S['P'].astype(float)
    fr = np.isin(S['CA'], [0, 1, 2]) & (S['KD'] == 0) & (S['S'] > .98) & have[S['sid']] & (P[:, 2] > -100); gi = np.clip(np.round((P[:, 0] - X0) / H).astype(int), 0, LAB.shape[0] - 1), np.clip(np.round((P[:, 1] - Y0) / H).astype(int), 0, LAB.shape[1] - 1); comp = LAB[gi].astype(int)
    W = Walls(dict(lab=lab, dist=dist, x0=X0 - 2, y0=Y0 - 2, z0=zz[0], h=h)); ix = np.where(fr)[0]
    x, r, I = balls_of(S['sid'][ix].astype(int), P[ix], S['Q'][ix].astype(float), S['S'][ix].astype(float), B); v = np.concatenate([W.at(torch.tensor(x[i:i + 400000], device='cuda').float(), torch.tensor(comp[ix][I[i:i + 400000]], device='cuda').long())[0].cpu().numpy() for i in range(0, len(x), 400000)])
    deep = np.zeros(len(ix)); np.maximum.at(deep, I, 3.2 + r - v); ok = deep < 3.0; log('free candidates', len(ix), 'of which clear of walls and lanes', int(ok.sum())); fr[ix[~ok]] = False; ix = ix[ok]
    G.update(np=np, B=B, FX=None); fix = np.where((P[:, 2] > -112) & (S['S'] > 0) & ~fr)[0]; FX, FR, _ = balls_of(S['sid'][fix].astype(int), P[fix], S['Q'][fix].astype(float), S['S'][fix].astype(float), B); G.update(FX=FX, FR=FR); exec('\n'.join(src[b + 1:e + 1]), G); FX, FR = G['FX'], G['FR']
    need = sorted({KEYS[s] for s in S['sid'][ix]}); sid = np.array([need.index(KEYS[s]) for s in S['sid'][ix]]); X = Crowd({k: B[k] for k in need}, need, sid, P[ix], S['Q'][ix].astype(float), comp[ix], W, (FX, FR), ztop=1e9, zbot=-1e9)
    z0 = torch.tensor(P[ix][:, 2], device=D_).float(); zcap = torch.maximum(z0 + .5, torch.full_like(z0, -13.)); X0_ = X.P.clone(); mass = np.array([B[KEYS[s]][2] for s in S['sid'][ix]]); rh = 1.25 * .066 * np.cbrt(mass * 1e3)
    Dt, Dr = torch.tensor(DT(rh), device=D_).float(), torch.tensor(DR(rh), device=D_).float(); t0 = time.time()
    for i in range(80):
        o = X.step(gain=.9, maxd=1.0); X.P[:, 2] = torch.minimum(X.P[:, 2], zcap)
        if i % 20 == 0 or i == 79: log('settle', i, 'overlap %.4f touching %.3f' % o, f'{time.time() - t0:.1f}s')
    dt = 0.0005; F, QF = [], []; rec = lambda: (F.append((X.P - X0_).cpu().numpy()), QF.append(X.Q.cpu().numpy()))
    o = bd(X, Dt, Dr, dt, 100, zcap, 2); log('warmed up, overlap', round(o, 4)); rec(); NF, PER = 32, 20
    for f in range(NF - 1):
        o = bd(X, Dt, Dr, dt, PER, zcap, 2); rec()
        if f % 5 == 0: log('frame', f + 1, 'overlap %.4f nm' % o, 'largest move', round(float((X.P - X0_).norm(dim=1).max()), 1))
    F = np.array(F); QF = np.array(QF); np.savez(out, ix=ix, P0=P[ix], F=F.astype(np.float32), Q=QF.astype(np.float32), mass=mass, comp=comp[ix], dt_frame=dt * PER, overlap=o, D=DT(rh)); log('saved', F.shape)

if __name__ == '__main__': cell(sys.argv[2]) if sys.argv[1] == 'cell' else test(float(sys.argv[2]), sys.argv[3])
