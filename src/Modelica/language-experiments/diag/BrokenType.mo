within ;
model BrokenType
  "Broken on purpose: an Integer parameter is bound to the Real 2.5 (language diag, L1-5)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Integer rooms = 2.5 "Number of rooms";
  parameter Real Q = 500 * rooms "Heater power (W)";
  Real T(start = 0, fixed = true) "Room temperature (degC)";
equation
  C * der(T) = Q + G * (Tout - T);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end BrokenType;
