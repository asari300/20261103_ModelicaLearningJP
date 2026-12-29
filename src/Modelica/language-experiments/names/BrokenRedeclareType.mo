within ;
package BrokenRedeclareType
  "Broken on purpose: the wall is replaced by a model that is not a subtype of the constraining type Layer (language names, L2-4)"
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

  model Leaky "has G, Ta and Tb but no Q: not a subtype of Layer"
    parameter Real G = 50;
    input Real Ta;
    input Real Tb;
  end Leaky;

  model Use
    inner Site site(Tout = 10);
    Room room(redeclare Leaky wall);
    annotation(experiment(StartTime = 0, StopTime = 10000, Tolerance = 1e-10, Interval = 100));
  end Use;
  annotation(uses(Modelica(version = "4.1.0")));
end BrokenRedeclareType;
