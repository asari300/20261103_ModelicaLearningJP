within ;
model RangeSubscriptFirst
  "a subscript written directly on an array expression, ((1:N) .- 1)[1]; omc 1.27.2 could not build the original RangeProbe that had this form (language arrays, L1-1, S253)"
  parameter Integer N = 5;
  Integer firstB = ((1:N) .- 1)[1] "the first element of (1:N) .- 1 is 0";
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end RangeSubscriptFirst;
