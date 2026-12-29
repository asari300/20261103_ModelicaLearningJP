within ;
package BrokenInnerType
  "Broken on purpose: the inner has a type that is not a subtype of the outer Site (language names, L2-4)"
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

  model Weather "does not extend Site and has no Tout"
    parameter Real Text = 10;
  end Weather;

  model Use
    inner Weather site;
    Room room;
    annotation(experiment(StartTime = 0, StopTime = 10000, Tolerance = 1e-10, Interval = 100));
  end Use;
  annotation(uses(Modelica(version = "4.1.0")));
end BrokenInnerType;
