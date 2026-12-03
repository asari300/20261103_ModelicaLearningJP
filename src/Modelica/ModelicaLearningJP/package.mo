within ;
package ModelicaLearningJP
  "Small equation examples; SI units. FluidCircuit uses MSL 4.1.0."
  model RC
    parameter Real R(unit="Ohm")=1;
    parameter Real C(unit="F")=1;
    parameter Real V(unit="V")=1;
    Real v(unit="V", start=0, fixed=true);
  equation
    C*der(v)=(V-v)/R;
    annotation(experiment(StopTime=5));
  end RC;

  model SpringMass
    parameter Real m(unit="kg")=1;
    parameter Real k(unit="N/m")=1;
    parameter Real d(unit="N.s/m")=0.1;
    Real x(unit="m", start=1, fixed=true);
    Real v(unit="m/s", start=0, fixed=true);
  equation
    der(x)=v;
    m*der(v)=-k*x-d*v;
    annotation(experiment(StopTime=20));
  end SpringMass;

  model HeatCapacity
    parameter Real C(unit="J/K")=1000;
    parameter Real G(unit="W/K")=10;
    parameter Real TOut(unit="K")=293.15;
    Real T(unit="K", start=283.15, fixed=true);
  equation
    C*der(T)=G*(TOut-T);
    annotation(experiment(StopTime=600));
  end HeatCapacity;

  model RoomControl
    parameter Real C(unit="J/K")=1e6;
    parameter Real G(unit="W/K")=100;
    parameter Real TOut(unit="K")=278.15;
    parameter Real QMax(unit="W")=3000;
    parameter Real setpoint(unit="K")=293.15;
    Real T(unit="K", start=290.15, fixed=true);
    discrete Boolean heater(start=false, fixed=true);
  equation
    when {initial(), T < setpoint-0.5, T > setpoint+0.5} then
      heater = if initial() then T < setpoint else if T < setpoint-0.5 then true else false;
    end when;
    C*der(T)=G*(TOut-T)+(if heater then QMax else 0);
    annotation(experiment(StopTime=86400));
  end RoomControl;

  model FluidCircuit
    "MSL incompressible water circuit; physical component example"
    replaceable package Medium = Modelica.Media.Water.ConstantPropertyLiquidWater;
    inner Modelica.Fluid.System system;
    Modelica.Fluid.Sources.Boundary_pT source(redeclare package Medium=Medium, nPorts=1, p=200000, T=293.15);
    Modelica.Fluid.Sources.Boundary_pT sink(redeclare package Medium=Medium, nPorts=1, p=100000, T=293.15);
    Modelica.Fluid.Pipes.StaticPipe pipe(redeclare package Medium=Medium, length=10, diameter=0.05);
  equation
    connect(source.ports[1], pipe.port_a);
    connect(pipe.port_b, sink.ports[1]);
    annotation(experiment(StopTime=10));
  end FluidCircuit;
  model RCComponents "MSL electrical components; compare with RC"
    Modelica.Electrical.Analog.Sources.ConstantVoltage source(V=1);
    Modelica.Electrical.Analog.Basic.Resistor resistor(R=1);
    Modelica.Electrical.Analog.Basic.Capacitor capacitor(C=1, v(start=0, fixed=true));
    Modelica.Electrical.Analog.Basic.Ground ground;
  equation
    connect(source.p, resistor.p);
    connect(resistor.n, capacitor.p);
    connect(capacitor.n, source.n);
    connect(source.n, ground.p);
    annotation(experiment(StopTime=5));
  end RCComponents;

  model SpringMassComponents "MSL translational parts; compare with SpringMass"
    Modelica.Mechanics.Translational.Components.Fixed fixed;
    Modelica.Mechanics.Translational.Components.Spring spring(c=1);
    Modelica.Mechanics.Translational.Components.Damper damper(d=0.1);
    Modelica.Mechanics.Translational.Components.Mass mass(m=1, s(start=1, fixed=true), v(start=0, fixed=true));
  equation
    connect(fixed.flange, spring.flange_a);
    connect(fixed.flange, damper.flange_a);
    connect(spring.flange_b, mass.flange_a);
    connect(damper.flange_b, mass.flange_a);
    annotation(experiment(StopTime=20));
  end SpringMassComponents;

  model HeatCapacityComponents "MSL thermal parts; compare with HeatCapacity"
    Modelica.Thermal.HeatTransfer.Sources.FixedTemperature ambient(T=293.15);
    Modelica.Thermal.HeatTransfer.Components.ThermalConductor conductor(G=10);
    Modelica.Thermal.HeatTransfer.Components.HeatCapacitor capacity(C=1000, T(start=283.15, fixed=true));
  equation
    connect(ambient.port, conductor.port_a);
    connect(conductor.port_b, capacity.port);
    annotation(experiment(StopTime=600));
  end HeatCapacityComponents;
  annotation(uses(Modelica(version="4.1.0")));
end ModelicaLearningJP;
