within ;
model LinRad
  "The radiation room of language diag L2-9 with a heater input and a start temperature T0: its linearization depends on the point (language analysis, L1-6)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real Gr = 1e-7 "Radiation coefficient (W/K^4)";
  parameter Real Gc = 0.5 "Convection conductance (W/K)";
  parameter Real Tout = 290 "Surroundings temperature (K)";
  parameter Real T0 = 300 "Start temperature (K)";
  input Real u(start = 100) "Heater power (W)";
  output Real y "Room temperature (K)";
  Real T(start = T0, fixed = true) "Room temperature (K)";
equation
  C * der(T) = u - Gr * (T ^ 4 - Tout ^ 4) - Gc * (T - Tout);
  y = T;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end LinRad;
