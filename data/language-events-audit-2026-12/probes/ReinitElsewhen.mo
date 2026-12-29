within ;
model ReinitElsewhen
  "Probe (S265 audit): reinit of the same variable in the when and the elsewhen clause of one when equation (the spec allows it)"
  Real x(start = 0, fixed = true);
  Integer n(start = 0, fixed = true);
equation
  der(x) = 1;
  when x >= 1 then
    reinit(x, 0);
    n = pre(n) + 1;
  elsewhen x >= 2 then
    reinit(x, 0.5);
    n = pre(n) + 10;
  end when;
  annotation(experiment(StartTime = 0, StopTime = 5, Tolerance = 1e-8, Interval = 0.1));
end ReinitElsewhen;
