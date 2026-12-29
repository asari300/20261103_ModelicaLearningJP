within ;
model BrokenFnEq
  "Broken on purpose: a function with an equation section (language arrays, L2-2)"
  function double "Twice its argument"
    input Real x;
    output Real y;
  equation
    y = 2 * x;
  end double;
  Real T(start = 0, fixed = true);
equation
  der(T) = double(1 - T);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 10, Tolerance = 1e-10, Interval = 0.1));
end BrokenFnEq;
