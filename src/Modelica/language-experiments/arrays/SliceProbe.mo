within ;
model SliceProbe
  "Slices of a 3 x 2 table of layer properties, read through array variables (language arrays, L2-1)"
  parameter Real tab[3, 2] = [1.4, 2240; 0.8, 1800; 0.12, 500] "k (W/(m.K)) and rho (kg/m3) of concrete, brick, wood";
  Real col[3] = tab[:, 1] "the first column";
  Real row[2] = tab[2, :] "the second row";
  Real tail[2] = tab[2:3, 1] "rows 2 to 3 of the first column";
  Real sCol = sum(col);
  Real sTail = sum(tail);
  Integer nRows = size(tab, 1);
  Integer nCols = size(tab, 2);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end SliceProbe;
