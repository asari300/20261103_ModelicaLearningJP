within ;
model ThermoStartMismatchOn
  "Probe (S265 audit): the start attribute of T (0) makes the condition true, the initial value (10, from an initial equation) makes it false"
  parameter Real C = 2e5;
  parameter Real G = 50;
  parameter Real Tout = 0;
  parameter Real Q = 500;
  parameter Real Tlow = 3;
  parameter Real Thigh = 6;
  Real T(start = 0) "start attribute 0, initial value 10";
  Boolean heater(start = false, fixed = true);
  Real onTime(start = 0, fixed = true);
initial equation
  T = 10;
equation
  when T > Thigh then
    heater = false;
  elsewhen T < Tlow then
    heater = true;
  end when;
  C * der(T) = (if heater then Q else 0) + G * (Tout - T);
  der(onTime) = if heater then 1 else 0;
  annotation(experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 100));
end ThermoStartMismatchOn;
