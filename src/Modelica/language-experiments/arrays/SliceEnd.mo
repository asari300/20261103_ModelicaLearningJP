within ;
model SliceEnd
  "The keyword end inside a subscript is the size of that dimension (language arrays, L2-1)"
  parameter Real tab[3, 2] = [1.4, 2240; 0.8, 1800; 0.12, 500];
  Real tail[2] = tab[2:end, 1] "end is 3";
  Real lastRho = tab[end, 2] "the last row, second column";
  Real shifted[2] = tab[1:end - 1, 1] "rows 1 to 2";
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end SliceEnd;
