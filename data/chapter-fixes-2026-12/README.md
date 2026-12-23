# data/chapter-fixes-2026-12

Data for the fixes of the chapter texts after the audits of the exercises (S189).

- ci_omc_simulate_options.csv (chapter 08): the `simulationOptions` that OpenModelica 1.27.2 printed for the three models of the chapter in the `openmodelica` job of the CI run 48304977822 (main 4ef0ad1, 2026-12-09). The same run prints the differences of the chapter's table (SpringMass 1.19e-05, HeatCapacity 0.000358, the component versions 6.11e-16 and 0.000399). `src/Modelica/verify.mos` gives `simulate` only a stop time, so the method, the tolerance and the number of intervals are the omc defaults.
- provenance.json: how the file was made. Read from the CI log; no omc was run for it.
