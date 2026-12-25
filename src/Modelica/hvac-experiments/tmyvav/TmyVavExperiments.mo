within ;
package TmyVavExperiments "ReaderTMY3 and a small air handling system with two VAV branches (hvac deep dive L3-6, L3-7, S235). MSL 4.1.0, Buildings 12.1.2"

  model WeaYear "ReaderTMY3 on a weather file; yearly integrals of the global, direct-normal and diffuse irradiance and of the dry-bulb temperature"
    parameter String filNam = "" "file name (set with a derived class made by loadString)";
    parameter Buildings.BoundaryConditions.Types.SkyTemperatureCalculation calTSky = Buildings.BoundaryConditions.Types.SkyTemperatureCalculation.TemperaturesAndSkyCover;
    Buildings.BoundaryConditions.WeatherData.ReaderTMY3 weaDat(filNam = filNam, calTSky = calTSky);
    Buildings.BoundaryConditions.WeatherData.Bus weaBus;
    Real TDryBul = weaBus.TDryBul "K";
    Real TDewPoi = weaBus.TDewPoi "K";
    Real TBlaSky = weaBus.TBlaSky "K";
    Real TWetBul = weaBus.TWetBul "K";
    Real HGloHor = weaBus.HGloHor "W/m2";
    Real HDirNor = weaBus.HDirNor "W/m2";
    Real HDifHor = weaBus.HDifHor "W/m2";
    Real winSpe = weaBus.winSpe "m/s";
    Real solAlt = weaBus.solAlt "rad";
    Real nOpa = weaBus.nOpa "1";
    Real eGlo(start = 0, fixed = true) "J/m2";
    Real eDir(start = 0, fixed = true) "J/m2";
    Real eDif(start = 0, fixed = true) "J/m2";
    Real eTem(start = 0, fixed = true) "K s";
  equation
    connect(weaDat.weaBus, weaBus);
    der(eGlo) = HGloHor;
    der(eDir) = HDirNor;
    der(eDif) = HDifHor;
    der(eTem) = TDryBul;
    annotation(experiment(StartTime = 0, StopTime = 31536000));
  end WeaYear;

  model WeaSynth "ReaderTMY3 on a synthetic file next to CombiTable1Ds readers of the same file (linear and ContinuousDerivative, with and without the 30 minute shift)"
    parameter String filNam = "";
    Buildings.BoundaryConditions.WeatherData.ReaderTMY3 weaDat(filNam = filNam);
    Buildings.BoundaryConditions.WeatherData.Bus weaBus;
    Modelica.Blocks.Tables.CombiTable1Ds linNo(tableOnFile = true, tableName = "tab1", fileName = filNam, columns = {2, 9}, smoothness = Modelica.Blocks.Types.Smoothness.LinearSegments, verboseRead = false);
    Modelica.Blocks.Tables.CombiTable1Ds linSh(tableOnFile = true, tableName = "tab1", fileName = filNam, columns = {2, 9}, smoothness = Modelica.Blocks.Types.Smoothness.LinearSegments, verboseRead = false);
    Modelica.Blocks.Tables.CombiTable1Ds akiNo(tableOnFile = true, tableName = "tab1", fileName = filNam, columns = {2, 9}, smoothness = Modelica.Blocks.Types.Smoothness.ContinuousDerivative, verboseRead = false);
    Modelica.Blocks.Tables.CombiTable1Ds akiSh(tableOnFile = true, tableName = "tab1", fileName = filNam, columns = {2, 9}, smoothness = Modelica.Blocks.Types.Smoothness.ContinuousDerivative, verboseRead = false);
    Real TDryBul = weaBus.TDryBul "K";
    Real HGloHor = weaBus.HGloHor "W/m2";
    Real HDirNor = weaBus.HDirNor "W/m2";
    Real HDifHor = weaBus.HDifHor "W/m2";
    Real solTim = weaBus.solTim "s";
    Real solAlt = weaBus.solAlt "rad";
    Real solDec = weaBus.solDec "rad";
    Real solHouAng = weaBus.solHouAng "rad";
    Real cloTim = weaBus.cloTim "s";
    Real lat = weaBus.lat "rad";
    Real lon = weaBus.lon "rad";
    Real TBlaSky = weaBus.TBlaSky "K";
  equation
    connect(weaDat.weaBus, weaBus);
    linNo.u = time;
    linSh.u = time + 1800;
    akiNo.u = time;
    akiSh.u = time + 1800;
    annotation(experiment(StartTime = 0, StopTime = 31536000));
  end WeaSynth;

  model WeaSkyHor "WeaYear with the sky temperature from the horizontal infrared irradiation"
    extends WeaYear(calTSky = Buildings.BoundaryConditions.Types.SkyTemperatureCalculation.HorizontalRadiation);
  end WeaSkyHor;

  model WeaPlain "ReaderTMY3 on a synthetic file; all signals of the bus that a user reads first"
    parameter String filNam = "";
    Buildings.BoundaryConditions.WeatherData.ReaderTMY3 weaDat(filNam = filNam);
    Buildings.BoundaryConditions.WeatherData.Bus weaBus;
    Real TDryBul = weaBus.TDryBul "K";
    Real HGloHor = weaBus.HGloHor "W/m2";
  equation
    connect(weaDat.weaBus, weaBus);
    annotation(experiment(StartTime = 0, StopTime = 86400));
  end WeaPlain;

  model DamperOnly "One Buildings exponential damper between two pressure boundaries; the opening goes from 1 to 0 during time = 0..1"
    package Medium = Buildings.Media.Air;
    parameter Real mNom = 0.3 "m_flow_nominal (kg/s)";
    parameter Real dpDam = 40 "dpDamper_nominal (Pa)";
    parameter Real dpFix = 0 "dpFixed_nominal (Pa)";
    parameter Real dpSet = 100 "pressure difference applied (Pa)";
    Buildings.Fluid.Sources.Boundary_pT bouA(redeclare package Medium = Medium, p = 101325 + dpSet, T = 293.15, nPorts = 1);
    Buildings.Fluid.Sources.Boundary_pT bouB(redeclare package Medium = Medium, p = 101325, T = 293.15, nPorts = 1);
    Buildings.Fluid.Actuators.Dampers.Exponential dam(redeclare package Medium = Medium, m_flow_nominal = mNom, dpDamper_nominal = dpDam, dpFixed_nominal = dpFix, use_strokeTime = false, from_dp = true);
    Modelica.Blocks.Sources.RealExpression yIn(y = 1 - time);
    Real m_flow = dam.m_flow;
    Real kDam = dam.kDam;
  equation
    connect(yIn.y, dam.y);
    connect(bouA.ports[1], dam.port_a);
    connect(dam.port_b, bouB.ports[1]);
    annotation(experiment(StartTime = 0, StopTime = 1));
  end DamperOnly;

  partial model VavBase "Outdoor air boundary, fan (nominal values define the curve), cooling coil with a set outlet temperature, duct, two VAV branches (damper, duct, room) ending at ambient pressure"
    package Medium = Buildings.Media.Air;
    parameter Real mBr = 0.3 "design flow of one branch (kg/s)";
    parameter Real fDam = 1 "m_flow_nominal of the dampers = fDam mBr (dpDamper_nominal is kept)";
    parameter Real dpDam = 40 "dpDamper_nominal of a damper (Pa)";
    parameter Real dpBr = 60 "dp_nominal of the duct behind a damper (Pa)";
    parameter Real dpMain = 80 "dp_nominal of the main duct (Pa)";
    parameter Real dpCoil = 50 "dp_nominal of the coil (Pa)";
    parameter Real y1 = 1 "opening of damper 1";
    parameter Real y2 = 1 "opening of damper 2";
    parameter Real TOut = 303.15 "outdoor air (K)";
    parameter Real TSup = 286.15 "coil outlet set point (K)";
    parameter Real q1 = 0 "heat gain of room 1 (W)";
    parameter Real q2 = 0 "heat gain of room 2 (W)";
    parameter Real V = 50 "room volume (m3)";
    Real rhoFan = Medium.density(Medium.setState_pTX(101325, TOut, Medium.X_default)) "air density at the fan inlet";
    Real cpRoom = Medium.specificHeatCapacityCp(Medium.setState_pTX(101325, 295.0, Medium.X_default));
    Real cpSup = Medium.specificHeatCapacityCp(Medium.setState_pTX(101325, TSup, Medium.X_default));
    Buildings.Fluid.Sources.Boundary_pT bouIn(redeclare package Medium = Medium, p = 101325, T = TOut, nPorts = 1);
    replaceable Buildings.Fluid.Movers.Preconfigured.SpeedControlled_y fan(redeclare package Medium = Medium, m_flow_nominal = 2*mBr, dp_nominal = dpCoil + dpMain + dpDam + dpBr, use_riseTime = false, y_start = 1, energyDynamics = Modelica.Fluid.Types.Dynamics.SteadyState) "fan";
    Buildings.Fluid.HeatExchangers.PrescribedOutlet coi(redeclare package Medium = Medium, m_flow_nominal = 2*mBr, dp_nominal = dpCoil, use_TSet = true, use_X_wSet = false, energyDynamics = Modelica.Fluid.Types.Dynamics.SteadyState, TSet = TSup);
    Buildings.Fluid.FixedResistances.PressureDrop duc(redeclare package Medium = Medium, m_flow_nominal = 2*mBr, dp_nominal = dpMain);
    Buildings.Fluid.FixedResistances.Junction jun(redeclare package Medium = Medium, m_flow_nominal = {2*mBr, -mBr, -mBr}, dp_nominal = {0, 0, 0}, energyDynamics = Modelica.Fluid.Types.Dynamics.SteadyState);
    Buildings.Fluid.Actuators.Dampers.Exponential dam1(redeclare package Medium = Medium, m_flow_nominal = fDam*mBr, dpDamper_nominal = dpDam, use_strokeTime = false);
    Buildings.Fluid.Actuators.Dampers.Exponential dam2(redeclare package Medium = Medium, m_flow_nominal = fDam*mBr, dpDamper_nominal = dpDam, use_strokeTime = false);
    Buildings.Fluid.FixedResistances.PressureDrop br1(redeclare package Medium = Medium, m_flow_nominal = mBr, dp_nominal = dpBr);
    Buildings.Fluid.FixedResistances.PressureDrop br2(redeclare package Medium = Medium, m_flow_nominal = mBr, dp_nominal = dpBr);
    Buildings.Fluid.MixingVolumes.MixingVolume room1(redeclare package Medium = Medium, m_flow_nominal = mBr, V = V, nPorts = 2, energyDynamics = Modelica.Fluid.Types.Dynamics.SteadyState, massDynamics = Modelica.Fluid.Types.Dynamics.SteadyState);
    Buildings.Fluid.MixingVolumes.MixingVolume room2(redeclare package Medium = Medium, m_flow_nominal = mBr, V = V, nPorts = 2, energyDynamics = Modelica.Fluid.Types.Dynamics.SteadyState, massDynamics = Modelica.Fluid.Types.Dynamics.SteadyState);
    Buildings.Fluid.Sources.Boundary_pT bouOut1(redeclare package Medium = Medium, p = 101325, T = 293.15, nPorts = 1);
    Buildings.Fluid.Sources.Boundary_pT bouOut2(redeclare package Medium = Medium, p = 101325, T = 293.15, nPorts = 1);
    Modelica.Thermal.HeatTransfer.Sources.PrescribedHeatFlow gain1;
    Modelica.Thermal.HeatTransfer.Sources.PrescribedHeatFlow gain2;
    Modelica.Blocks.Sources.RealExpression qIn1(y = q1);
    Modelica.Blocks.Sources.RealExpression qIn2(y = q2);
    Modelica.Blocks.Sources.RealExpression yDam1(y = y1);
    parameter Boolean sweep = false "damper 2 closes from y2 to y2End, linearly from sweepStart over sweepLen" annotation(Evaluate = true);
    parameter Real y2End = 0.1;
    parameter Real sweepStart = 0;
    parameter Real sweepLen = 1;
    Modelica.Blocks.Sources.RealExpression yDam2(y = if sweep then y2 + (y2End - y2)*min(1, max(0, (time - sweepStart)/sweepLen)) else y2);
    Buildings.Fluid.Sensors.RelativePressure senDp(redeclare package Medium = Medium) "duct static pressure (node minus ambient)";
    Buildings.Fluid.Sources.Boundary_pT bouRef(redeclare package Medium = Medium, p = 101325, T = 293.15, nPorts = 1);
    Real m1 = dam1.m_flow;
    Real m2 = dam2.m_flow;
    Real mFan = fan.port_a.m_flow;
    Real dpFan = fan.dp;
    Real VFan = fan.VMachine_flow;
    Real pNode = senDp.p_rel "duct static pressure above ambient (Pa)";
    Real T1 = room1.T "room 1 (K)";
    Real T2 = room2.T "room 2 (K)";
    Real QCoil = coi.Q_flow "coil heat flow (W, negative = cooling)";
    Real PFan = fan.P "fan electric power (W)";
  equation
    connect(bouIn.ports[1], fan.port_a);
    connect(fan.port_b, coi.port_a);
    connect(coi.port_b, duc.port_a);
    connect(duc.port_b, jun.port_1);
    connect(jun.port_2, dam1.port_a);
    connect(jun.port_3, dam2.port_a);
    connect(dam1.port_b, br1.port_a);
    connect(dam2.port_b, br2.port_a);
    connect(br1.port_b, room1.ports[1]);
    connect(br2.port_b, room2.ports[1]);
    connect(room1.ports[2], bouOut1.ports[1]);
    connect(room2.ports[2], bouOut2.ports[1]);
    connect(gain1.port, room1.heatPort);
    connect(gain2.port, room2.heatPort);
    connect(qIn1.y, gain1.Q_flow);
    connect(qIn2.y, gain2.Q_flow);
    connect(yDam1.y, dam1.y);
    connect(yDam2.y, dam2.y);
    connect(senDp.port_a, jun.port_1);
    connect(senDp.port_b, bouRef.ports[1]);
  end VavBase;

  model VavFixed "VavBase with the fan at a fixed speed signal (1)"
    extends VavBase;
    Modelica.Blocks.Sources.Constant ySpd(k = 1);
  equation
    connect(ySpd.y, fan.y);
    annotation(experiment(StartTime = 0, StopTime = 1));
  end VavFixed;

  model VavPi "VavBase with the fan speed set by a PI controller that holds the duct static pressure at pSet; damper 2 closes from 1 to y2End between 20 s and 120 s"
    extends VavBase(sweep = true, sweepStart = 20, sweepLen = 100, y2End = 0.1);
    parameter Real pSet = 100 "duct static pressure set point (Pa)";
    Modelica.Blocks.Continuous.LimPID pi(controllerType = Modelica.Blocks.Types.SimpleController.PI, k = 0.01, Ti = 5, yMax = 1, yMin = 0.05, initType = Modelica.Blocks.Types.Init.InitialOutput, y_start = 1, withFeedForward = false);
    Modelica.Blocks.Sources.Constant pRef(k = pSet);
    Real ySpeed = pi.y;
  equation
    connect(pRef.y, pi.u_s);
    connect(senDp.p_rel, pi.u_m);
    connect(pi.y, fan.y);
    annotation(experiment(StartTime = 0, StopTime = 200));
  end VavPi;

  model LoopBase "A closed air loop: fan (its power does not heat the air, so the loop has a steady state), duct, one room, return duct back to the fan; withRef adds one pressure boundary at the room"
    package Medium = Buildings.Media.Air;
    parameter Boolean withRef = true annotation(Evaluate = true);
    Buildings.Fluid.Movers.Preconfigured.SpeedControlled_y fan(redeclare package Medium = Medium, m_flow_nominal = 0.6, dp_nominal = 230, addPowerToMedium = false, use_riseTime = false, y_start = 1, energyDynamics = Modelica.Fluid.Types.Dynamics.SteadyState);
    Buildings.Fluid.FixedResistances.PressureDrop sup(redeclare package Medium = Medium, m_flow_nominal = 0.6, dp_nominal = 150);
    Buildings.Fluid.FixedResistances.PressureDrop ret(redeclare package Medium = Medium, m_flow_nominal = 0.6, dp_nominal = 80);
    Buildings.Fluid.MixingVolumes.MixingVolume room(redeclare package Medium = Medium, m_flow_nominal = 0.6, V = 50, nPorts = if withRef then 3 else 2, energyDynamics = Modelica.Fluid.Types.Dynamics.SteadyState, massDynamics = Modelica.Fluid.Types.Dynamics.SteadyState);
    Buildings.Fluid.Sources.Boundary_pT ref(redeclare package Medium = Medium, p = 101325, T = 293.15, nPorts = 1) if withRef;
    Modelica.Blocks.Sources.Constant ySpd(k = 1);
    Real m = fan.port_a.m_flow;
    Real pRoom = room.ports[1].p;
  equation
    connect(ySpd.y, fan.y);
    connect(fan.port_b, sup.port_a);
    connect(sup.port_b, room.ports[1]);
    connect(room.ports[2], ret.port_a);
    connect(ret.port_b, fan.port_a);
    if withRef then
      connect(ref.ports[1], room.ports[3]);
    end if;
    annotation(experiment(StartTime = 0, StopTime = 10));
  end LoopBase;

  model LoopRef "closed loop with one pressure boundary"
    extends LoopBase(withRef = true);
  end LoopRef;

  model LoopNoRef "closed loop without any pressure boundary"
    extends LoopBase(withRef = false);
  end LoopNoRef;

end TmyVavExperiments;
