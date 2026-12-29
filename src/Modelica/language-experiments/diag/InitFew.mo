within ;
model InitFew
  "A room and a wall, two states; only the room has fixed = true, the wall has a start value alone (language diag, L2-9): omc warns and uses the start value"
  parameter Real CA = 2e5 "Heat capacity of the room (J/K)";
  parameter Real CW = 1e6 "Heat capacity of the wall (J/K)";
  parameter Real GAW = 100 "Conductance room - wall (W/K)";
  parameter Real GWo = 30 "Conductance wall - outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power in the room (W)";
  Real TA(start = 3, fixed = true) "Room temperature (degC)";
  Real TW(start = 8) "Wall temperature (degC); start without fixed = true";
equation
  CA * der(TA) = Q + GAW * (TW - TA);
  CW * der(TW) = GAW * (TA - TW) + GWo * (Tout - TW);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end InitFew;
