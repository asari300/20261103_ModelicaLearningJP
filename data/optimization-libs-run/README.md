# data/optimization-libs-run

Results of running SciPy, SALib, Optuna, pydoe, pymoo and scikit-optimize on the problems of the optimization deep dive, next to the own standard-library implementations (L3-6, L3-15).

- Run on 2026-12-17 on the local machine (not CI), Python 3.14.7, numpy 2.5.5; versions: scipy 1.18.1, SALib 1.6.0, optuna 5.1.0, pydoe 1.8.0, pymoo 0.6.2, scikit-optimize 0.10.2.
- How: `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 <venv>/bin/python src/Modelica/optimization-experiments/refresh_optimization_libs.py` in a throw-away venv outside the repository, built from requirements-optlibs.txt with `--only-binary=:all: --require-hashes` (45 wheels, 46 s, 14 to 559 MB). The venv was deleted afterwards. Nothing here is imported by a test or by CI.
- One thread (OMP/OpenBLAS/MKL = 1, workers=1), no database (Optuna in memory), one experiment at a time; before each one the script waits for idle CPU of 40 percent and 2000 MB available.
- Seeds: the own runs use the seeds of the earlier pages (33 + k, 129 + k, 140 + r, 142 + k); the libraries get the same integers, but their random-number generators differ, so a match of the numbers is statistical, not exact.
- ident_runs.csv, nm_path.csv, ident_noise.csv: room of chapter 33 (L1-3 to L1-5). global_*.csv: Rastrigin (L1-6). sobol_*.csv, morris_*.csv: Ishigami and the room of L1-2 (L2-4). budget_*.csv: L2-6. nsga_hv.csv: L2-8. lhs_designs.csv: L1-1. defaults_check.csv: what L3-6 said against what the installed versions do.
- install.csv: installed size of every distribution of the venv (from the files of its RECORD).
- provenance.json also keeps the minimum available memory and the run time of each experiment of the last run; those change from run to run.
- The figure and the table rows of the pages come from src/Python/figures/fig_optimization_libs.py, which imports none of the libraries.
