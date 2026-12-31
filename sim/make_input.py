"""Writes an input file for bd.c.  mono PHI N | hela VARIANT PARTS NRIB SEED   (PARTS: P, PR, PRF)"""
import sys, json, os
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); KB = 1.380649e-23
SE = lambda r, T=25.0, eta=0.89: KB * (T + 273.15) / (6 * np.pi * eta * 1e-3 * r * 1e-9) * 1e12
RMIN = lambda kda: 0.066 * (np.asarray(kda) * 1e3) ** (1 / 3)
# GFP chains: hydrodynamic radius from their measured diffusion in solution relative to one GFP (Pack et al. 2006, diffusion times)
TAU = np.array([21 * 280 / 76, 125.8, 147.4, 185.4, 200.0]); RH_GFP = 1.25 * RMIN(27) * TAU / TAU[0]

def filament(L, rng, length, r, step):
    """Straight rods made of fixed beads, periodic; random line through the box, total length given."""
    out = []; left = length
    while left > step:
        p = rng.random(3) * L; d = rng.normal(size=3); d /= np.linalg.norm(d); l = min(left, L)
        k = np.arange(0, l, step); out.append(np.c_[(p + k[:, None] * d) % L, np.full(len(k), r)]); left -= l
    return np.vstack(out) if out else np.zeros((0, 4))

def hela(variant, parts, nrib, seed, path):
    c = json.load(open(H + "/step2_composition.json")); rng = np.random.default_rng(seed)
    V = nrib / (c["Nrib"] / (c["Vcyt_um3"] * 1e9)); L = V ** (1 / 3)
    kda, p = np.loadtxt(H + "/hela_free.txt").T; p /= p.sum(); f = 1.25 if variant == "B" else 1.0
    target = c["phi_protein_stokes" if variant == "B" else "phi_protein_compact"] * V
    rg = RH_GFP if variant == "B" else RMIN(27.0 * np.arange(1, 6)); rows = []; vol = 0.0
    for n in range(5):
        for _ in range(10): rows.append((rg[n], SE(RH_GFP[n]), n + 1)); vol += 4 / 3 * np.pi * rg[n] ** 3
    while vol < target:
        m = rng.choice(kda, p=p); r = RMIN(m) * f
        if r > 12: continue
        rows.append((r, SE(RMIN(m) * 1.25), 10 if m < 20 else 11 if m < 40 else 12 if m < 80 else 13 if m < 160 else 14)); vol += 4 / 3 * np.pi * r ** 3
    if "R" in parts: rows += [(12.5, SE(12.5), 20)] * nrib
    rows.sort(key=lambda x: -x[0]); S = np.zeros((0, 4))
    if "F" in parts:
        S = np.vstack([filament(L, rng, c["actin_nm_per_nm3"] * V, 3.5, 2.7), filament(L, rng, c["mt_nm_per_nm3"] * V, 12.5, 8.0)])
    with open(path, "w") as o:
        o.write(f"{L} {len(rows)} {len(S)}\n"); o.writelines("%.6g %.6g %d\n" % r for r in rows); o.writelines("%.6g %.6g %.6g %.6g\n" % tuple(s) for s in S)
    return L, len(rows), len(S)

def mono(phi, N, path):
    L = (4 / 3 * np.pi * 2.5 ** 3 * N / phi) ** (1 / 3)
    open(path, "w").write(f"{L} {N} 0\n" + "2.5 100 0\n" * N); return L, N, 0

if __name__ == "__main__":
    a = sys.argv
    print(mono(float(a[2]), int(a[3]), a[4]) if a[1] == "mono" else hela(a[2], a[3], int(a[4]), int(a[5]), a[6]))
