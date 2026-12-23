within ;
package OpenCauses
  "Small models that tell the explanations of open items apart in the solver and optimization deep dives (S194)"

  model Robertson "stiff chemical kinetics: the classical three species problem, t in [0, 40]"
    Real y1(start = 1, fixed = true);
    Real y2(start = 0, fixed = true);
    Real y3(start = 0, fixed = true);
  equation
    der(y1) = -0.04 * y1 + 1e4 * y2 * y3;
    der(y2) = 0.04 * y1 - 1e4 * y2 * y3 - 3e7 * y2 ^ 2;
    der(y3) = 3e7 * y2 ^ 2;
  end Robertson;

  model VanDerPol "van der Pol with mu = 50 (stiff on the slow branches), t in [0, 100]"
    parameter Real mu = 50;
    Real x(start = 2, fixed = true);
    Real y(start = 0, fixed = true);
  equation
    der(x) = y;
    der(y) = mu * (1 - x ^ 2) * y - x;
  end VanDerPol;

  model LotkaVolterra "non stiff predator prey, t in [0, 20]"
    Real x(start = 1.5, fixed = true);
    Real y(start = 1, fixed = true);
  equation
    der(x) = x * (1 - y);
    der(y) = y * (x - 1);
  end LotkaVolterra;

  model Linear2 "two decoupled modes lambda = -1 and -1000 (the Stiff2 of the solver experiments in one variable each), t in [0, 5]"
    Real a(start = 1, fixed = true);
    Real b(start = 1, fixed = true);
  equation
    der(a) = -a;
    der(b) = -1000 * b;
  end Linear2;

  // ---- which parameter bindings -override can change (L3-1) ----

  model OverrideMap "y[i] integrates the parameter number i for 1 s, so y[i](1) is its value; the names are the parameters"
    parameter Real a = 2 "plain";
    parameter Real e = 7 "Evaluate" annotation(Evaluate = true);
    constant Real c = 7;
    final parameter Real f = 5 "final";
    parameter Real p1 = 2 * e "binding on an evaluated parameter (the page's g)";
    parameter Real p2 = 2 * 7 "binding that is a literal expression";
    parameter Real p3 = 2 * c "binding on a constant";
    parameter Real p4 = 2 * a "binding on a plain parameter (the page's b)";
    parameter Real p5 = a + e "binding on a plain and an evaluated parameter";
    parameter Real p6 = e "alias of an evaluated parameter";
    parameter Real p7 = 2 * e "as p1, with Evaluate on itself" annotation(Evaluate = true);
    parameter Real p8 = 3 * p1 "binding on p1";
    parameter Real p9 = sin(e) "function of an evaluated parameter";
    parameter Real p10 = 2 * f "binding on a final parameter";
    parameter Real p11 = if e > 5 then 1.0 else 0.0 "condition on an evaluated parameter";
    parameter Real p12 = 2 * p2 "binding on a literal binding";
    parameter Real p13 = 5 "literal, unbound";
    Real y[17](each start = 0, each fixed = true);
  equation
    der(y[1]) = a;
    der(y[2]) = e;
    der(y[3]) = c;
    der(y[4]) = f;
    der(y[5]) = p1;
    der(y[6]) = p2;
    der(y[7]) = p3;
    der(y[8]) = p4;
    der(y[9]) = p5;
    der(y[10]) = p6;
    der(y[11]) = p7;
    der(y[12]) = p8;
    der(y[13]) = p9;
    der(y[14]) = p10;
    der(y[15]) = p11;
    der(y[16]) = p12;
    der(y[17]) = p13;
  end OverrideMap;

  // ---- initialization with a nonlinear steady state (L1-9) ----

  model Cubic "der(y) = y (y - 1) (y + 1) - 0.1 -> three roots; initial equation der(y) = 0; y(start = x0)"
    parameter Real x0 = 0;
    Real y(start = x0);
  equation
    der(y) = y * (y - 1) * (y + 1) - 0.1;
  initial equation
    der(y) = 0;
  end Cubic;

  model Plateau "der(y) = -y + 8 exp(-(y - 4)^2) - 0.5 : flat for large |y|, two roots near 4, start value y(start = x0)"
    parameter Real x0 = 0;
    Real y(start = x0);
  equation
    der(y) = -0.05 * y + 8 * exp(-(y - 4) ^ 2) - 0.5;
  initial equation
    der(y) = 0;
  end Plateau;

  model TwoRooms "two rooms with saturating heaters that also heat each other; start values x0 for both"
    parameter Real x0 = 0;
    Real a(start = x0);
    Real b(start = x0);
  equation
    der(a) = -a + 2 * (b - a) + 10 * tanh(50 * (5 - a));
    der(b) = -b + 2 * (a - b) + 10 * tanh(50 * (3 - b));
  initial equation
    der(a) = 0;
    der(b) = 0;
  end TwoRooms;

  // ---- scope of -ls (L2-10) ----

  model LinLoop "an ODE with a linear algebraic system of n unknowns (tridiagonal, coupled both ways)"
    parameter Integer n = 40;
    Real x(start = 1, fixed = true);
    Real z[n];
  equation
    for i in 1:n loop
      4 * z[i] - (if i > 1 then z[i - 1] else 0) - (if i < n then z[i + 1] else 0) = x;
    end for;
    der(x) = -x + 0.1 * sum(z);
  end LinLoop;

  model ChainOde "a stiff ODE with 200 states and a tridiagonal Jacobian, no algebraic system"
    parameter Integer n = 200;
    Real u[n](each start = 0, each fixed = true);
  equation
    for i in 1:n loop
      der(u[i]) = 200 * ((if i == 1 then 1.0 else u[i - 1]) - 2 * u[i] + (if i == n then 0.0 else u[i + 1]));
    end for;
  end ChainOde;

  model ChainBig "the same chain with 1500 states and a nonlinear term, for the flags that spread the Jacobian over threads (L3-11)"
    parameter Integer n = 1500;
    Real u[n](each start = 0, each fixed = true);
  equation
    for i in 1:n loop
      der(u[i]) = 200 * ((if i == 1 then 1.0 else u[i - 1]) - 2 * u[i] + (if i == n then 0.0 else u[i + 1])) - 50 * u[i] ^ 3;
    end for;
  end ChainBig;
end OpenCauses;
