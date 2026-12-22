# data/unknowns-2026-12

Calculations and local omc runs that settled open items ("not confirmed", "not checked") of the deep dives and the appendix (S172).

- omc: OpenModelica 1.27.2, MSL 4.1.0, run on 2026-12-23 on the local machine (not CI). `python3 src/Modelica/unknowns-2026-12/refresh_unknowns_2026_12.py` writes gbode_methods.csv, ipopt_relax.csv, np_refine.csv and omc_libs.csv; build and result files live in a temporary folder. Wall times are not stored.
- de_resample.csv (L3-15): own differential evolution (rand/1/bin, 20 members, F 0.5, CR 0.9) with the clip of globalopt.py and a variant that draws an out-of-range component again, seeds 129 + k.
- lhs_quantile.csv (L1-8): root mean square error of the mean, standard deviation and the 5, 50 and 95 percent quantiles of the chapter 33 gain, random against Latin hypercube, 500 repeats.
- ros2_check.csv (L2-11): the constants of ROS2RodasTableau (OrdinaryDiffEq.jl, commit 325eb20e) run as they are against stiff_rri.ros2_step, order and stability checks.
- gbode_methods.csv (L2-8, L2-11): `-s=gbode -gbm=<name>` on RC and Stiff2, and three names that omc rejects.
- ipopt_relax.csv (L2-2, L2-7): RoomOCP with an ipopt.opt in the working directory of the executable (bound_relax_factor 0, default, 1e-6).
- nominal_atol.csv (L3-5): the absolute tolerance that dassl prints for T of ThermalPlant (tolerance times nominal; nominal is 1).
- np_refine.csv (L3-4): optimizerNP 1 and 3 with more intervals. omc_libs.csv: SUNDIALS and related libraries that the installed omc ships.
- Python code: src/Python/optimization/unknowns_opt.py, src/Python/solvers/unknowns_solvers.py; this module imports no omc.
