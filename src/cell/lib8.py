# lib8.py — the species list of version 8: the page's library, the version-6 additions, the abundant HeLa proteins and the five cut pores
import json, numpy as np, os
L = json.load(open('../v5/lib.json')); L = [dict(m) for m in L]; have = {m['k'] for m in L}; n6 = json.load(open('../v6/new.json')); n8 = json.load(open('new8.json'))
def r_of(p): X = np.load(p)['X'] * .004; return float(np.linalg.norm(X, axis=1).max()) + .17
for k, v in n6.items():
    if k not in have: L.append(dict(k=k, nv=0, nf=0, r=round(r_of(f'../v6/atoms/{k}.npz'), 3), mono=1, src=v[0]))
for k, v in n8.items(): L.append(dict(k=k, nv=0, nf=0, r=v['r'], mono=1, src=v['src'] if v['src'] != 'AF' else 'AF-' + v['acc'], gene=v['gene'], kda=v['kda']))
for i in range(5): L.append(dict(k=f'npc{i}', nv=0, nf=0, r=80., mono=0, src='7R5J'))
# ORDER: old library, cut pores, version-6 additions, then HeLa proteins by number in the cell
old = [m for m in L if m['k'] in have]; por = [m for m in L if m['k'].startswith('npc') and m['k'] != 'npc']; v6_ = [m for m in L if m['k'] in n6 and m['k'] not in have]; hp = sorted([m for m in L if m['k'].startswith('h_')], key=lambda m: -n8[m['k']]['ppm'] / n8[m['k']]['kda']); L = old + por + v6_ + hp
assert len(L) <= 65535; json.dump(L, open('lib8.json', 'w')); print(len(L), 'species')
