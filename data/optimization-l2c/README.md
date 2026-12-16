# data/optimization-l2c

Results of the third set of L2 pages of the optimization deep dive (L2-5 Bayesian estimation, L2-6 Gaussian processes and Bayesian optimization, L2-8 NSGA-II), standard library Python only.

- How: `python3 src/Python/figures/fig_optimization_l2c.py` (about 25 seconds). Code: src/Python/optimization/bayes.py, gpbo.py, nsga2.py and mpcday.py.
- Random numbers: `random.Random(seed).random()` only (seeds 142 and up; the Metropolis normals are Box-Muller from two such numbers). The sequence of random() for an integer seed is the part of Python that is documented as stable across versions. The one exception is differential_evolution of L1-6 (gpbo.py, the DE rows of bo_room.csv, bo_rastrigin.csv and bo_dim.csv), which uses `sample` and `randrange`; their sequences can change with the Python version. The values were produced with Python 3.14.7; if a version changed a sequence, the affected rows would differ and tests/test_optimization_experiments_l2c.py would fail until the data and the pages are rebuilt.
- The chains and the Bayesian-optimization runs also depend on exp, log, erf and sqrt of the platform to the last bit; a different libm can in principle flip one accept/reject decision. The tests check properties, and the CSV files keep 2 to 4 digits.
- bayes_*.csv: the 1R1C room of chapter 33 (L1-3 data, seed 33): a linear Gaussian posterior, random walk Metropolis on (ln G, ln C) for the first 3600 s (7 points), the (Q, G, C) fit with an exactly flat direction, and credible intervals over 60 noise realisations.
- gp_*.csv and bo_*.csv: the room of chapter 36 with the one-step MPC (mpcday.py equals hvac_capstone.simulate and horizon.run_gradient to rounding), J = 30 E + 3 S2; Rastrigin of L1-6; Rosenbrock; 16 seeds.
- claims.json: the strings that the three pages must contain (CLAIMS of this module); tests/test_optimization_experiments_l2c.py reads it, build_figures.py --check keeps it equal to a fresh build.
- nsga_*.csv: cost and deviation of the same room with the MPC weight for the day and for the night; the reference front is a 121 x 121 grid; L1-7 designs are read from data/optimization/pareto_designs.csv.
