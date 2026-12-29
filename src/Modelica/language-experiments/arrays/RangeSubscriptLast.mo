within ;
model RangeSubscriptLast
  "a subscript written directly on a range expression, (1:N-1)[N-1]; one expression split off from the original RangeProbe, which did not build on omc 1.27.2 (this one did, S254; language arrays, L1-1)"
  parameter Integer N = 5;
  Integer lastA = (1:N - 1)[N - 1] "the last element of 1:N-1 is N-1";
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end RangeSubscriptLast;
