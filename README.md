# The Living Cell

One closed human cell, shown two ways: a path-traced film (20 shots, 2 min 16 s) and, underneath it, a live WebGL2 model of the same cell. Drag, tap or scroll to leave the film and look around the live model at the same moment.

- **Website:** https://astrophysicist-abhi26.github.io/living_cell/ (works once GitHub Pages is switched on: Settings → Pages → Deploy from a branch → `main`, folder `/docs`)
- **Film only, 1080p with captions:** [docs/film/the-living-cell-film-1080p.mp4](docs/film/the-living-cell-film-1080p.mp4)

## What is where

| Folder | Contents |
|---|---|
| `docs/` | The website: one `index.html` with the live model inside, plus the film shots |
| `src/` | Page source, the scripts that turn structures into the cell, and the packed data |
| `src/film/` | Recording, Blender rendering and film assembly |

## Rebuild the page

Needs Node 22.12 or newer and Python 3. The packed molecules and scene are in the repository, so nothing has to be downloaded.

```bash
cd src
npm ci
npm run build      # writes ../docs/index.html
```

Editing the JavaScript, shaders, template or captions only needs this.

## Rebuild the cell from the structures

Only needed when molecules or the layout change. Download the 126 Protein Data Bank files listed in `src/structures.txt` from [RCSB PDB](https://www.rcsb.org) into the paths given there, then:

```bash
pip install numpy scipy scikit-image gemmi fast-simplification numba matplotlib
cd src
python3 species.py && python3 packlib.py     # molecular surfaces -> lib.json, lib.bin
python3 layout.py                            # where everything goes -> plan.pkl (about 500 MB)
python3 skin.py && python3 scene.py          # membranes and every instance -> scene.bin, scene.json
npm run build
```

## Render the film

Needs a Linux machine with an NVIDIA GPU. The render scripts expect to live in `~/living_cell`, with Blender 5.2 in `~/living_cell/blender` and Pillow, imageio-ffmpeg and OpenEXR installed into `~/living_cell/py`.

1. In `src`, record what moves: `node film/rec.mjs . SHOT...` (no shot names records all of them). Then `bash film/pack.sh`.
2. Copy `src/film/*` to `~/living_cell` and unpack `data.tgz` there.
3. Export atoms with `python3 export_atoms.py` (in `src`, writes `/tmp/atoms`), copy them to `~/living_cell/atoms`, move `atpm.npz` in with them, and run `mesh.py`. The few very large assemblies use `mesh_big.py KEY SIGMA SPACING DENSITY`; the values used for them were not saved.
4. In `~/living_cell`: `python prep.py`, then `GEO=data/geo2 python prep.py`, then `python floorfix.py --go` and `python cytfix.py --go`.
5. `./night.sh` renders the shots. Run `GEO=data/geo2 ./night.sh open whole surface mito endo` first, as these use the seamless outer surface.
6. `./web.sh` makes the web copies; `python onefilm.py` joins the shots with their captions.

The page rebuild and the recording step were checked from a fresh copy of this repository. The structure and rendering steps were not re-run from a fresh copy.

## Accuracy

- Proteins are surfaces of PDB coordinates at true size. The cell itself is shrunk to 2.8 µm so that its molecules stay visible.
- Microtubules are a left-handed three-start lattice with a seam (3JAR). DNA is right-handed, coiled coils left-handed. Centriole triplets lean clockwise seen from the far end (Woglar et al. 2022).
- Kinesin heads bind as in 4HNA, swing 16 nm and advance the load 8 nm per step. Dynein walks the other way, towards the centrosome.
- Coated pit: flat membrane, 16 nm shoulder, 58 nm bulb. The dynamin collar is one right-handed turn (6DLU). Transferrin sits on its receptor (3S9L aligned on 1CX8).

**Simplified:** about a tenth of the real protein density; threads without a structure are tubes; dynactin is a short actin-like rod; clathrin cages reuse one leg pattern (1XI4).

## Credits

- Structures: [RCSB Protein Data Bank](https://www.rcsb.org). The page's About panel lists the entries and references.
- The visual style takes its inspiration from iJEP Studio's [Inside a Living Cell: A 5‑Minute Tour](https://youtu.be/Hf89mjJsbDY). The layout, code and renders here are separate work, not affiliated with them.
- Libraries: three.js, fflate and N8AO. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Licence

The code is under the [MIT licence](LICENSE). The licence does not cover the film or rendered images.
