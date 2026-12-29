within ;
model BrokenDoc
  "AnnotPlain with a Documentation string that has an unescaped quotation mark in a link: a syntax error (language annot, L3-4)"
  parameter Real C = 2e5 "Heat capacity of the room (J/K)";
  parameter Real G = 50 "Conductance to the outside (W/K)";
  parameter Real Tout = 0 "Outside temperature (degC)";
  parameter Real Q = 500 "Heater power (W)";
  Real T(start = 0, fixed = true) "Room temperature (degC)";
  Real Qloss "Heat lost to the outside (W)";
equation
  C * der(T) = Q - Qloss;
  Qloss = G * (T - Tout);
  annotation(
    Documentation(info = "<html><p>Read the <a href="modelica://DocPkg.UsersGuide.Overview">overview</a>.</p></html>"),
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end BrokenDoc;
