within ;
model BlkHyst
  "The thermostat of ThermoWhen built from MSL blocks: Hysteresis, Not and BooleanToReal (language events, L3-8)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power when on (W)";
  parameter Real Tlow = 3 "The heater switches on when the room falls below this (degC)";
  parameter Real Thigh = 6 "The heater switches off when the room rises above this (degC)";
  parameter Real T0 = 0 "Room temperature at the start (degC)";
  Real T(start = T0, fixed = true) "Room temperature (degC)";
  Real onTime(start = 0, fixed = true) "Time the heater has been on (s)";
  Modelica.Blocks.Logical.Hysteresis hyst(uLow = Tlow, uHigh = Thigh) "y is true above the band, so the heater is on when y is false";
  Modelica.Blocks.Logical.Not heaterOn;
  Modelica.Blocks.Math.BooleanToReal power(realTrue = Q, realFalse = 0);
equation
  hyst.u = T;
  connect(hyst.y, heaterOn.u);
  connect(heaterOn.y, power.u);
  C * der(T) = power.y + G * (Tout - T);
  der(onTime) = if heaterOn.y then 1 else 0;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 100));
end BlkHyst;
