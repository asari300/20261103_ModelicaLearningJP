within ;
model BrokenFnTime
  "Broken on purpose: a function that reads time (language arrays, L2-2)"
  function stamp "Returns time"
    input Real x;
    output Real y;
  algorithm
    y := x + time;
  end stamp;
  Real T(start = 0, fixed = true);
equation
  der(T) = stamp(0) - T;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 10, Tolerance = 1e-10, Interval = 0.1));
end BrokenFnTime;
