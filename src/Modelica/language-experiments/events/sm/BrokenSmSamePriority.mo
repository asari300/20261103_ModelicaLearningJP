within ;
model BrokenSmSamePriority
  "The chapter 17 thermostat with two transitions of the same priority out of Heating (language events, L3-1)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power when heating (W)";
  parameter Real Tlow = 3 "Idle goes to Heating when the room falls below this (degC)";
  parameter Real Thigh = 6 "Heating goes to Idle when the room rises above this (degC)";
  parameter Real dt = 1 "Clock period of the state machine (s)";
  Real T(start = 0, fixed = true) "Room temperature (degC)";
  Real onTime(start = 0, fixed = true) "Time spent in Heating (s)";
  Clock tick = Clock(dt) "The clock of the state machine";
  Real Ts = sample(T, tick) "Room temperature seen at each tick";
  Real hc "1 while Heating is active, 0 while Idle (clocked)";
  Real h "hc held between ticks";
  block Heating
  end Heating;
  block Idle
  end Idle;
  Heating heating;
  Idle idle;
equation
  initialState(heating);
  transition(heating, idle, Ts > Thigh);
  transition(heating, idle, Ts > Thigh + 1);
  transition(idle, heating, Ts < Tlow);
  hc = if activeState(heating) then 1.0 else 0.0;
  h = hold(hc);
  C * der(T) = Q * h + G * (Tout - T);
  der(onTime) = h;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 100));
end BrokenSmSamePriority;
