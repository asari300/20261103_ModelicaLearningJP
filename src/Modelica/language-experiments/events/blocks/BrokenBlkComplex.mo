within ;
model BrokenBlkComplex
  "A Complex value assigned to a Real variable, and a Real result taken from a Complex one (language events, L3-8)"
  parameter Real tau = 10000 "Time constant of the room (s)";
  parameter Real w = 1e-4 "Frequency (rad/s)";
  parameter Complex H = 1 / (1 + Modelica.ComplexMath.j * w * tau) "Transfer function";
  Real gain = H "Wrong: a Complex value for a Real variable";
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 0.5));
end BrokenBlkComplex;
