within ;
package BrokenConstrainedAccess
  "Broken on purpose: the model reads k of a wall whose constraining type Layer has no k, and the default wall Plain has none either (language names, L2-4)"
  model Site "Outside condition of a building"
    parameter Real Tout = 0;
  end Site;

  partial model Layer "Constraining type of a wall"
    parameter Real G = 50 "W/K";
    input Real Ta;
    input Real Tb;
    Real Q;
  end Layer;

  model Plain
    extends Layer;
  equation
    Q = G * (Ta - Tb);
  end Plain;

  model Insulated
    extends Layer;
    parameter Real k = 0.5;
  equation
    Q = k * G * (Ta - Tb);
  end Insulated;
  model Room
    outer Site site;
    parameter Real C = 1e5 "J/K";
    replaceable Plain wall constrainedby Layer;
    Real T(start = 0, fixed = true);
  equation
    wall.Ta = T;
    wall.Tb = site.Tout;
    C * der(T) = -wall.Q;
  end Room;

  model Use
    inner Site site(Tout = 10);
    Room room;
    Real kShown = room.wall.k "k is in Insulated only";
    annotation(experiment(StartTime = 0, StopTime = 10000, Tolerance = 1e-10, Interval = 100));
  end Use;

  model UseInsulated
    inner Site site(Tout = 10);
    Room room(redeclare Insulated wall);
    Real kShown = room.wall.k "the same read is accepted when the wall is Insulated";
    Real IkShown(start = 0, fixed = true) "integral of kShown over the 1 s run: its end value is kShown";
  equation
    der(IkShown) = kShown;
    annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
  end UseInsulated;
  annotation(uses(Modelica(version = "4.1.0")));
end BrokenConstrainedAccess;
