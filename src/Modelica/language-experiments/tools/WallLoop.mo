within ;
model WallLoop
  "The slab with a nonlinear surface balance on the left (convection and radiation): one algebraic unknown Ts that omc has to solve at every step (language performance, L2-13)"
  parameter Integer N(min = 2) = 50 "Number of cells";
  parameter Real L = 0.2 "Thickness (m)";
  parameter Real k = 1.4 "Thermal conductivity of concrete (W/(m.K))";
  parameter Real rho = 2240 "Density (kg/m3)";
  parameter Real c = 840 "Specific heat (J/(kg.K))";
  parameter Real Tair = 303.15 "Air and radiation temperature on the left (K)";
  parameter Real Tright = 293.15 "Surface temperature on the right (K)";
  parameter Real h = 8 "Convection coefficient (W/(m2.K))";
  parameter Real eps = 0.9 "Emissivity";
  parameter Real sigma = 5.670374419e-8 "Stefan-Boltzmann constant (W/(m2.K4))";
  final parameter Real dx = L / N;
  final parameter Real C(unit = "J/(m2.K)") = rho * c * dx;
  final parameter Real G(unit = "W/(m2.K)") = k / dx;
  Real T[N](each start = 293.15, each fixed = true) "Cell temperature (K)";
  Real Ts(start = 293.15) "Left surface temperature (K), the unknown of the nonlinear balance";
equation
  h * (Tair - Ts) + eps * sigma * (Tair ^ 4 - Ts ^ 4) = 2 * G * (Ts - T[1]);
  C * der(T[1]) = 2 * G * (Ts - T[1]) + G * (T[2] - T[1]);
  for i in 2:N - 1 loop
    C * der(T[i]) = G * (T[i - 1] - T[i]) + G * (T[i + 1] - T[i]);
  end for;
  C * der(T[N]) = G * (T[N - 1] - T[N]) + 2 * G * (Tright - T[N]);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 7200, Tolerance = 1e-10, Interval = 60));
end WallLoop;
