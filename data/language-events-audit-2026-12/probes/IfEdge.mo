within ;
model IfEdge
  "Probe (S265 audit): the thermostat written the way the spec's conversion of a when equation reads: if edge(b) then ... else pre(...), with b the condition (language L1-3)"
  parameter Real C = 2e5;
  parameter Real G = 50;
  parameter Real Tout = 0;
  parameter Real Q = 500;
  parameter Real Tlow = 3;
  parameter Real Thigh = 6;
  Real T(start = 0, fixed = true);
  Boolean heater(start = false, fixed = true);
  Boolean bHigh(start = false);
  parameter Boolean lowStart = true "start value of the internal Boolean of the condition T < Tlow";
  Boolean bLow(start = lowStart);
  Real onTime(start = 0, fixed = true);
equation
  bHigh = T > Thigh;
  bLow = T < Tlow;
  heater = if edge(bHigh) then false elseif edge(bLow) then true else pre(heater);
  C * der(T) = (if heater then Q else 0) + G * (Tout - T);
  der(onTime) = if heater then 1 else 0;
  annotation(experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 100));
end IfEdge;
