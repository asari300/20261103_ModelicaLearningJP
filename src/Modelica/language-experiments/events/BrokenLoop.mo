within ;
model BrokenLoop
  "Broken on purpose: the switching condition reads a value that depends on the switch itself, so no consistent value exists (language events, L1-3)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power when on (W)";
  parameter Real Tlow = 3 "The heater switches on when the room falls below this (degC)";
  parameter Real Thigh = 6 "The heater switches off when the room rises above this (degC)";
  parameter Real Boost = 5 "Rise of the sensor reading when the heater is on (K)";
  Real T(start = 0, fixed = true) "Room temperature (degC)";
  Real Tsensor "Reading of a sensor in the heater outlet (degC)";
  Boolean heater "Heater is on";
equation
  Tsensor = T + (if heater then Boost else 0);
  heater = Tsensor < Thigh;
  C * der(T) = (if heater then Q else 0) + G * (Tout - T);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 100));
end BrokenLoop;
