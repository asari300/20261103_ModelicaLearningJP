within ;
model LinLoopPID
  "LinLoopPI with a derivative term on the error through a first-order filter: u = Kp e + Ki xI + Kd (e - xf) / Tf, der(xf) = (e - xf) / Tf; a third state (language analysis, L1-6, L2-10)"
  parameter Real C = 1e6 "Heat capacity of the room (J/K)";
  parameter Real G = 100 "Conductance to the outside (W/K)";
  parameter Real Qmax = 3000 "Heat at u = 1 (W)";
  parameter Real Kp = 0.2 "Proportional gain (1/K)";
  parameter Real Ki = 2e-4 "Integral gain (1/(K s))";
  parameter Real Kd = 100 "Derivative gain (s/K)";
  parameter Real Tf = 100 "Time constant of the derivative filter (s)";
  input Real r(start = 1) "Set point minus outside temperature (K)";
  output Real y "Room temperature minus outside temperature (K)";
  Real T(start = 0, fixed = true) "Room temperature minus outside temperature (K)";
  Real xI(start = 0, fixed = true) "Integral of the error (K s)";
  Real xf(start = 0, fixed = true) "Filtered error (K)";
  Real e "Error r - T (K)";
  Real u "Heater, 0 to 1 (no limit in this model)";
equation
  e = r - T;
  der(xI) = e;
  Tf * der(xf) = e - xf;
  u = Kp * e + Ki * xI + Kd * (e - xf) / Tf;
  C * der(T) = Qmax * u - G * T;
  y = T;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end LinLoopPID;
