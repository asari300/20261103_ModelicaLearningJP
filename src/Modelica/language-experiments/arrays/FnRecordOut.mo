within ;
model FnRecordOut
  "A function that returns a record, built with the record constructor inside the function (language arrays, L2-2)"
  record Layer "Properties of one wall layer"
    Real k "Thermal conductivity (W/(m.K))";
    Real rho "Density (kg/m3)";
    Real c "Specific heat (J/(kg.K))";
    Real d "Thickness (m)";
  end Layer;
  function layerGC "Conductance and heat capacity per area of one layer"
    input Layer lay;
    output Real G "W/(m2.K)";
    output Real C "J/(m2.K)";
  algorithm
    G := lay.k / lay.d;
    C := lay.rho * lay.c * lay.d;
  end layerGC;
  function halved "The same layer at half the thickness"
    input Layer lay;
    output Layer half;
  algorithm
    half := Layer(k = lay.k, rho = lay.rho, c = lay.c, d = lay.d / 2);
  end halved;
  parameter Layer concrete = Layer(k = 1.4, rho = 2240, c = 840, d = 0.1) "Record constructor call";
  parameter Layer thin = halved(concrete) "Record returned by a function";
  parameter Real Tout = 1 "Outside temperature (K)";
  Real G "Conductance of the concrete layer (W/(m2.K))";
  Real C "Heat capacity of the concrete layer (J/(m2.K))";
  Real Gt "Conductance of the thin layer (W/(m2.K))";
  Real Ct "Heat capacity of the thin layer (J/(m2.K))";
  Real T(start = 0, fixed = true) "Concrete layer (K)";
  Real Tt(start = 0, fixed = true) "Thin layer (K)";
equation
  (G, C) = layerGC(concrete);
  (Gt, Ct) = layerGC(thin);
  C * der(T) = G * (Tout - T);
  Ct * der(Tt) = Gt * (Tout - Tt);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 36000, Tolerance = 1e-10, Interval = 600));
end FnRecordOut;
