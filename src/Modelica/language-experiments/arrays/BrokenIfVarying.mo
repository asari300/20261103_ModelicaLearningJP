within ;
model BrokenIfVarying
  "Broken on purpose: an if equation whose condition varies with time has one equation in one branch and two in the other (language arrays, L2-1)"
  Real x(start = 0, fixed = true);
  Real y;
equation
  if x > 0.5 then
    der(x) = -1;
    y = 1;
  else
    der(x) = 1;
  end if;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 10, Tolerance = 1e-10, Interval = 1));
end BrokenIfVarying;
