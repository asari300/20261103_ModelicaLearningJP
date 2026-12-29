within ;
model FnArrayOut
  "A function that returns an array whose size follows its input, received into an array variable (language arrays, L2-2)"
  function resist "Thermal resistance of each layer (m2.K/W)"
    input Real d[:] "Thickness of each layer (m)";
    input Real k[:] "Conductivity of each layer (W/(m.K))";
    output Real R[size(d, 1)] "Resistance of each layer (m2.K/W)";
  algorithm
    for i in 1:size(d, 1) loop
      R[i] := d[i] / k[i];
    end for;
  end resist;
  parameter Real d3[3] = {0.1, 0.1, 0.05} "Three layers (m)";
  parameter Real k3[3] = {1.4, 0.8, 0.12} "(W/(m.K))";
  parameter Real C = 2e4 "Heat capacity per area of wall (J/(m2.K))";
  parameter Real Tout = 1 "Outside temperature (K)";
  Real R[3] = resist(d3, k3) "Resistance of each layer (m2.K/W)";
  Real T(start = 0, fixed = true) "Room temperature (K)";
equation
  C * der(T) = (Tout - T) / sum(R);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 36000, Tolerance = 1e-10, Interval = 600));
end FnArrayOut;
