within ;
model WallFaceFlux
  "The same slab with the heat flow through each face as an array of N + 1 unknowns (language arrays, L1-1)"
  import SI = Modelica.Units.SI;
  parameter Integer N(min = 2) = 8 "Number of cells";
  parameter SI.Length L = 0.2;
  parameter SI.ThermalConductivity k = 1.4;
  parameter SI.Density rho = 2240;
  parameter SI.SpecificHeatCapacity c = 840;
  parameter SI.TemperatureDifference Tleft = 1;
  parameter SI.TemperatureDifference Tright = 0;
  final parameter SI.Length dx = L / N;
  final parameter Real C(unit = "J/(m2.K)") = rho * c * dx;
  final parameter Real G(unit = "W/(m2.K)") = k / dx;
  SI.TemperatureDifference T[N](each start = 0, each fixed = true);
  Real q[N + 1](each unit = "W/m2") "Heat flow through face i; face 1 is the left surface, face N + 1 the right surface";
equation
  q[1] = 2 * G * (Tleft - T[1]);
  for i in 2:N loop
    q[i] = G * (T[i - 1] - T[i]);
  end for;
  q[N + 1] = 2 * G * (T[N] - Tright);
  for i in 1:N loop
    C * der(T[i]) = q[i] - q[i + 1];
  end for;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 7200, Tolerance = 1e-10, Interval = 60));
end WallFaceFlux;
