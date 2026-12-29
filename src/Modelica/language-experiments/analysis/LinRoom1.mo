within ;
model LinRoom1
  "One room as a linear system: input u (heater, 0 to 1 of Qmax), output y (room temperature as a difference from outside, K), one state (language analysis, L1-6)"
  parameter Real C = 1e6 "Heat capacity of the room (J/K)";
  parameter Real G = 100 "Conductance to the outside (W/K)";
  parameter Real Qmax = 3000 "Heat at u = 1 (W)";
  input Real u(start = 0.5) "Heater, 0 to 1";
  output Real y "Room temperature minus outside temperature (K)";
  Real T(start = 0, fixed = true) "Room temperature minus outside temperature (K)";
equation
  C * der(T) = Qmax * u - G * T;
  y = T;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end LinRoom1;
