# grade.py — film grade for the rendered frames: gentle glow, soft highlight shoulder, colour, vignette, light sharpening
import sys, os; sys.path.insert(0, os.path.expanduser('~/living_cell/py'))
import numpy as np, OpenEXR
from PIL import Image
from scipy.ndimage import gaussian_filter
def load(p):
    with OpenEXR.File(p) as f: ch = f.channels(); return np.array(ch['RGB'].pixels if 'RGB' in ch else np.stack([ch[c].pixels for c in 'RGB'], -1), np.float32)[..., :3]
def grade(x, exp=1.06, sat=1.10, vig=.14, glow=.06, sharp=.35, con=1.09, warm=(1.0, 1.0, 1.0)):
    h = x.shape[0]; x = np.nan_to_num(np.maximum(x, 0)) * exp * np.array(warm, np.float32)
    if glow: b = np.minimum(x, 4.); g = sum(gaussian_filter(b, (h * s, h * s, 0), truncate=3) * w for s, w in ((.004, .5), (.013, .3), (.035, .2))); x = x * (1 - glow) + g * glow
    l = x @ np.array([.2126, .7152, .0722], np.float32); x = np.maximum(l[..., None] + (x - l[..., None]) * sat, 0)
    m = x.max(-1); k = .62; t = np.where(m > k, k + (1 - k) * (1 - np.exp(-(m - k) / (1 - k))), m); w = .30 * np.clip((m - .9) / 1.6, 0, 1); s = np.where(m > 1e-6, t / np.maximum(m, 1e-6), 1); x = x * s[..., None] * (1 - w[..., None]) + t[..., None] * w[..., None]
    y = np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055); y = np.clip(y, 0, 1); y = np.clip((y - .5) * con + .5 - (con - 1) * .05, 0, 1)
    if sharp: y = np.clip(y + sharp * (y - gaussian_filter(y, (.9, .9, 0))), 0, 1)
    if vig: H, W = y.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; r = ((xx / W - .5) ** 2 + (yy / H - .5) ** 2); y = y * (1 - vig * 2 * r)[..., None]
    return (y * 255 + np.random.default_rng(0).uniform(0, 1, y.shape)).clip(0, 255).astype(np.uint8)
if __name__ == '__main__':
    for p in sys.argv[1:]: a = grade(load(p)); o = p.replace('.exr', '.jpg'); Image.fromarray(a).save(o, quality=93, subsampling=0); print(o, a.shape, a.reshape(-1, 3).mean(0).round(1), np.percentile(a.mean(-1), [5, 50, 95]).round(1))
