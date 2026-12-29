within ;
model FnInline
  "The saturation-pressure function with Inline = true; the states are the same as FnDefaults (language arrays, L2-2)"
  function psat "Saturation vapour pressure of water over water (Pa), a Magnus-type formula, temperature in degC"
    input Real Tc "Temperature (degC)";
    input Real a = 17.62 "Constant of the formula";
    input Real b = 243.12 "Constant of the formula (degC)";
    input Real p0 = 611.2 "Pressure at 0 degC (Pa)";
    output Real p "Pressure (Pa)";
  algorithm
    p := p0 * exp(a * Tc / (b + Tc));
    annotation(Inline = true);
  end psat;
  parameter Real Tc = 20 "Air temperature (degC)";
  parameter Real tau = 600 "Time constant of the vapour pressure (s)";
  Real pDefault(start = 0, fixed = true) "Vapour pressure that relaxes to psat(Tc) (Pa)";
  Real pNamed(start = 0, fixed = true) "The same with two constants given by name (Pa)";
  Real pFull(start = 0, fixed = true) "The same with every argument by position (Pa)";
equation
  tau * der(pDefault) = psat(Tc) - pDefault;
  tau * der(pNamed) = psat(Tc, b = 237.7, a = 17.27) - pNamed;
  tau * der(pFull) = psat(Tc, 17.62, 243.12, 600.0) - pFull;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 3600, Tolerance = 1e-10, Interval = 60));
end FnInline;
