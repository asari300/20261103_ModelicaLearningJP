model Decay
  parameter Real k(unit="1/s") = 0.1;
  Real x(start=1, fixed=true);
equation
  der(x) = -k*x;
end Decay;
