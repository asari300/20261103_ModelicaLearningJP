within ;
model InitNonlin
  "A room losing heat by radiation and convection; the initial equation asks for the steady state, a fourth-power equation with two real roots, so start decides which one omc finds (language diag, L2-9)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real Gr = 1e-7 "Radiation coefficient (W/K^4)";
  parameter Real Gc = 0.5 "Convection conductance (W/K)";
  parameter Real Tout = 290 "Surroundings temperature (K)";
  parameter Real Q = 100 "Heater power (W)";
  Real T(start = 300) "Room temperature (K); start is the first guess of the initial equation";
equation
  C * der(T) = Q - Gr * (T ^ 4 - Tout ^ 4) - Gc * (T - Tout);
initial equation
  der(T) = 0;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end InitNonlin;
