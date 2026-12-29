within ;
model WarnStart
  "Warnings, not errors: G has only a start value and T has start without fixed; omc runs it and the first row of the result is T = 3, not 0 (language diag, L1-5)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G(start = 50) "Conductance to the outside (W/K); written as a start value, not as a value";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power (W)";
  Real T(start = 3) "Room temperature (degC); start without fixed = true";
equation
  C * der(T) = Q + G * (Tout - T);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end WarnStart;
