within ;
package StiffExperiments
  "A stiff nonlinear heat chain for the Radau IIA / Rosenbrock / IMEX page of the solver deep dive (L2-11, S159)"

  model Chain "n = 10 nodes: u_i' = c (u_(i-1) - 2 u_i + u_(i+1)) - kappa u_i^3, hot side 1 on the left, 0 on the right, u(0) = 0"
    parameter Integer n = 10;
    parameter Real c = 200;
    parameter Real kappa = 50;
    Real u[n](each start = 0, each fixed = true);
  equation
    for i in 1:n loop
      der(u[i]) = c * ((if i == 1 then 1.0 else u[i - 1]) - 2 * u[i] + (if i == n then 0.0 else u[i + 1])) - kappa * u[i] ^ 3;
    end for;
  end Chain;
end StiffExperiments;
