import json, gzip, base64, subprocess
z = lambda p: base64.b64encode(gzip.compress(open(p, 'rb').read(), 9)).decode()
r = subprocess.run(['node_modules/.bin/esbuild', 'app.js', '--bundle', '--minify', '--format=iife', '--target=es2020', '--outfile=app.bundle.js', '--log-level=warning'], capture_output=True, text=True)
if r.returncode: print(r.stderr[:3000]); raise SystemExit(1)
js = open('app.bundle.js').read(); meta = json.load(open('scene.json')); lib = json.load(open('lib.json')); about = open('about.html').read()
n = meta['man']['mI'][1][0] + meta['man']['xI'][1][0]; tn = meta['man']['tA'][1][0]
for k, v in {'N_MOL': f'{n:,}', 'N_TUBE': f'{tn:,}', 'N_SPEC': str(sum(1 for m in lib if m['src'])), 'N_PDB': str(len({m['src'] for m in lib if m['src'] and not m['src'].startswith('AF-')})), 'N_AF': str(len({m['src'] for m in lib if m['src'].startswith('AF-')})), 'N_PORE': str(len(meta['live']['pores'])), 'N_ATP': str(len(meta['live']['atp']))}.items(): about = about.replace('{{' + k + '}}', v)
import re, collections
org = json.load(open('organisms.json')); used = {m['src'] for m in lib if m['src'] and not m['src'].startswith('AF-')}; cnt = collections.Counter(v for k, v in org.items() if k in used and 'and' not in v); src = open('content.js').read(); spec = dict(re.findall(r"(\w+): \['([^']+)', '", src[src.index('export const SPEC'):src.index('export const INFO')]))
s8 = json.loads(open('spec8.js').read().split('SPEC8 = ')[1].rstrip().rstrip(';')); spec.update({k: v[0] for k, v in s8.items()}); miss = [m['k'] for m in lib if m['src'] and m['k'] not in spec]; print('species without a name:', miss)
about = about.replace('{{N_HUM}}', str(len(used - set(org)))).replace('{{ORGS}}', ', '.join(f'{k} ({v})' for k, v in cnt.most_common()) + ' and one mixed from rat, mouse and human')
seen = {}
for m in lib:
    if m['src']: seen.setdefault(m['src'], spec.get(m['k'], m['k']))
about = about.replace('{{LIST}}', ', '.join((f'{n} <a href="https://alphafold.ebi.ac.uk/entry/{i[3:]}" target="_blank" rel="noopener">{i}</a>' if i.startswith('AF-') else f'{n} <a href="https://www.rcsb.org/structure/{i}" target="_blank" rel="noopener">{i}</a>') for i, n in sorted(seen.items(), key=lambda t: t[1].lower())))
out = open('template.html').read().replace('{{ABOUT}}', about).replace('{{LMETA}}', json.dumps(lib, separators=(',', ':'))).replace('{{LDATA}}', z('lib.bin')).replace('{{META}}', json.dumps(meta, separators=(',', ':')).replace('</', '<\\/')).replace('{{DATA}}', z('scene.bin')).replace('{{JS}}', js.replace('</script', '<\\/script'))
open('cell.html', 'w').write(out); print('cell.html', round(len(out) / 1e6, 2), 'MB; js', round(len(js) / 1e3), 'kB;', n, 'molecules', tn, 'segments')
