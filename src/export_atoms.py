# export_atoms.py — oriented heavy atoms of every species, quantised, for finer surfaces on the render machine
import sys, json, os, numpy as np, pickle, traceback
from multiprocessing import Pool
sys.argv = sys.argv[:1]
import species as SP
OUTD = '/tmp/atoms'; os.makedirs(OUTD, exist_ok=True)
def go(key):
    try:
        if os.path.exists(f'{OUTD}/{key}.npz'): return key + ' have'
        fn, k = SP.S[key]; m, g, pal, info = fn(); X = np.asarray(m.X, float); q = np.round(X / 0.004); assert np.abs(q).max() < 32760, (key, np.abs(X).max())
        E = getattr(m, 'E', None); e = np.zeros(len(X), np.uint8) if E is None or len(E) != len(X) else np.select([np.isin(E, ['N']), np.isin(E, ['O']), np.isin(E, ['S', 'P'])], [1, 2, 3], 0).astype(np.uint8)
        P = [list(map(float, c if not isinstance(c, str) else SP.lin(c))) for c in pal]; ab = np.array([isinstance(c, str) or len(c) > 3 for c in pal]); P = [p[:3] for p in P]; np.savez_compressed(f'{OUTD}/{key}.npz', X=q.astype(np.int16), g=np.asarray(g).astype(np.uint8), e=e, pal=np.array(P), mono=int(info.get('mono', 0)), abs_=ab); return f'{key} {len(X)} {e.max()}'
    except Exception as ex: return f'{key} FAIL {ex}'
if __name__ == '__main__':
    keys = [m['k'] for m in json.load(open('lib.json')) if m['k'] != 'dot']
    with Pool(2, maxtasksperchild=6) as p:
        for i, r in enumerate(p.imap_unordered(go, keys)):
            if 'FAIL' in r or i % 20 == 0: print(r, flush=True)
    print('done', len(os.listdir(OUTD)))
