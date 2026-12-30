# hslab.py — the real slab of HeLa cell in scene coordinates (nm): x right, y up, z towards the viewer, cut at z = 0
import numpy as np
from scipy import ndimage
h = 4.0; _z = np.load('slab.npz'); NM = [str(n) for n in _z['names']]; _b = _z['b'][30:1035, 0:700]          # u -2.68..1.34 um, v -1.80..1.00 um
X0, Y0, NX, NY, NZ = -2010., -1400., *_b.shape; KZ = 45                                                     # layer KZ starts at z = 0
X1, Y1 = X0 + NX * h, Y0 + NY * h; ZC = (np.arange(NZ) - KZ + .5) * h                                       # z of the layer centres: -178 .. +58
def lab(n): return ((_b >> NM.index(n + '_seg')) & 1).astype(bool)
def xy(i, j): return X0 + (np.asarray(i) + .5) * h, Y0 + (np.asarray(j) + .5) * h
def world(P):                                                                                                # scene nm -> position in the HeLa scan (um)
    P = np.atleast_2d(P); return _z['O'] + np.outer(P[:, 0] / 1e3 - .67, _z['u']) + np.outer(P[:, 1] / 1e3 - .40, _z['v']) + np.outer(P[:, 2] / 1e3, _z['w'])
def em(): a = np.load('em_plane.npy').astype(float)[30:1035, 0:700]; m = a.mean(2); lo, hi = np.percentile(m[m > 0], [.5, 99.5]); return 1 - np.clip((m - lo) / (hi - lo), 0, 1)
def smooth(m, s): return ndimage.gaussian_filter(m.astype(np.float32), s)
