within ;
model BrokenEnumCompare
  "Broken on purpose: an enumeration value is compared with an Integer (language arrays, L1-2)"
  type Material = enumeration(Concrete, Brick, Wood);
  parameter Material mat = Material.Brick;
  Real y = if mat == 2 then 1 else 0;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end BrokenEnumCompare;
