within ;
model WarnFnImpure
  "A pure function calls an impure one: a warning, not an error (language arrays, L2-2)"
  impure function counter "Impure by declaration"
    input Real x;
    output Real y;
  algorithm
    y := x;
  end counter;
  function viaCounter "Declared pure by default"
    input Real x;
    output Real y;
  algorithm
    y := counter(x);
  end viaCounter;
  Real T(start = 0, fixed = true);
equation
  der(T) = viaCounter(1 - T);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 10, Tolerance = 1e-10, Interval = 0.1));
end WarnFnImpure;
