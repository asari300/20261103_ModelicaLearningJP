// S201: L1-9 "more initial conditions are safer". The page's own Over model (fixed start 3 plus der(y) = 0) fails;
// the same model with the start value changed to the steady value 0.5 does not (one variable changed).
package OverCheck
  model Over "the page's model (InitExperiments.Over): fixed start 3 contradicts der(y) = 0"
    Real y(start = 3, fixed = true);
  equation
    der(y) = -2 * y + 1;
  initial equation
    der(y) = 0;
  end Over;

  model OverConsistent "start changed to 0.5: one equation too many, but not contradicting"
    Real y(start = 0.5, fixed = true);
  equation
    der(y) = -2 * y + 1;
  initial equation
    der(y) = 0;
  end OverConsistent;

  model OverTwice "two extra, all consistent: fixed start 0.5, y = 0.5 and der(y) = 0"
    Real y(start = 0.5, fixed = true);
  equation
    der(y) = -2 * y + 1;
  initial equation
    y = 0.5;
    der(y) = 0;
  end OverTwice;
end OverCheck;
