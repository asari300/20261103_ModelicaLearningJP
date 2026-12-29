within ;
model ThermoCountFixed
  "ThermoWhen with two counters: edge counts the switch-ons, change counts every switching (language events, L1-3)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power when on (W)";
  parameter Real Tlow = 3 "The heater switches on when the room falls below this (degC)";
  parameter Real Thigh = 6 "The heater switches off when the room rises above this (degC)";
  Real T(start = 0, fixed = true) "Room temperature (degC)";
  Boolean heater(start = false, fixed = true) "Heater is on";
  Real onTime(start = 0, fixed = true) "Time the heater has been on (s)";
  Integer nOn(start = 0, fixed = true) "Number of switch-ons seen by edge";
  Integer nSwitch(start = 0, fixed = true) "Number of switchings seen by change";
equation
  when initial() then
    heater = T < Tlow;
  elsewhen T > Thigh then
    heater = false;
  elsewhen T < Tlow then
    heater = true;
  end when;
  C * der(T) = (if heater then Q else 0) + G * (Tout - T);
  der(onTime) = if heater then 1 else 0;
  when edge(heater) then
    nOn = pre(nOn) + 1;
  end when;
  when change(heater) then
    nSwitch = pre(nSwitch) + 1;
  end when;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 100));
end ThermoCountFixed;
