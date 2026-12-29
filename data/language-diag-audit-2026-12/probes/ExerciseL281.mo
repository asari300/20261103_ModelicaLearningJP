within ;
model ExerciseL281
  "Audit probe (S262): the system of problem L2-8-1: T1 = 20, T2 = T1, T2 = 20 with the unknown Q1 in no equation"
  Real T1;
  Real T2;
  Real Q1;
equation
  T1 = 20;
  T2 = T1;
  T2 = 20;
  annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end ExerciseL281;
