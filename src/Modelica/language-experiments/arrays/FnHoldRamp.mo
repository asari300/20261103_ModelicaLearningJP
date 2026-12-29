within ;
model FnHoldRamp
  "The same room held at a set-back ramp; the function has a derivative annotation that names its derivative (language arrays, L2-2)"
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
    annotation(derivative = ramp_der);
  end ramp;
  function ramp_der "Derivative of ramp with respect to its argument (K/s)"
    input Real t "Time (s)";
    input Real der_t "Derivative of t";
    output Real der_y "Derivative of the set point";
  algorithm
    if t <= 3600 or t >= 7200 then
      der_y := 0;
    else
      der_y := 4 / 3600 * der_t;
    end if;
  end ramp_der;
  parameter Real C = 1e5 "Heat capacity of the room (J/K)";
  Real T "Room temperature, equal to the set point (K)";
  Real Q "Heat the room needs (W)";
equation
  T = ramp(time);
  C * der(T) = Q;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 10800, Tolerance = 1e-10, Interval = 60));
end FnHoldRamp;
