# data/optimization-mh-scaling

Does the rule of thumb for a random walk Metropolis proposal (width 2.38 / sqrt(d), acceptance rate 0.234) hold in low dimensions? L2-5 of the optimization deep dive.

- How: `python3 src/Python/figures/fig_optimization_mh.py` (about 30 seconds, standard library only). Code: src/Python/figures/fig_optimization_mh.py, which uses Normals from src/Python/optimization/bayes.py.
- Target N(0, I_d), d = 1, 2, 5, 10, 20; proposal x + s z, s = l / sqrt(d), l = 0.5 to 4.0 in steps of 0.25 and l = 2.38; 20000 steps after 1000 burn-in steps; seeds 158 to 162 (`random.Random(seed).random()` only).
- Efficiency: the expected squared jump distance (ESJD), estimated by summing alpha |s z|^2 over the steps (alpha = min(1, p(x') / p(x))); a rejected move is a jump of 0.
- efficiency_grid.csv: the mean over the seeds (and the minimum and maximum over the seeds) for every d and l. optimum.csv: the maximum of the mean ESJD (grid and parabola), the acceptance rate there, the range over the five seeds, and the values at l = 2.38.
- claims.json: the strings the page must contain (CLAIMS of the module); tests/test_optimization_mh_scaling.py reads it, build_figures.py --check keeps it equal to a fresh build.
