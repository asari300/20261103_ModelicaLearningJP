within ;
model ReduceCut
  "Bisecting: room B is cut away (its temperature is a parameter); the model is balanced, so the error was on the room B side (language diag, L1-5)"
  parameter Real CA = 2e5 "Heat capacity of room A (J/K)";
  parameter Real CW = 3e5 "Heat capacity of the wall (J/K)";
  parameter Real GAW = 60 "Conductance room A - wall (W/K)";
  parameter Real GWB = 40 "Conductance wall - room B (W/K)";
  parameter Real GAo = 20 "Conductance room A - outside (W/K)";
  parameter Real GWo = 40 "Conductance wall - outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real TB = 10 "Temperature of room B, now held (degC)";
  parameter Real Tset = 20 "Set point of room A (degC)";
  parameter Real Kp = 500 "Gain of the heater controller (W/K)";
  Real TA(start = 10, fixed = true) "Temperature of room A (degC)";
  Real TW(start = 10, fixed = true) "Temperature of the wall (degC)";
  Real QA "Heater power in room A (W)";
equation
  QA = Kp * (Tset - TA);
  CA * der(TA) = QA + GAW * (TW - TA) + GAo * (Tout - TA);
  CW * der(TW) = GAW * (TA - TW) + GWB * (TB - TW) + GWo * (Tout - TW);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end ReduceCut;
