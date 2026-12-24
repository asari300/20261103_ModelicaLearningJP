// S197: small models that check the explanations of chapters 03, 04 and 06 (OpenModelica, run on 2026-12-23).
// Initial conditions (chapter 03): a state with start but no fixed; fixed plus a consistent initial equation; fixed plus a contradicting one.
model NoFixed
  Real x(start=1);
equation
  der(x) = -x;
end NoFixed;
model OverConsistent
  Real x(start=1, fixed=true);
initial equation
  x = 1;
equation
  der(x) = -x;
end OverConsistent;
model OverInconsistent
  Real x(start=1, fixed=true);
initial equation
  x = 2;
equation
  der(x) = -x;
end OverInconsistent;
// redeclare of an element that is not replaceable (chapter 06)
partial model Source
  Real q(unit="W");
end Source;
model SmallSource
  extends Source;
  parameter Real power(unit="W")=100;
equation
  q=power;
end SmallSource;
model LargeSource
  extends Source;
  parameter Real power(unit="W")=200;
equation
  q=power;
end LargeSource;
model ConsumerFixedType
  model Heat = SmallSource;
  Heat heater;
end ConsumerFixedType;
model RedeclareNotReplaceable
  ConsumerFixedType c(redeclare model Heat = LargeSource);
end RedeclareNotReplaceable;
// stream variables in a connection (chapter 04): the stream variable gets no equation from connect
connector PotFlow
  Real p;
  flow Real m;
end PotFlow;
connector PotFlowStream
  Real p;
  flow Real m;
  stream Real h;
end PotFlowStream;
model SrcPF
  PotFlow c;
equation
  c.p = 1;
end SrcPF;
model SnkPF
  PotFlow c;
equation
  c.m = 0.5;
end SnkPF;
model SrcPFS
  PotFlowStream c;
equation
  c.p = 1;
  c.h = 5;
end SrcPFS;
model SnkPFS
  PotFlowStream c;
equation
  c.m = 0.5;
  c.h = 6;
end SnkPFS;
model NetWithoutStream
  SrcPF a;
  SnkPF b;
equation
  connect(a.c, b.c);
end NetWithoutStream;
model NetWithStream
  SrcPFS a;
  SnkPFS b;
equation
  connect(a.c, b.c);
end NetWithStream;
