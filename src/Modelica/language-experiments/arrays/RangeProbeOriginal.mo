within ;
model RangeProbeOriginal
  "the original RangeProbe of S249, kept as it was: 5 equations that read ranges directly; it does not build on omc 1.27.2 because of its size((1:N) .- 1, 1) line (see RangeSizeB; CI run 52441958705); not required by STRICT (language arrays, L1-1)"
  parameter Integer N = 5;
  Integer nFill = size(fill(0.5, N), 1) "N";
  Integer nA = size(1:N - 1, 1) "1:N-1 is the range 1:(N-1): N-1 elements";
  Integer lastA = (1:N - 1)[N - 1] "its last element is N-1";
  Integer nB = size((1:N) .- 1, 1) "(1:N) .- 1 is the array 0, 1, ..., N-1: N elements";
  Integer firstB = ((1:N) .- 1)[1] "its first element, index 1, is 0";
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end RangeProbeOriginal;
