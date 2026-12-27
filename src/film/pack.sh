#!/bin/bash
# pack.sh — after skin.py, scene.py and rec.mjs: packs what the render machine needs into film/data.tgz (data/ and clips/)
cd "$(dirname "$0")/.." && python3 -c "
import json; j=json.load(open('scene.json')); json.dump({k:j[k] for k in ('live','kinds','pal','prof','nc','rn','dne','cen','dau')}, open('film/live.json','w'))" || exit 1
tar czf film/data.tgz --transform 's,^film_,data/film_,' --transform 's,^live\.json$,data/live.json,' film_scene.npz film_tubes.npz film_mem.npz film_body.npz film_floor.npz film_skin.npz -C film live.json clips && ls -la film/data.tgz
