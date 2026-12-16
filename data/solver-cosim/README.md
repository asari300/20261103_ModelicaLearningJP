# data/solver-cosim

Results of src/Python/solvers/cosim.py for the solver deep dive (L3-7, S139): a two-part thermal system (the system of chapter 25) cut into two subsystems with one state each,
coupled by Jacobi and Gauss-Seidel masters with held and linear inputs, by an iterated (implicit) master, and by a step-doubling variable step.

- Standard-library Python written for this deep dive.  It is not an FMU, not FMPy, not preCICE and not OMSimulator; rollback is a copy of two floats here.
- Everything is deterministic, so the files are rebuilt by `python3 scripts/build_figures.py` and compared byte for byte by `--check`.
- L3-8 reads data/recorded-convergence/ (a CI record of an OpenFOAM case) and does not write anything here.
