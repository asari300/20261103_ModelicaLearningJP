within ;
model BrokenVarSize
  "Broken on purpose: the size of an array is a variable, not a parameter (language arrays, L2-1)"
  Integer n = 3 "a variable, fixed only by its binding";
  Real a[n] = fill(1.0, n);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 10, Tolerance = 1e-10, Interval = 1));
end BrokenVarSize;
