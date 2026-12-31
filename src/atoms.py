# atoms.py — the real atoms the page shows close up. Draws every molecule from 96 sides, atom by atom, keeps the atoms that can be seen, and packs them into ../docs/atoms.json
# Needs lib.json and lib.bin (the page's surfaces) and /tmp/atoms (written by export_atoms.py from the Protein Data Bank files)
import numpy as np, json, os, gzip, base64, time
from numba import njit, prange
from scipy.spatial import cKDTree
RAD = np.array([0.172, 0.158, 0.150, 0.182]); PX = 0.05; NV = 96
def dirs(n):
    i = np.arange(n) + 0.5; ph = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1)
@njit(cache=True)
def splat(U, V, Z, r, nx, ny, px, seen):
    zb = np.full((nx, ny), -1e9, np.float32); ib = np.full((nx, ny), -1, np.int32)
    for i in range(len(U)):
        R = r[i]; a0 = int((U[i] - R) / px); a1 = int((U[i] + R) / px) + 1; b0 = int((V[i] - R) / px); b1 = int((V[i] + R) / px) + 1
        for a in range(max(a0, 0), min(a1 + 1, nx)):
            da = (a + 0.5) * px - U[i]
            for b in range(max(b0, 0), min(b1 + 1, ny)):
                db = (b + 0.5) * px - V[i]; q = R * R - da * da - db * db
                if q <= 0: continue
                z = Z[i] + q ** 0.5
                if z > zb[a, b]: zb[a, b] = z; ib[a, b] = i
    for a in range(nx):
        for b in range(ny):
            if ib[a, b] >= 0: seen[ib[a, b]] += 1
@njit(parallel=True, cache=True)
def allviews(X, r, D, Rm, px):
    n = len(X); nv = len(D); nt = 2; acc = np.zeros((nt, n), np.float32); best = np.zeros((nt, n), np.float32); dv = np.zeros((nt, n, 3), np.float32); ng = int(2 * Rm / px) + 4
    for t in prange(nt):
        seen = np.zeros(n, np.float32); U = np.empty(n, np.float32); V = np.empty(n, np.float32); Z = np.empty(n, np.float32)
        for v in range(t, nv, nt):
            d = D[v]; 
            if abs(d[2]) < 0.9: ux, uy, uz = -d[1], d[0], 0.0
            else: ux, uy, uz = 0.0, -d[2], d[1]
            L = (ux * ux + uy * uy + uz * uz) ** 0.5; ux /= L; uy /= L; uz /= L; wx = d[1] * uz - d[2] * uy; wy = d[2] * ux - d[0] * uz; wz = d[0] * uy - d[1] * ux
            for i in range(n):
                U[i] = X[i, 0] * ux + X[i, 1] * uy + X[i, 2] * uz + Rm; V[i] = X[i, 0] * wx + X[i, 1] * wy + X[i, 2] * wz + Rm; Z[i] = X[i, 0] * d[0] + X[i, 1] * d[1] + X[i, 2] * d[2]; seen[i] = 0
            splat(U, V, Z, r, ng, ng, px, seen)
            for i in range(n):
                f = seen[i] * px * px / (3.14159 * r[i] * r[i]); acc[t, i] += f
                if f > best[t, i]: best[t, i] = f
                for k in range(3): dv[t, i, k] += f * d[k]
    return acc, best, dv
def surfaces():
    """the page's own surfaces, unpacked again: every atom takes the colour group of the surface next to it"""
    L = json.load(open('lib.json')); u8 = np.fromfile('lib.bin', np.uint8); o = 0; out = {}
    for m in L:
        for lv, (nv, nf) in enumerate([(m['nv'], m['nf'])] + ([(m['nv1'], m['nf1'])] if m['nv1'] else [])):
            o += nf * 6; pos = np.empty((nv, 3))
            for k in range(3): z = u8[o:o + nv].astype(np.int64) | (u8[o + nv:o + 2 * nv].astype(np.int64) << 8); o += nv * 2; pos[:, k] = ((np.cumsum((z >> 1) ^ -(z & 1)) + 32768) % 65536 - 32768) * m['s']
            if lv == 0: out[m['k']] = (pos, u8[o:o + nv].copy())
            o += nv * 2
    return L, out
