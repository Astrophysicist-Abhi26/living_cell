# The Living Cell

One real human cell, from its outer surface down to single molecules. The cell is a HeLa cell that was scanned with an electron microscope (OpenOrganelle, dataset `jrc_hela-2`). Every membrane follows the scan, and the space between is filled with the proteins measured in HeLa cells, at their measured density and in their measured shapes.

- **Live cell:** https://astrophysicist-abhi26.github.io/living_cell/ (needs a browser with WebGL 2). Drag to turn, scroll to zoom, click anything to name it. The slider under "Layers" blends in the original microscope picture.
- **4K film:** a path-traced film of the same cell, rendered in Blender. Its shots play inside the page.

## Data

| What | Source | Licence |
|---|---|---|
| The cell: outline, membranes, organelles | [OpenOrganelle jrc_hela-2](https://openorganelle.janelia.org/datasets/jrc_hela-2); [Xu et al. 2021](https://doi.org/10.1038/s41586-021-03992-4), [Heinrich et al. 2021](https://doi.org/10.1038/s41586-021-03977-3) | CC BY 4.0 |
| Which proteins, how many, in which compartment | [Itzhak et al. 2016](https://doi.org/10.7554/eLife.16950) | CC BY 4.0 |
| Shapes of the proteins | [RCSB Protein Data Bank](https://www.rcsb.org) | CC0 |
| Shapes where no good entry exists | [AlphaFold Database](https://alphafold.ebi.ac.uk) | CC BY 4.0 |

`docs/scan.webp` is one oblique section through the scan, with its long seams evened out.

## What is where

| Folder | Contents |
|---|---|
| `docs/` | The website |
| `src/` | Page source and packed data |
| `src/cell/` | From the scan's labels to the scene: membranes, pores, vesicles, microtubules, chromatin, protein mix, and the recorder of the machines |
| `src/film8/` | Packing and motion of the crowd on the GPU, geometry for Blender, rendering, film assembly |
| `src/web/` | Lighter meshes and the scene for the page |
| `src/older/` | Generator and film scripts of the first, invented cell (versions 5 to 7) |

## Rebuild the page

Needs Node 22.12 or newer and Python 3.

```bash
cd src
npm ci
npm run build      # writes ../docs/index.html
```

## Rebuild the cell and the film

These scripts were written for one Linux workstation with an NVIDIA GPU. They expect their own folder `~/living_cell`, Blender 5.2, PyTorch with CUDA, and a disk for the scan's labels (7 GB). Paths are at the top of each script. They were not re-run from a fresh copy.

1. `cell/geo.py`, `mem.py`, `scene8.py`, `paths8.py`, `out8.py`, then `node rec8.bundle.mjs rec` (all in `cell/build_all.sh`).
2. `film8/crowd8.py` packs 1.8 million proteins; `geo8.py`, `prep8.py`, `relief8.py` make the geometry; `fixmix.py` exchanges a few complexes that the protein table puts in the wrong place; `bd8.py` lets the crowd drift.
3. `film8/face8.py`, `pts8.py`, `cell8.py`, `cell9.py` make the rest of the cell; `match8.py` matches its colours.
4. `film8/film4k.sh 40 SHOT...` renders; `onefilm8.py` joins the shots with captions, names and credits.
5. `web/webdata8.py`, `webbig8.py`, `skin8.py`, `ctx8.py`, then `packweb8.py` and `web8.py` make the data of the page.

## Measured, and placed by rule

Measured: the outline of the cell, the place and shape of the membranes, nuclear pores, microtubules, centrioles and many ribosomes, the protein mix of each compartment, and its density.

Placed by rule: where each single protein sits, which vesicle carries which coat, the course of the DNA. The long microtubule was moved by up to 55 nm in depth so that it lies in the plane of the cut. 190 ribosomes were added to the 108 found on the endoplasmic reticulum. Threads without a structure are tubes. Motors run about a hundred times slower than in life, and molecules drift far more slowly than real diffusion.

## Credits

The look takes its inspiration from two works, and shares nothing with their files: iJEP Studio's [Inside a Living Cell: A 5-Minute Tour](https://youtu.be/Hf89mjJsbDY), and *Cellular Landscape Cross-Section Through a Eukaryotic Cell* by Evan Ingersoll and Gaël McGill (Digizyme, for Cell Signaling Technology). This project is not affiliated with them.

Libraries: three.js, fflate and N8AO. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Licence

The code is under the [MIT licence](LICENSE). The licence does not cover the film or rendered images. The data keep the licences listed above.
