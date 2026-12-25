within ;
model ArrayOps
  "fill, array comprehension, sum, and a for equation next to a for loop of an algorithm section (language arrays, L1-1)"
  parameter Integer N = 5;
  parameter Real w[N] = fill(0.5, N) "fill: N copies of 0.5";
  parameter Real v[N] = {i for i in 1:N} "array comprehension: 1, 2, ..., N";
  Real z[N] "for equation: N scalar equations, one per index";
  Real y[N] "assigned in an algorithm section";
  Real dotLoop "accumulated in a for loop";
  Real dotSum "sum over the array z";
equation
  for i in 1:N loop
    z[i] = w[i] * v[i];
  end for;
  dotSum = sum(z);
algorithm
  dotLoop := 0;
  for i in 1:N loop
    y[i] := w[i] * v[i];
    dotLoop := dotLoop + y[i];
  end for;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end ArrayOps;