def morton(q):
    c = np.zeros(len(q), np.int64)
    for b in range(13):
        for k in range(3): c |= ((q[:, k] >> b) & 1) << (3 * b + k)
    return c
def oct8(n):
    n = n / np.maximum(np.abs(n).sum(1, keepdims=True), 1e-9); p = n[:, :2].copy(); neg = n[:, 2] < 0; p[neg] = (1 - np.abs(n[neg][:, [1, 0]])) * np.where(n[neg][:, :2] >= 0, 1, -1); return np.clip(np.round((p * 0.5 + 0.5) * 15), 0, 15).astype(np.int64)
SKIP = {'atpm', 'dot', 'clath'}; STEP = 0.02; TIER = (0.13, 0.075, 0.042); HEAVY = {'vault': 0.10, 'npc': 0.10}       # clathrin is known only as one point per amino acid
if __name__ == '__main__':
    L, S = surfaces(); D = dirs(NV); t0 = time.time(); meta = []; col = [[] for _ in range(6)]; tot = 0
    for m in L:
        k = m['k']; f = f'/tmp/atoms/{k}.npz'
        if k in SKIP or not os.path.exists(f): meta.append([k, 0, 0, 0]); continue
        z = np.load(f); X = z['X'].astype(np.float32) * 0.004; e = z['e']; r = RAD[e].astype(np.float32) * 1.06; Rm = float(np.linalg.norm(X, axis=1).max()) + 0.4
        a, b, dv = allviews(X, r, D, Rm, PX); sky = a.sum(0) / NV; dv = dv.sum(0); keep = np.flatnonzero((b.max(0) > 0.12) & (sky > HEAVY.get(k, TIER[2]))); X = X[keep].astype(float); sky = sky[keep]; n = dv[keep] / np.maximum(np.linalg.norm(dv[keep], axis=1, keepdims=True), 1e-9); e = e[keep].astype(np.int64); t = np.where(sky > TIER[0], 0, np.where(sky > TIER[1], 1, 2))
        P, gv = S[k]; _, j = cKDTree(P).query(X); q = np.round(X / STEP).astype(np.int64) + 4096; assert q.min() >= 0 and q.max() < 8192, k; o = oct8(n); vg = gv[j].astype(np.int64); i = np.lexsort((morton(q), t)); q, o, e, vg, sky, t = q[i], o[i], e[i], vg[i], sky[i], t[i]
        for c in range(3): d = np.diff(q[:, c], prepend=4096); col[c].append(((d << 1) ^ (d >> 63)).astype(np.uint16))
        col[3].append((o[:, 0] << 4 | o[:, 1]).astype(np.uint8)); col[4].append((vg << 2 | e).astype(np.uint8)); col[5].append(np.clip(np.round(np.sqrt(np.clip(sky / 0.45, 0, 1)) * 31), 0, 31).astype(np.uint8)); c = np.bincount(t, minlength=3); meta.append([k, int(c[0]), int(c[0] + c[1]), len(q)]); tot += len(q)
    raw = b''.join([(np.concatenate(c) & 255).astype(np.uint8).tobytes() + (np.concatenate(c) >> 8).astype(np.uint8).tobytes() for c in col[:3]] + [np.concatenate(c).tobytes() for c in col[3:]])
    json.dump({'about': 'Atoms on the outside of every molecule in the cell, from its Protein Data Bank entry. n: name, then how many atoms in the first tier, the first two, all three. d (gzip, base64): x, y, z in steps of 0.02 nm (difference to the atom before, zigzag, low bytes then high bytes), outward direction, colour group and element, open sky.', 'n': meta, 'd': base64.b64encode(gzip.compress(raw, 9)).decode()}, open('../docs/atoms.json', 'w'), separators=(',', ':')); print(tot, 'atoms', round(os.path.getsize('../docs/atoms.json') / 1e6, 2), 'MB', round(time.time() - t0), 's')
