within ;
package BrokenOuterMod
  "Broken on purpose: the outer declaration of site has a modification (language names, L2-4)"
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
    outer Site site(Tout = 5) "an outer declaration must not have a modification";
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
    annotation(experiment(StartTime = 0, StopTime = 10000, Tolerance = 1e-10, Interval = 100));
  end Use;
  annotation(uses(Modelica(version = "4.1.0")));
end BrokenOuterMod;
