within ;
model EnumProbe
  "Enumeration values: Integer(), the reverse conversion, the order and equality, and the use as an index (language arrays, L1-2)"
  type Material = enumeration(Concrete, Brick, Wood);
  parameter Material m = Material.Brick;
  parameter Real k[Material] = {1.4, 0.8, 0.12};
  Integer idx = Integer(m) "Brick is the 2nd value";
  Integer back = Integer(Material(3)) "Material(3) is Wood";
  Integer earlier = if m < Material.Wood then 1 else 0 "values are ordered as listed";
  Integer isWood = if m == Material.Wood then 1 else 0;
  Real kSel = k[m] "the table is read with the enumeration value";
  Real kSum = sum(k) "sum over the whole enumeration-indexed array";
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end EnumProbe;
