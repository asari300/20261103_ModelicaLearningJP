within ;
model ThermoStartMismatch
  "Probe (S265 audit): the start attribute of T (10) differs from its initial value (0, from an initial equation); the when condition is false for the start attribute and true for the initial value"
  parameter Real C = 2e5;
  parameter Real G = 50;
  parameter Real Tout = 0;
  parameter Real Q = 500;
  parameter Real Tlow = 3;
  parameter Real Thigh = 6;
  Real T(start = 10) "start attribute 10, initial value 0";
  Boolean heater(start = false, fixed = true);
  Real onTime(start = 0, fixed = true);
initial equation
  T = 0;
equation
  when T > Thigh then
    heater = false;
  elsewhen T < Tlow then
    heater = true;
  end when;
  C * der(T) = (if heater then Q else 0) + G * (Tout - T);
  der(onTime) = if heater then 1 else 0;
  annotation(experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 100));
end ThermoStartMismatch;
