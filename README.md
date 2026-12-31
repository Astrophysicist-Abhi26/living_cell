# The Living Cell

One closed human cell, shown two ways: a path-traced film (20 shots, 2 min 26 s with title and credits) and, underneath it, a live WebGL2 model of the same cell. Drag, tap or scroll to leave the film and look around the live model at the same moment. Scroll in far enough and every molecule turns into the atoms of its Protein Data Bank entry. About 115,000 free molecules follow a computed Brownian motion.

- **Website:** https://astrophysicist-abhi26.github.io/living_cell/
- **Film only, 1080p with captions:** [docs/film/the-living-cell-film-1080p.mp4](docs/film/the-living-cell-film-1080p.mp4)

## What is where

| Folder | Contents |
|---|---|
| `sim/` | The simulation: crowded proteins, motors, and the computed motion shown in the live model. Start with [sim/README.md](sim/README.md) |
| `docs/` | The website: one `index.html` with the live model inside, `atoms.json` with the atoms shown close up, `motion.json` with the computed motion, and the film shots |
| `src/` | Page source, the scripts that turn structures into the cell, and the packed data |
| `src/film/` | Recording, Blender rendering and film assembly |

## Rebuild the page

Needs Node 22.12 or newer and Python 3. The packed molecules and scene are in the repository, so nothing has to be downloaded.

```bash
cd src
npm ci
npm run build      # writes ../docs/index.html
```

Editing the JavaScript, shaders, template or captions only needs this. `node speedtest.mjs` tries the speed control (`speed.js`) on simulated computers.

## Rebuild the cell from the structures

Only needed when molecules or the layout change. Download the 126 Protein Data Bank files listed in `src/structures.txt` from [RCSB PDB](https://www.rcsb.org) into the paths given there, then:

```bash
pip install numpy scipy scikit-image gemmi fast-simplification numba matplotlib
cd src
python3 species.py && python3 packlib.py     # molecular surfaces -> lib.json, lib.bin
python3 layout.py                            # where everything goes -> plan.pkl (about 500 MB)
python3 skin.py && python3 scene.py          # membranes and every instance -> scene.bin, scene.json
python3 export_atoms.py && python3 atoms.py  # the atoms that can be seen from outside -> ../docs/atoms.json
npm run build
```

## Render the film

Needs a Linux machine with an NVIDIA GPU. The render scripts expect `~/living_cell`, with Blender 5.2 in `~/living_cell/blender`, and Pillow, imageio-ffmpeg and OpenEXR installed into `~/living_cell/py`. Paths to the disk that holds the film are written at the top of the shell scripts.

1. Record what moves: in `src`, bundle and run `film/rec.mjs DIR` (DIR holds `scene.json`, `scene.bin`, `lib.json`), then `film/cut.py` leaves out what the camera never sees. `film/poptest.py` looks for molecules that appear, vanish or jump in view.
2. Export atoms with `export_atoms.py`, then make the surfaces: `mesh.py` for every molecule, `mesh_big.py` for the few very large assemblies, `mesh_fine.py` for close-ups, where single atoms show.
3. Prepare the membranes with `prep.py`, `floorfix.py`, `cytfix.py` and `ves72.py`.
4. `fill7.py` adds molecules to the depth of the cell until it is closer to the crowding of a real one, pushes overlapping ones apart and keeps microtubules, centrioles and all moving machines in clear view. Its result is `film/fill.npz`. For the page, copy `scene.bin` and `scene.json` of the bare cell to `scene.base.bin` and `scene.base.json` and run `add_scene.py film/fill.npz`.
5. `film73.sh GEODIR SAMPLES SHOT...` renders the shots in 4K, `web73b.sh` makes the lighter copies for the page (all together below 220 MB, because one version of a claude.ai artifact holds 256 MB), `labels72.mjs` works out where the names go, and `onefilm72.py` joins the film with title, captions, names and credits.

The page rebuild was checked from this repository. The structure and rendering steps were not re-run from a fresh copy.

## Accuracy

- Most free proteins of the cytosol and the ER are there in the proportions counted in HeLa cells (Itzhak et al. 2016, eLife).
- Proteins are surfaces of PDB coordinates at true size. Close up, 1.1 million atoms are drawn at their measured places (all molecules except clathrin, whose entry has one point per amino acid). The cell itself is shrunk to 2.8 µm so that its molecules stay visible.
- Microtubules are a left-handed three-start lattice with a seam (3JAR). DNA is right-handed, coiled coils left-handed. Centriole triplets lean clockwise seen from the far end (Woglar et al. 2022).
- Kinesin heads bind as in 4HNA, swing 16 nm and advance the load 8 nm per step. Dynein walks the other way, towards the centrosome.
- Coated pit: flat membrane, 16 nm shoulder, 58 nm bulb. The dynamin collar is one right-handed turn (6DLU). Transferrin sits on its receptor (3S9L aligned on 1CX8).

**Simplified:** proteins fill about a tenth of the space, roughly half as much as in a real cell; threads without a structure are tubes, and close up beads placed by a recipe; dynactin is a short actin-like rod; clathrin cages reuse one leg pattern (1XI4).

## Credits

- Structures: [RCSB Protein Data Bank](https://www.rcsb.org). The page's About panel lists the entries and references.
- The visual style takes its inspiration from iJEP Studio's [Inside a Living Cell: A 5‑Minute Tour](https://youtu.be/Hf89mjJsbDY) and from *Cellular Landscape* by Evan Ingersoll and Gaël McGill (2015). The layout, code and renders here are separate work, not affiliated with either.
- Libraries: three.js, fflate and N8AO. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Licence

The code is under the [MIT licence](LICENSE). The licence does not cover the film or rendered images.
