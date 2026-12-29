within ;
model FnHoldSmooth
  "A room held exactly at a smooth schedule: the heat it needs is C times the derivative of the schedule, so a function is differentiated (language arrays, L2-2)"
  function sched "Smooth set-point schedule over one day (K)"
    input Real t "Time (s)";
    output Real y "Set point (K)";
  algorithm
    y := 20 + 3 * sin(6.283185307179586 * t / 86400);
  end sched;
  parameter Real C = 1e5 "Heat capacity of the room (J/K)";
  Real T "Room temperature, equal to the schedule (K)";
  Real Q "Heat the room needs (W)";
equation
  T = sched(time);
  C * der(T) = Q;
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 86400, Tolerance = 1e-10, Interval = 600));
end FnHoldSmooth;
