within ;
model LinLoopP
  "The room of LinRoom1 closed by a proportional controller written out as an equation: u = Kp (r - T); input r (set point, K), output y (language analysis, L1-6, L2-10)"
  parameter Real C = 1e6 "Heat capacity of the room (J/K)";
  parameter Real G = 100 "Conductance to the outside (W/K)";
  parameter Real Qmax = 3000 "Heat at u = 1 (W)";
  parameter Real Kp = 0.2 "Proportional gain (1/K)";
  input Real r(start = 1) "Set point minus outside temperature (K)";
  output Real y "Room temperature minus outside temperature (K)";
  Real T(start = 0, fixed = true) "Room temperature minus outside temperature (K)";
  Real u "Heater, 0 to 1 (no limit in this model)";
equation
  u = Kp * (r - T);
  C * der(T) = Qmax * u - G * T;
  y = T;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end LinLoopP;
