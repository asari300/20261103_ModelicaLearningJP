# data/optimization-tools

State of the repositories of OpenModelica-side optimization tools, BOPTEST and GenOpt, and what the local omc 1.27.2 packages contain (L3-5, L3-8).

- Confirmed on 2026-12-17 (local run, OpenModelica 1.27.2); the dates move on, so rerun the script to refresh.
- How: `python3 src/Modelica/optimization-experiments/refresh_optimization_tools.py`. Source: GitHub REST API (repos/<owner>/<repo>, releases/latest, contents/testcases), read only, via gh api.
- repos.csv: archived flag, default branch, created and last-push dates, the license identifier GitHub reports (NOASSERTION means GitHub could not match the license file to an SPDX identifier, not that there is none), and the latest GitHub release.
- omc_distribution.csv: whether files exist in the apt packages of omc 1.27.2 (nothing is executed, nothing is installed).
- boptest_testcases.csv: the directory names under testcases/ of ibpsa/project1-boptest.
- No tool was installed or run. The page tables come from src/Python/figures/fig_optimization_tools.py, which calls neither GitHub nor omc.
