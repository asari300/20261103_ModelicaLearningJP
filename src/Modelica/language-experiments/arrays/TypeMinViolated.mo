within ;
model TypeMinViolated
  "Not an error for omc: a parameter below the min of its type alias, and a start value below a min (language arrays, L1-2)"
  type Conductivity = Real(final quantity = "ThermalConductivity", final unit = "W/(m.K)", min = 0);
  parameter Conductivity k = -1.4 "below min = 0";
  Real y = k;
  Real x(start = -1, min = 0, fixed = true) "start below min";
equation
  der(x) = 0;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end TypeMinViolated;
