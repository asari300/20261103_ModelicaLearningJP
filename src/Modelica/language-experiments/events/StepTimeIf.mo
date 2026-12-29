within ;
model StepTimeIf
  "Heater switched off at a given time, written with if on time: a time event at t1 (language events, L2-7)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power at full power (W)";
  parameter Real t1 = 6000 "The heater is switched off at this time (s)";
  Real T(start = 0, fixed = true) "Room temperature (degC)";
  Real P "Heater power (W)";
equation
  C * der(T) = P + G * (Tout - T);
  P = if time < t1 then Q else 0;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 12000, Tolerance = 1e-10, Interval = 100));
end StepTimeIf;
