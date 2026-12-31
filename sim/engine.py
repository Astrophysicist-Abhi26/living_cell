"""Living Cell simulation engine, step 1: Brownian motion of crowded proteins.

Each protein is a hard sphere in water. A move is a Gaussian displacement of
variance 2*D0*dt per axis and is refused if it would overlap a neighbour
(Cichocki & Hinsen's scheme; exact for hard spheres as dt -> 0).
Units: nm and microseconds. Not included: flow of the water between proteins
(hydrodynamic interactions), attraction, charge, shape.
"""
import numpy as np
import numba as nb

KB = 1.380649e-23

def stokes_einstein(radius_nm, temp_c, viscosity_mpas):
    """D0 in nm^2/us for a sphere of hydrodynamic radius radius_nm."""
    d = KB * (temp_c + 273.15) / (6 * np.pi * viscosity_mpas * 1e-3 * radius_nm * 1e-9)
    return d * 1e12  # m^2/s -> nm^2/us (1 um^2/s = 1 nm^2/us)

@nb.njit(cache=True)
def _seed(s):
    np.random.seed(s)

@nb.njit(cache=True)
def _build(pos, L, nc, head, nxt):
    head[:] = -1
    for i in range(pos.shape[0]):
        c = 0
        for k in range(3):
            c = c * nc + min(int(pos[i, k] / L * nc), nc - 1)
        nxt[i] = head[c]; head[c] = i

@nb.njit(cache=True)
def _hit(pos, r, i, p, L, nc, head, nxt):
    a0 = min(int(p[0] / L * nc), nc - 1); a1 = min(int(p[1] / L * nc), nc - 1); a2 = min(int(p[2] / L * nc), nc - 1)
    for x in range(-1, 2):
        for y in range(-1, 2):
            for z in range(-1, 2):
                j = head[(((a0 + x) % nc) * nc + (a1 + y) % nc) * nc + (a2 + z) % nc]
                while j >= 0:
                    if j != i:
                        s = 0.0
                        for k in range(3):
                            d = p[k] - pos[j, k]
                            d -= L * np.rint(d / L)
                            s += d * d
                        if s < (r[i] + r[j]) ** 2:
                            return True
                    j = nxt[j]
    return False

@nb.njit(cache=True)
def _cell(p, L, nc):
    c = 0
    for k in range(3):
        c = c * nc + min(int(p[k] / L * nc), nc - 1)
    return c

@nb.njit(cache=True)
def _sweeps(pos, true, r, sd, L, nc, head, nxt, n):
    acc = 0; N = pos.shape[0]; p = np.empty(3); d = np.empty(3)
    for _ in range(n * N):
        i = np.random.randint(N)
        for k in range(3):
            d[k] = np.random.normal() * sd[i]
            p[k] = (pos[i, k] + d[k]) % L
        if _hit(pos, r, i, p, L, nc, head, nxt):
            continue
        a = _cell(pos[i], L, nc); b = _cell(p, L, nc)
        if a != b:
            j = head[a]
            if j == i: head[a] = nxt[i]
            else:
                while nxt[j] != i: j = nxt[j]
                nxt[j] = nxt[i]
            nxt[i] = head[b]; head[b] = i
        for k in range(3):
            pos[i, k] = p[k]; true[i, k] += d[k]
        acc += 1
    return acc

@nb.njit(cache=True)
def _place(pos, r, L, nc, head, nxt, tries):
    """Random insertion in the order given (largest first)."""
    head[:] = -1; p = np.empty(3)
    for i in range(pos.shape[0]):
        ok = False
        for _ in range(tries):
            for k in range(3): p[k] = np.random.random() * L
            if not _hit(pos, r, i, p, L, nc, head, nxt):
                ok = True; break
        if not ok: return i
        pos[i] = p; c = _cell(p, L, nc); nxt[i] = head[c]; head[c] = i
    return pos.shape[0]

def overlaps(pos, r, L):
    n = 0
    for i in range(len(r) - 1):
        d = pos[i + 1:] - pos[i]; d -= L * np.rint(d / L)
        n += int(((d ** 2).sum(1) < (r[i + 1:] + r[i]) ** 2 * (1 - 1e-12)).sum())
    return n

def simulate(r, D0, phi, dt, t_total, t_frame, t_equil, seed):
    """Returns times and unwrapped positions (frames, N, 3), box length, acceptance."""
    order = np.argsort(-r); r = r[order].astype(float); D0 = D0[order].astype(float)
    L = (4 / 3 * np.pi * (r ** 3).sum() / phi) ** (1 / 3)
    nc = int(L / (2 * r.max()))
    if nc < 3: raise ValueError("box too small for the largest protein")
    _seed(seed)
    N = len(r); pos = np.zeros((N, 3)); true = np.zeros((N, 3))
    head = np.empty(nc ** 3, np.int64); nxt = np.full(N, -1, np.int64)
    got = _place(pos, r, L, nc, head, nxt, 200000)
    if got < N: raise RuntimeError(f"could only place {got} of {N}")
    sd = np.sqrt(2 * D0 * dt)
    _sweeps(pos, true, r, sd, L, nc, head, nxt, int(round(t_equil / dt)))
    true[:] = 0
    per = max(1, int(round(t_frame / dt))); nf = int(round(t_total / (per * dt)))
    out = np.zeros((nf + 1, N, 3), np.float32); acc = 0
    for f in range(1, nf + 1):
        acc += _sweeps(pos, true, r, sd, L, nc, head, nxt, per); out[f] = true
    assert overlaps(pos, r, L) == 0
    return dict(t=np.arange(nf + 1) * per * dt, x=out, L=L, acc=acc / (nf * per * N), r=r, D0=D0, pos=pos.copy())

def msd(x, lags):
    return np.array([((x[l:] - x[:-l]) ** 2).sum(2).mean(0) for l in lags])  # (lag, particle)
