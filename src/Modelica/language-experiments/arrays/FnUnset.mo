within ;
model FnUnset
  "A function whose output is not assigned on every path (language arrays, L2-2)"
  function maybe "Assigns y only for positive x"
    input Real x;
    output Real y;
  algorithm
    if x > 0 then
      y := 2 * x;
    end if;
  end maybe;
  Real T(start = 0, fixed = true) "State (K)";
equation
  der(T) = maybe(1 - T) - T;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 10, Tolerance = 1e-10, Interval = 0.1));
end FnUnset;
