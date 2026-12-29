within ;
model BrokenFnSlot
  "Broken on purpose: a call that fills one slot twice, by position and by name (language arrays, L2-2)"
  function psat "Saturation vapour pressure of water over water (Pa), a Magnus-type formula, temperature in degC"
    input Real Tc "Temperature (degC)";
    input Real a = 17.62 "Constant of the formula";
    input Real b = 243.12 "Constant of the formula (degC)";
    input Real p0 = 611.2 "Pressure at 0 degC (Pa)";
    output Real p "Pressure (Pa)";
  algorithm
    p := p0 * exp(a * Tc / (b + Tc));
  end psat;
  Real T(start = 0, fixed = true);
equation
  der(T) = psat(20, Tc = 25) - T;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 10, Tolerance = 1e-10, Interval = 0.1));
end BrokenFnSlot;
