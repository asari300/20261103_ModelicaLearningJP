within ;
model InitOver
  "One room; T is fixed at 0 and the initial equation asks for der(T) = 0, which the balance does not allow at T = 0: two initial conditions that contradict (language diag, L2-9)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power (W)";
  Real T(start = 0, fixed = true) "Room temperature (degC)";
equation
  C * der(T) = Q + G * (Tout - T);
initial equation
  der(T) = 0;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end InitOver;
