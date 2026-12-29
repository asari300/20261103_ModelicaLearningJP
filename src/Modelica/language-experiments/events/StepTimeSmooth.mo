within ;
model StepTimeSmooth
  "The switch replaced by a smooth step of width 2 h around t1, clipped with noEvent (language events, L2-7)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power at full power (W)";
  parameter Real t1 = 6000 "The heater is switched off at this time (s)";
  parameter Real h = 100 "Half width of the transition (s)";
  Real x "Position in the transition, 0 before it and 1 after it";
  Real T(start = 0, fixed = true) "Room temperature (degC)";
  Real P "Heater power (W)";
equation
  C * der(T) = P + G * (Tout - T);
  x = noEvent(min(1, max(0, (time - (t1 - h)) / (2 * h))));
  P = Q * (1 - x * x * (3 - 2 * x));
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 12000, Tolerance = 1e-10, Interval = 100));
end StepTimeSmooth;
