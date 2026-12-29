within ;
model RampIf
  "Heater power falls linearly across a band around the set point, written with if (state events at the corners) (language events, L2-7)"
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
  P = Q * (if T < Ts - w then 1 elseif T > Ts + w then 0 else (Ts + w - T) / (2 * w));
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 100));
end RampIf;
