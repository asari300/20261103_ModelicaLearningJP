within ;
model ResultRoom
  "RC room whose result file is read in the result-file page (language data, L1-7)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power (W)";
  parameter Real tau = C / G "Time constant (s)";
  parameter Real Gcopy = G "The same number as G (an alias of a parameter)";
  Real T(start = 0, fixed = true) "Room temperature (degC)";
  Real Tcopy = T "Alias of T";
  Real Tneg = -T "Negated alias of T";
  Real Qloss = G * (T - Tout) "Heat loss to the outside (W)";
equation
  C * der(T) = Q - Qloss;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 1000));
end ResultRoom;
