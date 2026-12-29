within ;
model AnnotPlain
  "The room of language diag L1-5 with a heat-loss variable and no annotation but experiment and uses (language annot, L1-4)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power (W)";
  Real T(start = 0, fixed = true) "Room temperature (degC)";
  Real Qloss "Heat lost to the outside (W)";
equation
  C * der(T) = Q - Qloss;
  Qloss = G * (T - Tout);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end AnnotPlain;
