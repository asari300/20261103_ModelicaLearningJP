within ;
model BrokenFnDer
  "Broken on purpose: a function that calls der (language arrays, L2-2)"
  function slope "Rate of change of its argument"
    input Real x;
    output Real y;
  algorithm
    y := der(x);
  end slope;
  Real T(start = 0, fixed = true);
  Real s;
equation
  der(T) = 1 - T;
  s = slope(T);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 10, Tolerance = 1e-10, Interval = 0.1));
end BrokenFnDer;
