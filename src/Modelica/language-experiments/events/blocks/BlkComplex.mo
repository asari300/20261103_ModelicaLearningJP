within ;
model BlkComplex
  "Gain and phase of the first-order room 1 / (1 + j w tau) at three frequencies, with Complex and Modelica.ComplexMath (language events, L3-8)"
  parameter Real tau = 10000 "Time constant of the room (s); the pole of LinRoom1 in L2-10 is -1 / tau";
  parameter Real w1 = 1e-5 "Frequency 1 (rad/s), one tenth of the corner";
  parameter Real w2 = 1e-4 "Frequency 2 (rad/s), the corner 1 / tau";
  parameter Real w3 = 1e-3 "Frequency 3 (rad/s), ten times the corner";
  parameter Complex H1 = 1 / (1 + Modelica.ComplexMath.j * w1 * tau) "Transfer function at w1";
  parameter Complex H2 = 1 / (1 + Modelica.ComplexMath.j * w2 * tau) "Transfer function at w2";
  parameter Complex H3 = 1 / (1 + Modelica.ComplexMath.j * w3 * tau) "Transfer function at w3";
  Real gain1 = Modelica.ComplexMath.abs(H1) "Gain at w1";
  Real gain2 = Modelica.ComplexMath.abs(H2) "Gain at w2";
  Real gain3 = Modelica.ComplexMath.abs(H3) "Gain at w3";
  Real phase1 = Modelica.ComplexMath.arg(H1) "Phase at w1 (rad)";
  Real phase2 = Modelica.ComplexMath.arg(H2) "Phase at w2 (rad)";
  Real phase3 = Modelica.ComplexMath.arg(H3) "Phase at w3 (rad)";
  Complex H2back = gain2 * Modelica.ComplexMath.exp(Modelica.ComplexMath.j * phase2) "H2 rebuilt as gain times exp(j phase)";
  Real reBack = H2back.re "Real part of the rebuilt value";
  Real imBack = H2back.im "Imaginary part of the rebuilt value";
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 0.5));
end BlkComplex;
