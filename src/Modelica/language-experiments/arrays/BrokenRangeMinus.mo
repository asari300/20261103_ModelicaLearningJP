within ;
model BrokenRangeMinus
  "Broken on purpose: (1:N) - 1 subtracts a scalar from an array with the scalar operator (language arrays, L1-1)"
  parameter Integer N = 5;
  parameter Integer idx[N] = (1:N) - 1 "should be .- for element by element";
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end BrokenRangeMinus;
