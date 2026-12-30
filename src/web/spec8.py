# spec8.py — the cards of the HeLa proteins: name, copies per cell (all forms of one gene added up), source of the shape
import csv, json, re, collections, sys
S = open(sys.argv[2]).read(); D = json.loads(S[S.index('{'):S.rindex('}') + 1]); rows = list(csv.DictReader(open(sys.argv[1]))); n = collections.Counter(); best = {}
for r in rows:
    k = r['key']; c = float(r['Estimated Copy number per cell'] or 0)
    if k in D:
        n[k] += c
        if c > best.get(k, (0,))[0]: best[k] = (c, r['Lead Gene name'], r['Lead Protein name'])
def tidy(t):
    while True:
        u = re.sub(r'\s+\([^()]*\)', '', t)
        if u == t: break
        t = u
    t = t.replace(', muscle-specific form', ''); return re.sub(r'\s{2,}', ' ', t).strip(' ,')
def num(x):
    if x >= 9.95e6: return f'{x/1e6:.0f} million'
    if x >= 1e6: return f'{x/1e6:.1f} million'
    return f'{round(x, -3 if x >= 1e5 else -2):,.0f}'
out = {}
for k, v in D.items():
    c, g, t = best[k]; out[k] = [f'{tidy(t)} ({g})', f'One of the proteins measured in HeLa cells: about {num(n[k])} copies in every cell.', v[2]]
    if '-v' in sys.argv and v[1] != out[k][1]: print(k, '|', v[1][45:80], '->', out[k][1][45:80], '|', out[k][0])
open(sys.argv[2], 'w').write('// spec8.js — names and measured numbers of the HeLa proteins (Itzhak et al. 2016)\nexport const SPEC8 = ' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n')
