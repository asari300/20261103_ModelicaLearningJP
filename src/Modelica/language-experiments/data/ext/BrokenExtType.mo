within ;
model BrokenExtType
  "Broken (a type does not fit): the C function takes a pointer where Modelica passes a Real (language data, L3-3)"
  function lossC "Heat loss G (Ti - To), computed in C"
    input Real G "Conductance to the outside (W/K)";
    input Real Ti "Inside temperature (degC)";
    input Real To "Outside temperature (degC)";
    output Real q "Heat loss (W)";
  external "C" q = ext_loss(G, Ti, To)
    annotation(Include = "static double ext_loss(double G, const double *Ti, double To)
{
  return G * (Ti[0] - To);
}");
  end lossC;
  function lossMo "The same heat loss, written in Modelica"
    input Real G;
    input Real Ti;
    input Real To;
    output Real q;
  algorithm
    q := G * (Ti - To);
  end lossMo;
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power (W)";
  Real T(start = 0, fixed = true) "Room temperature, loss computed in C (degC)";
  Real Tmo(start = 0, fixed = true) "Room temperature, loss computed in Modelica (degC)";
  Real Qloss = lossC(G, T, Tout) "Heat loss, C (W)";
  Real QlossMo = lossMo(G, Tmo, Tout) "Heat loss, Modelica (W)";
equation
  C * der(T) = Q - Qloss;
  C * der(Tmo) = Q - QlossMo;
  annotation(
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 1000));
end BrokenExtType;
