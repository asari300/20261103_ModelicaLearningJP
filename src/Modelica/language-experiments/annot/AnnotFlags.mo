within ;
model AnnotFlags
  "Same equations as AnnotPlain; the annotation __OpenModelica_simulationFlags asks omc for the statistics log and the Euler method when it simulates (language annot, L1-4)"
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
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200),
    __OpenModelica_simulationFlags(lv = "LOG_STATS", s = "euler"));
end AnnotFlags;
