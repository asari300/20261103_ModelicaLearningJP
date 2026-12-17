within ;
package InitExperiments
  "Tiny models for the initialization page of the solver deep dive (L1-9, S156)"

  model Steady "der(y) = 0 as an initial equation: y(0) = 0.5"
    Real y(start = 3);
  equation
    der(y) = -2 * y + 1;
  initial equation
    der(y) = 0;
  end Steady;

  model NoInit "no initial equation, y(start = 3) not fixed"
    Real y(start = 3);
  equation
    der(y) = -2 * y + 1;
  end NoInit;

  model Over "fixed start and an initial equation: one equation too many"
    Real y(start = 3, fixed = true);
  equation
    der(y) = -2 * y + 1;
  initial equation
    der(y) = 0;
  end Over;

  model Under "two states, one initial equation: one too few"
    Real a(start = 1);
    Real b(start = 2);
  equation
    der(a) = -a + b;
    der(b) = -2 * b;
  initial equation
    der(a) = 0;
  end Under;

  model Heater "steady-state initialization of a room with a saturating heater (start value T0)"
    parameter Real T0 = 0 "start value of T";
    Real T(start = T0);
  equation
    der(T) = -1 * T + 10 * tanh(50 * (5 - T));
  initial equation
    der(T) = 0;
  end Heater;

  model Dae "x' = -x + z, 0 = x + z - 1, z(start = 0.5)"
    Real x(start = 1, fixed = true);
    Real z(start = 0.5);
  equation
    der(x) = -x + z;
    0 = x + z - 1;
  end Dae;
end InitExperiments;
