within ;
model ThermoIfPre
  "The same thermostat written as an if expression with pre (language events, L1-3)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power when on (W)";
  parameter Real Tlow = 3 "The heater switches on when the room falls below this (degC)";
  parameter Real Thigh = 6 "The heater switches off when the room rises above this (degC)";
  Real T(start = 0, fixed = true) "Room temperature (degC)";
  Boolean heater(start = false, fixed = true) "Heater is on";
  Real onTime(start = 0, fixed = true) "Time the heater has been on (s)";
equation
  heater = if T < Tlow then true elseif T > Thigh then false else pre(heater);
  C * der(T) = (if heater then Q else 0) + G * (Tout - T);
  der(onTime) = if heater then 1 else 0;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 100));
end ThermoIfPre;
