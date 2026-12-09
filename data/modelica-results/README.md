# data/modelica-results

Results of the course's own Modelica models (src/Modelica/ModelicaLearningJP/package.mo), run on the local machine.

- OpenModelica: OpenModelica 1.27.2; Modelica Standard Library 4.1.0; run on 2026-12-09 (local, not CI).
- How the CSVs are made: `python3 src/Modelica/refresh_modelica_results.py` from the repository root. It runs `checkModel` and `simulate` (500 intervals, csv) for the 8 models with the same stop times as src/Modelica/verify.mos, applies the CI check src/Modelica/verify_results.check, and writes one CSV per model (time and the plotted columns, strings as omc wrote them), counts.csv and provenance.json.
- The figures are drawn from these committed CSVs by src/Python/figures/fig_modelica_results.py, which does not call omc and so runs in CI core. `python3 scripts/build_figures.py --check` compares them byte for byte.
- comparison.csv lists every value that is compared with the CI openmodelica job record. build() stops with an error when one of them differs, so a value that disagrees is not published.
- Not run here: the FMU exports of verify.mos (ThermalPlant, CVODE).
