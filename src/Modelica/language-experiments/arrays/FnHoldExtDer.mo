within ;
model FnHoldExtDer
  "The same external function with a derivative annotation that names a Modelica function for its derivative (language arrays, L2-2)"
  pure function erfC "Error function, computed by the C library"
    input Real x;
    output Real y;
    external "C" y = erf(x);
    annotation(derivative = erfC_der);
  end erfC;
  function erfC_der "Derivative of erfC"
    input Real x;
    input Real der_x "Derivative of x";
    output Real der_y;
  algorithm
    der_y := 1.1283791670955126 * exp(-x * x) * der_x;
  end erfC_der;
  parameter Real C = 1e5 "Heat capacity of the room (J/K)";
  Real T "Room temperature, equal to the schedule (K)";
  Real Q "Heat the room needs (W)";
equation
  T = 20 + 2 * erfC((time - 7200) / 3600);
  C * der(T) = Q;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 14400, Tolerance = 1e-10, Interval = 60));
end FnHoldExtDer;
