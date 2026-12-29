within ;
model SingFixed
  "Steady state of two thermostat-controlled rooms; it is correct: 4 equations, 4 unknowns, every unknown has an equation (language diag, L2-8)"
  parameter Real GAB = 30 "Conductance room A - room B (W/K)";
  parameter Real GAo = 20 "Conductance room A - outside (W/K)";
  parameter Real GBo = 25 "Conductance room B - outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Tset = 20 "Set point of both rooms (degC)";
  Real TA "Temperature of room A (degC)";
  Real TB "Temperature of room B (degC)";
  Real QA "Heater power in room A (W)";
  Real QB "Heater power in room B (W)";
equation
  0 = QA + GAB * (TB - TA) + GAo * (Tout - TA);
  0 = QB + GAB * (TA - TB) + GBo * (Tout - TB);
  TA = Tset;
  TB = Tset;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end SingFixed;
