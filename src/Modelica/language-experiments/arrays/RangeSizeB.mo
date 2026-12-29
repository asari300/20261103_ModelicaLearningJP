within ;
model RangeSizeB
  "size of an array expression, size((1:N) .- 1, 1); one expression split off from the original RangeProbe, which did not build on omc 1.27.2 (S254; language arrays, L1-1)"
  parameter Integer N = 5;
  Integer nB = size((1:N) .- 1, 1) "(1:N) .- 1 is the array 0, 1, ..., N-1: N elements";
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end RangeSizeB;
