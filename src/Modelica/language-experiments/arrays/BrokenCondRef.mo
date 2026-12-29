within ;
model BrokenCondRef
  "Broken on purpose: the energy balance of the room reads the conditional component gain outside a connect equation (language arrays, L2-1)"
  connector HeatPort
    Real T "Temperature (K)";
    flow Real Q "Heat flow into the component (W)";
  end HeatPort;
  model Capacitor
    parameter Real C = 1e5 "J/K";
    Real T(start = 0, fixed = true);
    HeatPort p;
  equation
    p.T = T;
    C * der(T) = p.Q;
  end Capacitor;
  model Conductor
    parameter Real G = 50 "W/K";
    HeatPort a;
    HeatPort b;
  equation
    a.Q + b.Q = 0;
    a.Q = G * (a.T - b.T);
  end Conductor;
  model FixedT
    parameter Real Ts = 10;
    HeatPort p;
  equation
    p.T = Ts;
  end FixedT;
  model FixedQ
    parameter Real Qs = 500;
    HeatPort p;
  equation
    p.Q = -Qs;
  end FixedQ;
  parameter Boolean withGain = true "Is the heat source present";
  Capacitor room;
  Conductor wall;
  FixedT outside;
  FixedQ gain if withGain;
  Real Qshow = gain.p.Q "reads the conditional component in an ordinary expression";
equation
  connect(room.p, wall.a);
  connect(wall.b, outside.p);
  connect(gain.p, room.p);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 10000, Tolerance = 1e-10, Interval = 100));
end BrokenCondRef;
