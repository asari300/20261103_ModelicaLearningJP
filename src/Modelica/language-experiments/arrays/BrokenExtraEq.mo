within ;
model BrokenExtraEq
  "Broken on purpose: a boundary condition T[N] = Tright is added to a model that already has the end-cell equation (language arrays, L1-1)"
  import SI = Modelica.Units.SI;
  parameter Integer N(min = 2) = 8;
  parameter Real C = 1;
  parameter Real G = 1;
  parameter Real Tleft = 1;
  parameter Real Tright = 0;
  SI.TemperatureDifference T[N](each start = 0, each fixed = true);
equation
  C * der(T[1]) = 2 * G * (Tleft - T[1]) + G * (T[2] - T[1]);
  for i in 2:N - 1 loop
    C * der(T[i]) = G * (T[i - 1] - T[i]) + G * (T[i + 1] - T[i]);
  end for;
  C * der(T[N]) = G * (T[N - 1] - T[N]) + 2 * G * (Tright - T[N]);
  T[N] = Tright;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 10, Tolerance = 1e-10, Interval = 1));
end BrokenExtraEq;
