within ;
model BrokenFnInput
  "Broken on purpose: a function that assigns to its input (language arrays, L2-2)"
  function clip "Limits x from below at zero"
    input Real x;
    output Real y;
  algorithm
    if x < 0 then
      x := 0;
    end if;
    y := x;
  end clip;
  Real T(start = 0, fixed = true);
equation
  der(T) = clip(1 - T);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 10, Tolerance = 1e-10, Interval = 0.1));
end BrokenFnInput;
