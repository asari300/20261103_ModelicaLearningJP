within ;
model FnHoldNoDer
  "The same room and ramp, but the function has no derivative annotation (language arrays, L2-2)"
  function ramp "Set point: 18 K until 3600 s, a ramp to 22 K at 7200 s, then 22 K (K)"
    input Real t "Time (s)";
    output Real y "Set point (K)";
  algorithm
    if t <= 3600 then
      y := 18;
    elseif t >= 7200 then
      y := 22;
    else
      y := 18 + 4 * (t - 3600) / 3600;
    end if;
  end ramp;
  parameter Real C = 1e5 "Heat capacity of the room (J/K)";
  Real T "Room temperature, equal to the set point (K)";
  Real Q "Heat the room needs (W)";
equation
  T = ramp(time);
  C * der(T) = Q;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 10800, Tolerance = 1e-10, Interval = 60));
end FnHoldNoDer;
