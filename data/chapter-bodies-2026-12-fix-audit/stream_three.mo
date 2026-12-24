// S200: stream variables in a connection set of three connectors (OpenModelica, run on 2026-12-24).
connector PotFlow
  Real p;
  flow Real m;
end PotFlow;
connector PotFlowStream
  Real p;
  flow Real m;
  stream Real h;
end PotFlowStream;
model A1
  PotFlow c;
equation
  c.p = 1;
end A1;
model B1
  PotFlow c;
equation
  c.m = 0.5;
end B1;
model D1
  PotFlow c;
equation
  c.m = -0.25;
end D1;
model A2
  PotFlowStream c;
equation
  c.p = 1;
  c.h = 5;
end A2;
model B2
  PotFlowStream c;
equation
  c.m = 0.5;
  c.h = 6;
end B2;
model D2
  PotFlowStream c;
equation
  c.m = -0.25;
  c.h = 7;
end D2;
model Three1
  A1 a;
  B1 b;
  D1 d;
equation
  connect(a.c, b.c);
  connect(b.c, d.c);
end Three1;
model Three2
  A2 a;
  B2 b;
  D2 d;
equation
  connect(a.c, b.c);
  connect(b.c, d.c);
end Three2;
model Three2In
  // inStream of the mixing point is an expression, not an extra equation
  A2 a;
  B2 b;
  D2 d;
  Real hin = inStream(a.c.h);
equation
  connect(a.c, b.c);
  connect(b.c, d.c);
end Three2In;
