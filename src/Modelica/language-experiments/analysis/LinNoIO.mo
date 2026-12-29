within ;
model LinNoIO
  "LinRoom1 with the heater and the room temperature written as plain Real variables, no input and no output: linearize has nothing to put in B, C and D (language analysis, L1-6)"
  parameter Real C = 1e6 "Heat capacity of the room (J/K)";
  parameter Real G = 100 "Conductance to the outside (W/K)";
  parameter Real Qmax = 3000 "Heat at u = 1 (W)";
  Real u = 0.5 "Heater, 0 to 1 (a plain variable, fixed by this equation)";
  Real y "Room temperature minus outside temperature (K)";
  Real T(start = 0, fixed = true) "Room temperature minus outside temperature (K)";
equation
  C * der(T) = Qmax * u - G * T;
  y = T;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end LinNoIO;
