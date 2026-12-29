within ;
model FnVector
  "A scalar function called with an array: the call is applied element by element (language arrays, L2-2)"
  function psat "Saturation vapour pressure of water over water (Pa), a Magnus-type formula, temperature in degC"
    input Real Tc "Temperature (degC)";
    input Real a = 17.62 "Constant of the formula";
    input Real b = 243.12 "Constant of the formula (degC)";
    input Real p0 = 611.2 "Pressure at 0 degC (Pa)";
    output Real p "Pressure (Pa)";
  algorithm
    p := p0 * exp(a * Tc / (b + Tc));
  end psat;
  parameter Real Tc[3] = {5, 15, 25} "Air temperatures (degC)";
  parameter Real tau = 600 "Time constant of the vapour pressure (s)";
  Real p[3](each start = 0, each fixed = true) "Vapour pressure of each room (Pa)";
equation
  tau * der(p) = psat(Tc) - p;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 3600, Tolerance = 1e-10, Interval = 60));
end FnVector;
