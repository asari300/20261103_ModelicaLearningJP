within ;
model LayerTable
  "Three wall layers as a table of records indexed by an enumeration; each layer is one lumped node (language arrays, L1-2)"
  type Material = enumeration(Concrete "Concrete", Brick "Brick", Wood "Wood");
  type Conductivity = Real(final quantity = "ThermalConductivity", final unit = "W/(m.K)", min = 0);
  record Layer "Properties of one wall layer"
    parameter Conductivity k "Thermal conductivity";
    parameter Real rho(min = 0, unit = "kg/m3") "Density";
    parameter Real c(min = 0, unit = "J/(kg.K)") "Specific heat";
    parameter Real d(min = 0, unit = "m") = 0.1 "Thickness";
  end Layer;
  parameter Layer lib[Material] = {Layer(k = 1.4, rho = 2240, c = 840), Layer(k = 0.8, rho = 1800, c = 840), Layer(k = 0.12, rho = 500, c = 1600, d = 0.1)} "Table indexed by Material";
  parameter Real Tout = 1 "Outside temperature seen by every layer (K)";
  Real T[Material](each start = 0, each fixed = true) "Node temperature of each layer (K)";
equation
  for m in Material loop
    lib[m].rho * lib[m].c * lib[m].d * der(T[m]) = lib[m].k / lib[m].d * (Tout - T[m]);
  end for;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 36000, Tolerance = 1e-10, Interval = 600));
end LayerTable;
