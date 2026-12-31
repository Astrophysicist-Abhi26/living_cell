# The Living Cell: simulation

The simulation is the main work. The 4K film and the interactive cell show it and give it its look.

## Step 1: how crowding slows proteins (31 Dec 2026)

Proteins are hard spheres making random thermal moves; a move that would overlap is refused (Cichocki-Hinsen scheme).
Sizes come from HeLa masses and copy numbers (Itzhak et al. 2016, 10.7554/eLife.16950, CC BY 4.0).

| Share of volume filled | D/D0, our engine (standard error) | Brady formula | Published simulations, fit (arXiv 1501.02696, Eq. 47) | Limit |
|---|---|---|---|---|
| 0.05 | 0.895 (0.009) | 0.898 | 0.903 | 0.02 |
| 0.10 | 0.799 (0.008) | 0.793 | 0.811 | 0.04 |
| 0.20 | 0.648 (0.010) | 0.587 | 0.635 | 0.04 |
| 0.30 | 0.443 (0.011) | 0.402 | 0.462 | 0.04 |

Verdicts against `criteria.json`, written before any run:
- T1 pass (0.9989 paired; 0.990 unpaired). The very first, shorter run gave 0.964 +/- 0.014 and missed the limit.
- T2 pass.
- T3 FAIL as written: at 0.20 and 0.30 the result differs from Brady's approximate formula by more than 0.04.
  Against the fit to published simulations all four are within the limits. That reference was chosen after the
  failure was seen, so it must be confirmed by a run of the same case in an established code (ReaDDy).
- T4 FAIL as written: halving the step from 0.05 to 0.025 changes D/D0 at 0.20 by 0.063. Values above are therefore
  extrapolated linearly to zero step. The next halving (0.0125) changes it by 0.023 +/- 0.014.
- C1 FAIL, as expected: GFP-sized proteins (20-40 kDa) at 0.30 give 44 +/- 2 um2/s; measured GFP is 15-25.
  Crowding by hard spheres alone does not explain the slowdown.

## Step 1, repeated with finer steps and in a second program (1 Jan 2027)

| Share of volume filled | Our engine | ReaDDy 2 | Published simulations (fit) |
|---|---|---|---|
| 0.05 | 0.905 (0.005) | | 0.903 |
| 0.10 | 0.803 (0.008) | 0.821 (0.002) | 0.811 |
| 0.20 | 0.638 (0.006) | 0.641 (0.006) | 0.635 |
| 0.30 | 0.474 (0.005) | 0.482 (0.005) | 0.462 |

Verdicts (`criteria2.json`): R1 pass, R2 pass. The two limits that step 1 missed stay on record above.

## Step 2: ribosomes, filaments, membranes

Amounts come from HeLa protein counts only (`step2_composition.json`): free proteins 10 % of the cytosol as compact
bodies or 20 % with their hydrodynamic radius, ribosomes 5.6 %, actin and microtubules 0.7 %.

Speed of one GFP relative to pure water, proteins with hydrodynamic radius (variant B):
proteins 0.69, with ribosomes 0.64, with filaments 0.64, with the drag of the water 0.34. Measured: 0.31 +/- 0.03 (Pack et al. 2006).

- **C2 FAIL as written** (limit 0.06, mean over chains of 1 to 5 GFPs): variant A 0.20, variant B 0.08.
  One GFP agrees; longer chains come out too slow (0.17 against 0.28 for five). They are treated as balls, in life they are threads of balls.
  GFP values are read off a smooth curve through all proteins, chosen after seeing that the 60 tracers per case were too few;
  the tracers themselves give 0.19 and 0.07, the same verdict.
- The drag of the water is a published formula for equal balls multiplied in, not simulated.
- Mitochondria, ER and other organelles lengthen long trips by a further factor of about 0.83 (+/- 0.05), not included above.
  O1 pass: balls at 20 % give 0.913, Maxwell's formula 0.909.
- That crowding alone is not enough and that water drag matters was shown for bacteria by Ando & Skolnick 2010 (10.1073/pnas.1011354107);
  a 2025 preprint treats mammalian cells (10.1101/2025.07.28.667145). This result is a check of our model, not a discovery.

## Step 3: motors

Kinesin numbers from Klumpp & Lipowsky 2005 (1 um/s, unbinding 1/s, binding 5/s); 1,202 radial microtubules, from HeLa tubulin.

- M1 pass (run 1.003 um against 1), M2 pass (teams of 2 to 4 within 1.5 % of the exact formula), M3 pass (diffusion within 0.8 % of the exact time).
- With the published viscosity for inert probes, motors begin to win at about 50 nm; at 300 nm one kinesin takes 6 s where diffusion takes 38 s.
- **C3 not passed:** it asked for diffusion to win at 36 nm. With probe viscosity it is a tie (2.9 s each). With the diffusion measured for
  36 nm vesicles in HeLa (PMC10587482), a single kinesin would already be twice as fast (14 s against 29 s), yet real vesicles of that size
  move almost only by diffusion. In this model they would gain from motors, so something else must keep motors off them. At 300 nm and above it passes.

## Step 4: computed motion in the interactive cell

`cell_motion.py` moves 115,877 free molecules of the cell with their real shapes, colliding with one another, threads and walls, for 0.31 us
on the GPU. `pack_motion.py` puts 24 pictures 10 ns apart into `docs/motion.json`. The page plays them about 80 million times slowed, to and fro.
- Its simpler contact rule was tested with equal balls: 0.615 (step 0.5 ns, as used) and 0.571 (half the step) at 0.20, published 0.635;
  0.503 and 0.452 at 0.30, published 0.462. So it is good to about 10 %.
- `vanish_test.js`: 720 views, more than 110,000 checks, no molecule missing.
- Tumbling on the page is drawn, not computed. Water drag is left out.

## Files
`engine.py` and `bd.c` engine; `step1.py`, `make_input.py`, `jobs2.sh`, `collect2.py` protein runs; `readdy_check.py` second program;
`organelles.py`; `motors.py`, `run_motors.py`; `cell_motion.py`, `pack_motion.py`; `criteria*.json` limits written before the runs.

Still missing: real shapes in the crowding runs, simulated water flow, attraction and binding, protein complexes, dynein, cargo that hinders its own path.

Written with Claude (Anthropic); every equation must be checked by the authors.
