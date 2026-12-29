within ;
model RangeSizeA
  "size of a range expression, size(1:N-1, 1); one expression split off from the original RangeProbe; it builds on omc 1.27.2 (CI run 52441958705; language arrays, L1-1)"
  parameter Integer N = 5;
  Integer nA = size(1:N - 1, 1) "1:N-1 is the range 1:(N-1): N-1 elements";
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end RangeSizeA;
