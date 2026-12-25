within ;
model RangeProbe
  "size of ranges and of fill; 1:N-1 is 1:(N-1) and (1:N) .- 1 starts at 0 (language arrays, L1-1)"
  parameter Integer N = 5;
  Integer nFill = size(fill(0.5, N), 1) "N";
  Integer nA = size(1:N - 1, 1) "1:N-1 is the range 1:(N-1): N-1 elements";
  Integer lastA = (1:N - 1)[N - 1] "its last element is N-1";
  Integer nB = size((1:N) .- 1, 1) "(1:N) .- 1 is the array 0, 1, ..., N-1: N elements";
  Integer firstB = ((1:N) .- 1)[1] "its first element, index 1, is 0";
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end RangeProbe;
