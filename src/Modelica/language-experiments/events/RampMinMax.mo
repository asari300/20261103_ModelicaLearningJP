within ;
model RampMinMax
  "The same ramp written with min and max (language events, L2-7)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power at full power (W)";
  parameter Real Ts = 4 "Set point (degC)";
  parameter Real w = 0.5 "Half width of the band around the set point (K)";
  Real T(start = 0, fixed = true) "Room temperature (degC)";
  Real P "Heater power (W)";
equation
  C * der(T) = P + G * (Tout - T);
  P = Q * min(1, max(0, (Ts + w - T) / (2 * w)));
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 100));
end RampMinMax;
