within ;
model RangeSubscriptFirst
  "a subscript written directly on an array expression, ((1:N) .- 1)[1]; one expression split off from the original RangeProbe, which did not build on omc 1.27.2 (this one did, S254; language arrays, L1-1)"
  parameter Integer N = 5;
  Integer firstB = ((1:N) .- 1)[1] "the first element of (1:N) .- 1 is 0";
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end RangeSubscriptFirst;
