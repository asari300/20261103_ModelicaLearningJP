function twice
  input Real x;
  output Real y;
algorithm
  y := 2*x;
end twice;

model UseTwice
  Real x(start=1, fixed=true);
  Real y;
equation
  der(x) = -x;
  y = twice(x);
end UseTwice;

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
model Consumer
  replaceable model Heat = SmallSource constrainedby Source;
  Heat heater;
end Consumer;
model Variant
  Consumer c(redeclare model Heat = LargeSource);
end Variant;

model RCNoGround
  Modelica.Electrical.Analog.Sources.ConstantVoltage source(V=1);
  Modelica.Electrical.Analog.Basic.Resistor resistor(R=1);
  Modelica.Electrical.Analog.Basic.Capacitor capacitor(C=1, v(start=0, fixed=true));
equation
  connect(source.p, resistor.p);
  connect(resistor.n, capacitor.p);
  connect(capacitor.n, source.n);
end RCNoGround;

model ThreePins
  Modelica.Electrical.Analog.Interfaces.PositivePin a;
  Modelica.Electrical.Analog.Interfaces.PositivePin b;
  Modelica.Electrical.Analog.Interfaces.PositivePin c;
equation
  connect(a, b);
  connect(b, c);
end ThreePins;
