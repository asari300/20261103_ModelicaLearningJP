# data/chapter-fixes-2026-12

Data for the fixes of the chapter texts after the audits of the exercises (S189).

- ci_omc_simulate_options.csv (chapter 08): the `simulationOptions` that OpenModelica 1.27.2 printed for the three models of the chapter in the `openmodelica` job of the CI run 48304977822 (main 4ef0ad1, 2026-12-09). The same run prints the differences of the chapter's table (SpringMass 1.19e-05, HeatCapacity 0.000358, the component versions 6.11e-16 and 0.000399). `src/Modelica/verify.mos` gives `simulate` only a stop time, so the method, the tolerance and the number of intervals are the omc defaults.
- ci_rust_job_tests.csv (chapter 23): the `test result` lines of `cargo test` in the `rust` job of the CI run 51244138043 (main 0e1cb67, 2026-12-23), for `src/Rust/fmi-feedthrough`. The first three rows are the step without `--ignored` (2 + 4 + 1 passed, 1 ignored). The last row is the step with `REFERENCE_FMU_DIR` and `-- --ignored` (the real reference FMU, 1 passed). `tests/fmi_shutdown.rs` (4 tests) runs in CI.
- provenance.json: how the files were made. Read from the CI logs; no omc and no cargo were run for them.
