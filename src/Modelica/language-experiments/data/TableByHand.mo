within ;
model TableByHand
  "The same room as TableRoom, with the table read by a function written in Modelica: linear between the rows, held outside (language data, L2-11)"
  function interp "Linear interpolation of ys over xs, held at the two ends (the function of FnInterp in the arrays share)"
    input Real x "Argument";
    input Real xs[:] "Increasing breakpoints";
    input Real ys[:] "Values at the breakpoints";
    output Real y "Interpolated value";
  protected
    Integer n = size(xs, 1);
  algorithm
    if x <= xs[1] then
      y := ys[1];
    elseif x >= xs[n] then
      y := ys[n];
    else
      y := ys[1];
      for i in 1:n - 1 loop
        if x >= xs[i] and x < xs[i + 1] then
          y := ys[i] + (ys[i + 1] - ys[i]) * (x - xs[i]) / (xs[i + 1] - xs[i]);
        end if;
      end for;
    end if;
  end interp;
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real T0 = 10 "Room temperature at the start (degC)";
  parameter Real tt[6] = {0, 3600, 7200, 10800, 14400, 18000} "Time of the rows (s)";
  parameter Real To[6] = {10, 4, 8, 8, 0, 6} "Outside temperature at the rows (degC)";
  parameter Real Qs[6] = {0, 600, 600, 0, 0, 300} "Heater power at the rows (W)";
  Real T(start = T0, fixed = true) "Room temperature (degC)";
  Real Tout = interp(time, tt, To) "Outside temperature (degC)";
  Real Q = interp(time, tt, Qs) "Heater power (W)";
equation
  C * der(T) = Q + G * (Tout - T);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 18000, Tolerance = 1e-10, Interval = 100));
end TableByHand;
