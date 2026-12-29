within ;
model InitStart
  "One room; start = 3 is written but the initial equation says T = 0: the initial equation wins and start is only a guess (language diag, L2-9)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power (W)";
  Real T(start = 3) "Room temperature (degC); start without fixed = true";
equation
  C * der(T) = Q + G * (Tout - T);
initial equation
  T = 0;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end InitStart;
