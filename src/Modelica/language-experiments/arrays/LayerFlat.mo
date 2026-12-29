within ;
model LayerFlat
  "The same three lumped layers with plain scalar parameters and one equation each, no record, no enumeration (language arrays, L1-2)"
  parameter Real kC = 1.4;
  parameter Real rhoC = 2240;
  parameter Real cC = 840;
  parameter Real kB = 0.8;
  parameter Real rhoB = 1800;
  parameter Real cB = 840;
  parameter Real kW = 0.12;
  parameter Real rhoW = 500;
  parameter Real cW = 1600;
  parameter Real d = 0.1;
  parameter Real Tout = 1;
  Real TC(start = 0, fixed = true);
  Real TB(start = 0, fixed = true);
  Real TW(start = 0, fixed = true);
equation
  rhoC * cC * d * der(TC) = kC / d * (Tout - TC);
  rhoB * cB * d * der(TB) = kB / d * (Tout - TB);
  rhoW * cW * d * der(TW) = kW / d * (Tout - TW);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 36000, Tolerance = 1e-10, Interval = 600));
end LayerFlat;
