within ;
model SizeInferred
  "A size that follows from another array: size(a, 1) and a declaration with : (language arrays, L2-1)"
  parameter Real a[:] = {1.4, 0.8, 0.12} "size inferred from the binding";
  parameter Integer n = size(a, 1);
  Real b[n] = 2 * a "n is a parameter expression";
  Real total = sum(b);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end SizeInferred;
