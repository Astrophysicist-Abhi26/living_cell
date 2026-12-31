"""Step 1 runs: engine against hard-sphere theory, then a HeLa protein mixture."""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import engine as E

GFP_KDA, TEMP, VISC = 27.0, 22.0, 0.954      # C; mPa s, water at 22 C
R_MIN = lambda kda: 0.066 * (kda * 1e3) ** (1 / 3)   # nm, compact sphere at 0.73 cm3/g
HYDRO = 1.25                                  # hydrodynamic / compact radius, a model choice

def brady(p):
    return 1 / (1 + 2 * p * (1 - p / 2) / (1 - p) ** 3)

def mono(a):
    phi, step, N, T, seed = a
    r = np.full(N, 2.5); D = np.full(N, 100.0); tau = 0.25
    s = E.simulate(r, D, phi, (step * 5) ** 2 / 200, T * tau, 0.5 * tau, 5 * tau, seed)
    lags = np.arange(8, 33, 4)
    d, e = E.ratio(s, np.arange(N), lags)
    raw = np.polyfit(lags * s["t"][1], E.msd(s["x"], lags).mean(1), 1)[0] / 600
    return dict(test="mono", phi=phi, step=step, N=N, T_tau=T, D=d, err=e, raw=raw, accept=s["acc"])

def hela(path):
    d = pd.read_excel(path, sheet_name="Compact HeLa Spatial Proteome")
    d = d[["Mol. weight [kDa]", "Cytosolic Pool", "Estimated Copy number per cell"]].apply(pd.to_numeric, errors="coerce").dropna()
    d.columns = ["kda", "cyt", "copies"]
    return d.assign(n=d.cyt * d.copies).query("n > 0")

BINS = [0, 20, 40, 80, 160, 1e9]
def mix(a):
    phi, step, N, T, seed, kda, p = a
    rng = np.random.default_rng(seed)
    m = rng.choice(kda, N, p=p)
    r = R_MIN(m); D = E.stokes_einstein(r * HYDRO, TEMP, VISC)
    Dg = E.stokes_einstein(R_MIN(GFP_KDA) * HYDRO, TEMP, VISC); tau = 25 / Dg
    s = E.simulate(r, D, phi, (step * 5) ** 2 / (2 * Dg), T * tau, 0.5 * tau, 5 * tau, seed)
    lags = np.arange(8, 33, 4); mm = (s["r"] / 0.066) ** 3 / 1e3; out = []
    for lo, hi in zip(BINS[:-1], BINS[1:]):
        sel = np.where((mm >= lo) & (mm < hi))[0]
        if len(sel) < 40: continue
        d, e = E.ratio(s, np.random.default_rng(0).permutation(sel), lags)
        out.append(dict(test="hela", phi=phi, step=step, seed=seed, lo=lo, hi=hi, n=len(sel), kda=mm[sel].mean(), D=d, err=e, D0=s["D0"][sel].mean(), L=s["L"], accept=s["acc"], us=s["t"][-1]))
    return out
