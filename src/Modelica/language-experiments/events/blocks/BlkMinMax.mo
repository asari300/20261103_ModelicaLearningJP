within ;
model BlkMinMax
  "The same proportional controller with the limit written as one equation, min and max (language events, L3-8)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Qmax = 500 "Largest heater power (W)";
  parameter Real Qmin = 0 "Smallest heater power (W)";
  parameter Real Kp = 250 "Proportional gain (W/K)";
  parameter Real Tset = 4 "Set point (degC)";
  Real T(start = 0, fixed = true) "Room temperature (degC)";
  Real Qh "Heater power (W)";
equation
  Qh = min(Qmax, max(Qmin, Kp * (Tset - T)));
  C * der(T) = Qh + G * (Tout - T);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 100));
end BlkMinMax;
