within ;
model BrokenEnumIndex
  "Broken on purpose: a table indexed by an enumeration is read with an Integer index (language arrays, L1-2)"
  type Material = enumeration(Concrete, Brick, Wood);
  parameter Real k[Material] = {1.4, 0.8, 0.12};
  Real y = k[2];
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end BrokenEnumIndex;
