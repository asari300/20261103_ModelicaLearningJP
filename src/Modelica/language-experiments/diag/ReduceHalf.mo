within ;
model ReduceHalf
  "Shrinking, step 1: the heater and its controller are removed; the same balance error remains (language diag, L1-5)"
  parameter Real CA = 2e5 "Heat capacity of room A (J/K)";
  parameter Real CW = 3e5 "Heat capacity of the wall (J/K)";
  parameter Real GAW = 60 "Conductance room A - wall (W/K)";
  parameter Real GWB = 40 "Conductance wall - room B (W/K)";
  parameter Real GAo = 20 "Conductance room A - outside (W/K)";
  Real TA(start = 10, fixed = true) "Temperature of room A (degC)";
  Real TB(start = 10, fixed = true) "Temperature of room B (degC)";
  Real TW(start = 10, fixed = true) "Temperature of the wall (degC)";
equation
  CA * der(TA) = GAW * (TW - TA) + GAo * (0 - TA);
  CW * der(TW) = GAW * (TA - TW) + GWB * (TB - TW);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end ReduceHalf;
