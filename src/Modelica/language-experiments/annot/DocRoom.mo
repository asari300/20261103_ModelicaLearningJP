within ;
model DocRoom
  "The room of AnnotPlain with a Documentation annotation written for people: info and revisions as HTML (language annot, L3-4)"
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
    Documentation(info = "<html>
<h4>Room with a heater</h4>
<p>The room is warmed by a heater of <code>Q</code> watts and loses heat to the outside through the conductance <code>G</code>.</p>
<ul>
<li>The temperature <code>T</code> starts at 0 degC.</li>
<li>The heat loss is <code>Qloss = G (T - Tout)</code>.</li>
<li>The final temperature is <code>Q / G</code>.</li>
</ul>
<p>Read the <a href=\"modelica://DocPkg.UsersGuide.Overview\">overview</a> of the package. The quotation marks of a link are written with a backslash.</p>
</html>",
      revisions = "<html><ul><li><b>2026-12-29</b> written for the Documentation page</li></ul></html>"),
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200));
end DocRoom;
