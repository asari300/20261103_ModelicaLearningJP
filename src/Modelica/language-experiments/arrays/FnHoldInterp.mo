within ;
model FnHoldInterp
  "The room held at a table schedule read by a looping interpolation function without a derivative annotation (language arrays, L2-2)"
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
  parameter Real Ts[5] = {18, 18, 22, 22, 20} "Set point at the breakpoints (K)";
  parameter Real C = 1e5 "Heat capacity of the room (J/K)";
  Real T "Room temperature, equal to the table (K)";
  Real Q "Heat the room needs (W)";
equation
  T = interp(time, tt, Ts);
  C * der(T) = Q;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 14400, Tolerance = 1e-10, Interval = 60));
end FnHoldInterp;
