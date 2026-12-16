# data/optimization-l2b

Results of the second set of L2 pages of the optimization deep dive (L2-3 forward sensitivity and adjoint, L2-4 Sobol indices, L2-7 shooting and collocation), standard library Python only.

- How: `python3 src/Python/figures/fig_optimization_l2b.py` (about 10 seconds). Code: src/Python/optimization/adjoint.py, sobol.py and shooting.py.
- Random numbers: only sobol.py uses them, as `random.Random(seed).random()` (seeds 140 and up). The sequence of random() for an integer seed is the part of Python that is documented as stable across versions; other parts of random (gauss, shuffle) can change with the version and are not used. The values were produced with Python 3.14.7; if a version changed the sequence, the Sobol rows would differ and tests/test_optimization_experiments_l2b.py would fail until the data and the pages are rebuilt.
- adj_*.csv: the 1R1C room of chapter 33 and the room of L3-4 with explicit Euler; the omc IDA numbers are read from data/optimization-om/sens_ida.csv.
- sobol_*.csv: the Ishigami function (exact indices from the closed form) and the 5 parameters of the chapter 36 room of L1-2.
- shoot_*.csv: the room of L3-4 solved three ways with the active set of data/optimization-l2/; the omc q is read from data/optimization-om/opt_room_q.csv.
