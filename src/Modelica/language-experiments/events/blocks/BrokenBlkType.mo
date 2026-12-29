within ;
model BrokenBlkType
  "BlkHyst with the Boolean output of Hysteresis connected to the Real input of a Gain (language events, L3-8)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power when on (W)";
  Real T(start = 0, fixed = true) "Room temperature (degC)";
  Modelica.Blocks.Logical.Hysteresis hyst(uLow = 3, uHigh = 6);
  Modelica.Blocks.Math.Gain power(k = Q);
equation
  hyst.u = T;
  connect(hyst.y, power.u);
  C * der(T) = power.y + G * (Tout - T);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 100));
end BrokenBlkType;
