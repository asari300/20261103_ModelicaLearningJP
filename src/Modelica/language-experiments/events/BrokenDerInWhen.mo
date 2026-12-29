within ;
model BrokenDerInWhen
  "Broken on purpose: a differential equation written inside when (language events, L1-3)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power when on (W)";
  parameter Real Tlow = 3 "The heater switches on when the room falls below this (degC)";
  parameter Real Thigh = 6 "The heater switches off when the room rises above this (degC)";
  Real T(start = 0, fixed = true) "Room temperature (degC)";
  Boolean heater(start = true, fixed = true) "Heater is on";
equation
  when T > Thigh then
    heater = false;
  elsewhen T < Tlow then
    heater = true;
  end when;
  when heater then
    C * der(T) = Q + G * (Tout - T);
  elsewhen not heater then
    C * der(T) = G * (Tout - T);
  end when;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 100));
end BrokenDerInWhen;
