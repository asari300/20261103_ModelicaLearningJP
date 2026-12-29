within ;
model RangeSubscriptLast
  "a subscript written directly on a range expression, (1:N-1)[N-1]; omc 1.27.2 could not build the original RangeProbe that had this form (language arrays, L1-1, S253)"
  parameter Integer N = 5;
  Integer lastA = (1:N - 1)[N - 1] "the last element of 1:N-1 is N-1";
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end RangeSubscriptLast;
