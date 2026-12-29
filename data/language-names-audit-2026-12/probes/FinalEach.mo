within ;
package FinalEach
  "Audit probe: redeclare final each (the grammar says redeclare each final)"
  model Site "Outside condition"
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
    parameter Real C = 1e5;
    replaceable Plain wall constrainedby Layer;
    Real T(start = 0, fixed = true);
  equation
    wall.Ta = T;
    wall.Tb = site.Tout;
    C * der(T) = -wall.Q;
  end Room;

  model Use
    inner Site site(Tout = 10);
    Room rooms[2](redeclare final each Insulated wall);
    annotation(experiment(StartTime = 0, StopTime = 10000, Tolerance = 1e-10, Interval = 100));
  end Use;
end FinalEach;
