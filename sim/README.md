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

Not in the model yet: water flow between proteins, attraction and binding, ribosomes, membranes, filaments, real shapes.
Protein complexes are treated as single chains. Low-crowding tests were repeated with more statistics and pooled.
Model choices: compact radius 0.066 M^(1/3) nm; hydrodynamic radius 1.25 times that; water at 22 C, 0.954 mPa s.

Written with Claude (Anthropic); every equation must be checked by the authors.
