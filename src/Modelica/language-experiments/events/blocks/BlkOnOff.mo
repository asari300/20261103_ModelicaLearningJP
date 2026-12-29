within ;
model BlkOnOff
  "The same thermostat with Logical.OnOffController: the band is given as a reference and a bandwidth (language events, L3-8)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power when on (W)";
  parameter Real Tset = 4.5 "Centre of the band (degC)";
  parameter Real band = 3 "Width of the band (K): on below Tset - band/2, off above Tset + band/2";
  parameter Real T0 = 0 "Room temperature at the start (degC)";
  Real T(start = T0, fixed = true) "Room temperature (degC)";
  Real onTime(start = 0, fixed = true) "Time the heater has been on (s)";
  Modelica.Blocks.Logical.OnOffController ctrl(bandwidth = band) "y is true while the heater is on";
  Modelica.Blocks.Math.BooleanToReal power(realTrue = Q, realFalse = 0);
equation
  ctrl.reference = Tset;
  ctrl.u = T;
  connect(ctrl.y, power.u);
  C * der(T) = power.y + G * (Tout - T);
  der(onTime) = if ctrl.y then 1 else 0;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 100));
end BlkOnOff;
