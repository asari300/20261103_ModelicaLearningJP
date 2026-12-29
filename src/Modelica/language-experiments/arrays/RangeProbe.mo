within ;
model RangeProbe
  "size of ranges and of fill; 1:N-1 is 1:(N-1) and (1:N) .- 1 starts at 0; the ranges are put into array variables first, then read (language arrays, L1-1)"
  parameter Integer N = 5;
  Integer nFill = size(fill(0.5, N), 1) "N";
  Integer a[N - 1] = 1:N - 1 "1:N-1 is the range 1:(N-1): N-1 elements";
  Integer b[N] = (1:N) .- 1 "(1:N) .- 1 is the array 0, 1, ..., N-1: N elements";
  Integer nA = size(a, 1) "N-1";
  Integer lastA = a[N - 1] "its last element is N-1";
  Integer nB = size(b, 1) "N";
  Integer firstB = b[1] "its first element, index 1, is 0";
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end RangeProbe;
