within ;
model WallDirect
  "A slab cut into N cells; the two end cells are written as separate equations (language arrays, L1-1)"
  import SI = Modelica.Units.SI;
  parameter Integer N(min = 2) = 8 "Number of cells";
  parameter SI.Length L = 0.2 "Thickness";
  parameter SI.ThermalConductivity k = 1.4 "Concrete";
  parameter SI.Density rho = 2240;
  parameter SI.SpecificHeatCapacity c = 840;
  parameter SI.TemperatureDifference Tleft = 1 "Surface temperature on the left, from the right surface";
  parameter SI.TemperatureDifference Tright = 0;
  final parameter SI.Length dx = L / N;
  final parameter Real C(unit = "J/(m2.K)") = rho * c * dx "Heat capacity of one cell per area";
  final parameter Real G(unit = "W/(m2.K)") = k / dx "Conductance between two cell centers";
  SI.TemperatureDifference T[N](each start = 0, each fixed = true) "Cell temperature (cell center), from the right surface";
equation
  C * der(T[1]) = 2 * G * (Tleft - T[1]) + G * (T[2] - T[1]);
  for i in 2:N - 1 loop
    C * der(T[i]) = G * (T[i - 1] - T[i]) + G * (T[i + 1] - T[i]);
  end for;
  C * der(T[N]) = G * (T[N - 1] - T[N]) + 2 * G * (Tright - T[N]);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 7200, Tolerance = 1e-10, Interval = 60));
end WallDirect;
