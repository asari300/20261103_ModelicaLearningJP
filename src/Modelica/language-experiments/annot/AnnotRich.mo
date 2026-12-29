within ;
model AnnotRich
  "Same equations as AnnotPlain, with the annotations that do not change an equation: Documentation, Icon, Placement, Dialog, choices (language annot, L1-4)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)" annotation(Dialog(group = "Room", tab = "Wall"));
  parameter Real G = 50 "Conductance to the outside (W/K)" annotation(Dialog(group = "Room", enable = useWall));
  parameter Real Tout = 0 "Outside temperature (degC)" annotation(Dialog(group = "Weather"));
  parameter Real Q = 500 "Heater power (W)" annotation(Dialog(group = "Heater"), Placement(transformation(extent = {{-10, -10}, {10, 10}})));
  parameter Boolean useWall = true "Shown only in the dialog" annotation(choices(checkBox = true));
  parameter Integer mode = 1 "Shown only in the dialog" annotation(choices(choice = 1 "one", choice = 2 "two"));
  Real T(start = 0, fixed = true) "Room temperature (degC)";
  Real Qloss "Heat lost to the outside (W)";
equation
  C * der(T) = Q - Qloss;
  Qloss = G * (T - Tout);
  annotation(
    Documentation(info = "<html><p>A room with a heater. The text of this annotation is for people and tools; it is not an equation.</p></html>",
      revisions = "<html><p>2026-12-29: written for the annotation page.</p></html>"),
    Icon(coordinateSystem(extent = {{-100, -100}, {100, 100}}), graphics = {Rectangle(extent = {{-80, 80}, {80, -80}}, lineColor = {0, 0, 0}), Text(extent = {{-60, 20}, {60, -20}}, textString = "room")}),
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end AnnotRich;
