within ;
model FnWallG
  "Two rooms follow the outside temperature through walls whose conductance a function computes from a table of layers (language arrays, L2-2)"
  function wallG "Conductance per area of layers in series (W/(m2.K))"
    input Real d[:] "Thickness of each layer (m)";
    input Real k[:] "Conductivity of each layer (W/(m.K))";
    output Real G "Conductance of the wall (W/(m2.K))";
  protected
    Real R "Thermal resistance, the sum of d/k (m2.K/W)";
  algorithm
    R := 0;
    for i in 1:size(d, 1) loop
      R := R + d[i] / k[i];
    end for;
    G := 1 / R;
  end wallG;
  parameter Real d3[3] = {0.1, 0.1, 0.05} "Three layers (m)";
  parameter Real k3[3] = {1.4, 0.8, 0.12} "(W/(m.K))";
  parameter Real d2[2] = {0.1, 0.1} "The first two layers only (m)";
  parameter Real k2[2] = {1.4, 0.8} "(W/(m.K))";
  parameter Real C = 2e4 "Heat capacity per area of wall (J/(m2.K))";
  parameter Real Tout = 1 "Outside temperature (K)";
  Real T3(start = 0, fixed = true) "Room behind the three-layer wall (K)";
  Real T2(start = 0, fixed = true) "Room behind the two-layer wall (K)";
equation
  C * der(T3) = wallG(d3, k3) * (Tout - T3);
  C * der(T2) = wallG(d2, k2) * (Tout - T2);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 36000, Tolerance = 1e-10, Interval = 600));
end FnWallG;
