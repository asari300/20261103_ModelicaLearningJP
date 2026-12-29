within ;
model BrokenSmNoClock
  "The chapter 17 thermostat with no clock: omc infers a clock and the room stays at 0 degC (language events, L3-1)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power when heating (W)";
  parameter Real Tlow = 3 "Idle goes to Heating when the room falls below this (degC)";
  parameter Real Thigh = 6 "Heating goes to Idle when the room rises above this (degC)";
  Real T(start = 0, fixed = true) "Room temperature (degC)";
  Real onTime(start = 0, fixed = true) "Time spent in Heating (s)";
  block Heating
  end Heating;
  block Idle
  end Idle;
  Heating heating;
  Idle idle;
equation
  initialState(heating);
  transition(heating, idle, T > Thigh, immediate = false);
  transition(idle, heating, T < Tlow, immediate = false);
  C * der(T) = (if activeState(heating) then Q else 0) + G * (Tout - T);
  der(onTime) = if activeState(heating) then 1 else 0;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 100));
end BrokenSmNoClock;
