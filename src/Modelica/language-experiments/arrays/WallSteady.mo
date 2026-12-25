within ;
model WallSteady
  "The slab started from its steady state: initial equation der(T[i]) = 0 for every cell (language arrays, L1-1)"
  import SI = Modelica.Units.SI;
  parameter Integer N(min = 2) = 8;
  parameter SI.Length L = 0.2;
  parameter SI.ThermalConductivity k = 1.4;
  parameter SI.Density rho = 2240;
  parameter SI.SpecificHeatCapacity c = 840;
  parameter SI.TemperatureDifference Tleft = 1;
  parameter SI.TemperatureDifference Tright = 0;
  final parameter SI.Length dx = L / N;
  final parameter Real C(unit = "J/(m2.K)") = rho * c * dx;
  final parameter Real G(unit = "W/(m2.K)") = k / dx;
  SI.TemperatureDifference T[N];
initial equation
  for i in 1:N loop
    der(T[i]) = 0;
  end for;
equation
  C * der(T[1]) = 2 * G * (Tleft - T[1]) + G * (T[2] - T[1]);
  for i in 2:N - 1 loop
    C * der(T[i]) = G * (T[i - 1] - T[i]) + G * (T[i + 1] - T[i]);
  end for;
  C * der(T[N]) = G * (T[N - 1] - T[N]) + 2 * G * (Tright - T[N]);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 60, Tolerance = 1e-10, Interval = 60));
end WallSteady;
