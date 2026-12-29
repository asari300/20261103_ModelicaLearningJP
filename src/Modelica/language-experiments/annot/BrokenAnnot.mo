within ;
model BrokenAnnot
  "Broken on purpose: the experiment annotation has an argument with no value, a syntax error (language annot, L1-4)"
  parameter Real C = 2e5;
  parameter Real G = 50;
  parameter Real Tout = 0;
  parameter Real Q = 500;
  Real T(start = 0, fixed = true);
equation
  C * der(T) = Q + G * (Tout - T);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = , Tolerance = 1e-10, Interval = 200));
end BrokenAnnot;
