within ;
model FnInterp
  "A room that follows an outside temperature given as a table, read by a function that interpolates linearly (language arrays, L2-2)"
  function interp "Linear interpolation of ys over xs, held at the two ends"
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
  parameter Real tt[5] = {0, 3600, 7200, 10800, 14400} "Time of the breakpoints (s)";
  parameter Real To[5] = {0, 1, 1, 0.5, 0.5} "Outside temperature at the breakpoints (K)";
  parameter Real tau = 1800 "Time constant of the room (s)";
  Real T(start = 0, fixed = true) "Room temperature (K)";
equation
  tau * der(T) = interp(time, tt, To) - T;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 14400, Tolerance = 1e-10, Interval = 60));
end FnInterp;
