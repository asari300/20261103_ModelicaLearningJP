within ;
model FnHoldExt
  "A warm-up step read through an external C function (the libm erf) with no derivative annotation (language arrays, L2-2)"
  pure function erfC "Error function, computed by the C library"
    input Real x;
    output Real y;
    external "C" y = erf(x);
  end erfC;
  parameter Real C = 1e5 "Heat capacity of the room (J/K)";
  Real T "Room temperature, equal to the schedule (K)";
  Real Q "Heat the room needs (W)";
equation
  T = 20 + 2 * erfC((time - 7200) / 3600);
  C * der(T) = Q;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 14400, Tolerance = 1e-10, Interval = 60));
end FnHoldExt;
