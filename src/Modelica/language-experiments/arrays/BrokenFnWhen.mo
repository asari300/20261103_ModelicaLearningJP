within ;
model BrokenFnWhen
  "Broken on purpose: a function with a when statement (language arrays, L2-2)"
  function latch "Keeps a value once x has been positive"
    input Real x;
    output Real y;
  algorithm
    y := 0;
    when x > 0 then
      y := 1;
    end when;
  end latch;
  Real T(start = -1, fixed = true);
  Real s;
equation
  der(T) = 1;
  s = latch(T);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 3, Tolerance = 1e-10, Interval = 0.1));
end BrokenFnWhen;
