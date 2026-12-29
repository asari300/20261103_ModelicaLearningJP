within ;
model ConnDoubleFix
  "Broken on purpose: a second fixed temperature is connected to the outside end of the wall (language diag, L2-8)"
  connector Port
    Real T "Temperature (degC)";
    flow Real Q "Heat flow into the component (W)";
  end Port;
  model Fix "Holds the temperature of its port"
    parameter Real T0 "Temperature (degC)";
    Port p;
  equation
    p.T = T0;
  end Fix;
  model Cond "Conductance between two ports"
    parameter Real G "Conductance (W/K)";
    Port a, b;
  equation
    a.Q + b.Q = 0;
    a.Q = G * (a.T - b.T);
  end Cond;
  Fix left(T0 = 20) "Inside surface";
  Fix right(T0 = 0) "Outside surface";
  Cond wall(G = 40);
  Fix right2(T0 = 5) "A second outside surface, by mistake";
equation
  connect(left.p, wall.a);
  connect(wall.b, right.p);
  connect(wall.b, right2.p);
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end ConnDoubleFix;
