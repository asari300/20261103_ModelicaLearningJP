within ;
model BrokenSliceSize
  "Broken on purpose: the two sides of an array equation have different sizes, N - 2 and N - 1 (language arrays, L2-1)"
  parameter Integer N(min = 3) = 8;
  parameter Real C = 1;
  parameter Real G = 1;
  parameter Real Tleft = 1;
  parameter Real Tright = 0;
  Real T[N](each start = 0, each fixed = true);
equation
  C * der(T[1]) = 2 * G * (Tleft - T[1]) + G * (T[2] - T[1]);
  C * der(T[2:N - 1]) = G * (T[1:N - 1] - T[2:N - 1]) + G * (T[3:N] - T[2:N - 1]);
  C * der(T[N]) = G * (T[N - 1] - T[N]) + 2 * G * (Tright - T[N]);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 10, Tolerance = 1e-10, Interval = 1));
end BrokenSliceSize;
