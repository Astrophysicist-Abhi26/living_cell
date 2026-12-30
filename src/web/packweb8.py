# packweb8.py — the live page's molecule library: meshes of version 7 where they exist, light meshes of the real proteins otherwise
import sys, os, json, pickle, re, numpy as np, gzip; sys.path.insert(0, '/home/claude/cell/v5'); os.chdir('/home/claude/cell/v5'); from packlib import encode_mesh, pack
O = '/home/claude/cell/v8/web/'; need = json.load(open(O + 'need.json')); lib8 = {m['k']: m for m in json.load(open('../v8/lib8.json'))}; have = {p[:-4] for p in os.listdir('lib')}
src = open('/home/claude/cell/v8/page/live.js').read(); live = {k for k in lib8 if re.search(r"['\"]" + re.escape(k) + r"['\"]", src)} | {'dot'}; keys = sorted((set(need) | live) - {'npc'}); print('kinds', len(keys), 'only in motion', sorted(live - set(need)), 'missing', [k for k in keys if k not in have and not os.path.exists(O + f'm_{k}.npz')])
old = [k for k in keys if k in have and not os.path.exists(O + f'm_{k}.npz')]; new = [k for k in keys if os.path.exists(O + f'm_{k}.npz')]; meta, blob = pack(old); rest = [k for k in keys if k not in old and k not in new]
PAL9 = [[round(int(h[i:i + 2], 16) / 255, 3) for i in (1, 3, 5)] for h in ('#CFC4B2', '#EFE8DA', '#E3D8C6', '#E2937C', '#B9A795', '#A8968A', '#D98C76', '#F2C9A6', '#C7B79C')]
FL = []
def shape(k):
    d = np.load(O + f'm_{k}.npz'); r = float(d['r']); scale = r / 2600 if not k.startswith('npc') else r / 7000; por = k.startswith('npc'); out = []; bl = []
    for q in (0, 1):
        if f'v{q}' not in d.files: continue
        v, f, a = d[f'v{q}'], d[f'f{q}'], d[f'a{q}'].astype(float) / 255; g = d[f'g{q}'].astype(np.uint8) if por else np.zeros(len(v), np.uint8); ao = (np.clip(np.round(a * 31), 0, 31) * 4).astype(np.uint8); vol = np.einsum('ij,ij->i', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum(); f = f[:, ::-1] if vol < 0 else f; FL.append(vol < 0); u = np.unique(f); mp = np.full(len(v), -1); mp[u] = np.arange(len(u)); assert len(u) < 65536; nv, nf, b = encode_mesh(v[u].astype(float), mp[f], [g[u], ao[u]], scale); out += [nv, nf]; bl += b
    nv, nf = out[:2]; two = len(out) > 2; return dict(k=k, nv=nv, nf=nf, nv1=out[2] if two else 0, nf1=out[3] if two else nf, s=scale, r=round(r, 3), pal=PAL9 if por else [[1., 1., 1.]], mono=0 if por else 1, src=lib8.get(k, {}).get('src', '')), b''.join(x.astype(np.uint8).tobytes() for x in bl)
for k in new: m, b = shape(k); meta.append(m); blob += b
print('turned inside out before:', sum(FL), 'of', len(FL)); assert len(meta) <= 256, len(meta); json.dump(meta, open(O + 'lib.json', 'w'), separators=(',', ':')); open(O + 'lib.bin', 'wb').write(blob); print(len(meta), 'species', sum(m['nf'] for m in meta), 'tris', round(len(blob) / 1e6, 2), 'MB raw', round(len(gzip.compress(blob, 9)) / 1e6, 2), 'MB gz; without mesh', rest)
