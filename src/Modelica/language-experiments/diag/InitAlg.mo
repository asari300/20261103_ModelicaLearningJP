within ;
model InitAlg
  "A proportional heater: Qh is an algebraic variable (Qh = Kp (Tset - T)); fixed = true is put on Qh, which the equation does not allow at T = 0 (language diag, L2-9)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Tset = 20 "Set point (degC)";
  parameter Real Kp = 100 "Gain of the heater (W/K)";
  Real T(start = 0, fixed = true) "Room temperature (degC)";
  Real Qh(start = 0, fixed = true) "Heater power (W); algebraic, fixed = true is the mistake";
equation
  C * der(T) = Qh + G * (Tout - T);
  Qh = Kp * (Tset - T);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end InitAlg;
