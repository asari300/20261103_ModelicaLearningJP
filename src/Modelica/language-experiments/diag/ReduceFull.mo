within ;
model ReduceFull
  "The model to shrink: two rooms, a wall, a proportional heater in room A; the balance of room B is missing (language diag, L1-5)"
  parameter Real CA = 2e5 "Heat capacity of room A (J/K)";
  parameter Real CB = 1.5e5 "Heat capacity of room B (J/K)";
  parameter Real CW = 3e5 "Heat capacity of the wall (J/K)";
  parameter Real GAW = 60 "Conductance room A - wall (W/K)";
  parameter Real GWB = 40 "Conductance wall - room B (W/K)";
  parameter Real GAo = 20 "Conductance room A - outside (W/K)";
  parameter Real GWo = 40 "Conductance wall - outside (W/K)";
  parameter Real GBo = 25 "Conductance room B - outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Tset = 20 "Set point of room A (degC)";
  parameter Real Kp = 500 "Gain of the heater controller (W/K)";
  Real TA(start = 10, fixed = true) "Temperature of room A (degC)";
  Real TB(start = 10, fixed = true) "Temperature of room B (degC)";
  Real TW(start = 10, fixed = true) "Temperature of the wall (degC)";
  Real QA "Heater power in room A (W)";
equation
  QA = Kp * (Tset - TA);
  CA * der(TA) = QA + GAW * (TW - TA) + GAo * (Tout - TA);
  CW * der(TW) = GAW * (TA - TW) + GWB * (TB - TW) + GWo * (Tout - TW);
  // the balance of room B is missing: CB * der(TB) = GWB * (TW - TB) + GBo * (Tout - TB);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end ReduceFull;
