within ;
model BrokenBlkBand
  "BlkHyst with uLow >= uHigh: the assert of Logical.Hysteresis (language events, L3-8)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power when on (W)";
  parameter Real Tlow = 6 "Wrong: not below Thigh (degC)";
  parameter Real Thigh = 3 "Wrong: not above Tlow (degC)";
  Real T(start = 0, fixed = true) "Room temperature (degC)";
  Modelica.Blocks.Logical.Hysteresis hyst(uLow = Tlow, uHigh = Thigh);
  Modelica.Blocks.Logical.Not heaterOn;
  Modelica.Blocks.Math.BooleanToReal power(realTrue = Q, realFalse = 0);
equation
  hyst.u = T;
  connect(hyst.y, heaterOn.u);
  connect(heaterOn.y, power.u);
  C * der(T) = power.y + G * (Tout - T);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 100));
end BrokenBlkBand;
