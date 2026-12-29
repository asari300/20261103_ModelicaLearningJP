within ;
model Grow3
  "Step 3 of building a model up: room B is added, but its heat balance is forgotten; broken on purpose (language diag, L1-5)"
  parameter Real CA = 2e5 "Heat capacity of room A (J/K)";
  parameter Real CB = 1.5e5 "Heat capacity of room B (J/K)";
  parameter Real CW = 3e5 "Heat capacity of the wall (J/K)";
  parameter Real GAW = 60 "Conductance room A - wall (W/K)";
  parameter Real GWB = 40 "Conductance wall - room B (W/K)";
  parameter Real GWo = 40 "Conductance wall - outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power in room A (W)";
  Real TA(start = 0, fixed = true) "Temperature of room A (degC)";
  Real TB(start = 0, fixed = true) "Temperature of room B (degC)";
  Real TW(start = 0, fixed = true) "Temperature of the wall (degC)";
equation
  CA * der(TA) = Q + GAW * (TW - TA);
  CW * der(TW) = GAW * (TA - TW) + GWB * (TB - TW) + GWo * (Tout - TW);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end Grow3;
