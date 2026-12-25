within ;
model WallDirect
  "A slab cut into N cells; the two end cells are written as separate equations (language arrays, L1-1)"
  parameter Integer N(min = 2) = 8 "Number of cells";
  parameter Real L = 0.2 "Thickness (m)";
  parameter Real k = 1.4 "Thermal conductivity of concrete (W/(m.K))";
  parameter Real rho = 2240 "Density (kg/m3)";
  parameter Real c = 840 "Specific heat (J/(kg.K))";
  parameter Real Tleft = 1 "Surface temperature on the left, from the right surface (K)";
  parameter Real Tright = 0;
  final parameter Real dx = L / N;
  final parameter Real C(unit = "J/(m2.K)") = rho * c * dx "Heat capacity of one cell per area";
  final parameter Real G(unit = "W/(m2.K)") = k / dx "Conductance between two cell centers";
  Real T[N](each start = 0, each fixed = true) "Cell temperature (cell center), from the right surface (K)";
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
