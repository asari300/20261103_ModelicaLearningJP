within ;
model NoBand
  "Probe (S265 audit): the thermostat without a band: the heater is on while T < Ts"
  parameter Real C = 2e5;
  parameter Real G = 50;
  parameter Real Tout = 0;
  parameter Real Q = 500;
  parameter Real Ts = 4;
  Real T(start = 0, fixed = true);
  Boolean heater;
  Real onTime(start = 0, fixed = true);
equation
  heater = T < Ts;
  C * der(T) = (if heater then Q else 0) + G * (Tout - T);
  der(onTime) = if heater then 1 else 0;
  annotation(experiment(StartTime = 0, StopTime = 3000, Tolerance = 1e-10, Interval = 100));
end NoBand;
