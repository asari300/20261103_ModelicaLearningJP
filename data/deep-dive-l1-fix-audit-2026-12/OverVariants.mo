package Ov
  model O0 "start 0.5 exactly (consistent)"
    Real y(start = 0.5, fixed = true);
  equation
    der(y) = -2 * y + 1;
  initial equation
    der(y) = 0;
  end O0;
  model O9 "start 0.5 + 1e-9"
    Real y(start = 0.500000001, fixed = true);
  equation
    der(y) = -2 * y + 1;
  initial equation
    der(y) = 0;
  end O9;
  model O6 "start 0.5 + 1e-6"
    Real y(start = 0.500001, fixed = true);
  equation
    der(y) = -2 * y + 1;
  initial equation
    der(y) = 0;
  end O6;
  model O4 "start 0.5 + 1e-4"
    Real y(start = 0.5001, fixed = true);
  equation
    der(y) = -2 * y + 1;
  initial equation
    der(y) = 0;
  end O4;
  model O2 "start 0.5 + 1e-2"
    Real y(start = 0.51, fixed = true);
  equation
    der(y) = -2 * y + 1;
  initial equation
    der(y) = 0;
  end O2;
  model T2 "two states, consistent over-specification (a second initial equation x2 = 0)"
    Real x1(start = 0, fixed = true);
    Real x2(start = 0, fixed = true);
  equation
    der(x1) = -x1 + x2;
    der(x2) = -2 * x2;
  initial equation
    der(x1) = 0;
  end T2;
  model T2bad "two states, contradicting (x2 start 1, der(x1) = 0 needs x1 = x2 = 1 but x1 fixed 0)"
    Real x1(start = 0, fixed = true);
    Real x2(start = 1, fixed = true);
  equation
    der(x1) = -x1 + x2;
    der(x2) = -2 * x2;
  initial equation
    der(x1) = 0;
  end T2bad;
end Ov;
