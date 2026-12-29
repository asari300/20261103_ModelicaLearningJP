within ;
model ReduceMin
  "Shrinking, step 2: the smallest model that keeps the error, a wall and a room that nobody balances (language diag, L1-5)"
  parameter Real CW = 3e5 "Heat capacity of the wall (J/K)";
  parameter Real GWB = 40 "Conductance wall - room B (W/K)";
  Real TW(start = 10, fixed = true) "Temperature of the wall (degC)";
  Real TB "Temperature of room B (degC)";
equation
  CW * der(TW) = GWB * (TB - TW);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end ReduceMin;
