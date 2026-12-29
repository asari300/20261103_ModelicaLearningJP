within ;
model SmWhen
  "The thermostat as two states, kept in an Integer and switched by when (language events, L3-1)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power when heating (W)";
  parameter Real Tlow = 3 "Idle goes to Heating when the room falls below this (degC)";
  parameter Real Thigh = 6 "Heating goes to Idle when the room rises above this (degC)";
  Real T(start = 0, fixed = true) "Room temperature (degC)";
  Integer mode(start = 2, fixed = true) "State: 1 = Idle, 2 = Heating";
  Real onTime(start = 0, fixed = true) "Time spent in Heating (s)";
equation
  when {T > Thigh and pre(mode) == 2, T < Tlow and pre(mode) == 1} then
    mode = 3 - pre(mode);
  end when;
  C * der(T) = (if mode == 2 then Q else 0) + G * (Tout - T);
  der(onTime) = if mode == 2 then 1 else 0;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 100));
end SmWhen;
