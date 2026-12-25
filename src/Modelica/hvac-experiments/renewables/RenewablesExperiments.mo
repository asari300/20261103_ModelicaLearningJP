within ;
package RenewablesExperiments "Ground heat exchanger, solar collector, radiator, PV and battery of Buildings 12.1.2 with constant or prescribed inputs (hvac deep dive L3-10, L3-11, S237)"

  model GroundBase "Ground response of Buildings.Fluid.Geothermal.Borefields to a prescribed heat flow rate into the soil (no borehole interior). nBor boreholes in a row, spacing BBor"
    parameter Integer nBor(min = 1) = 1 "Number of boreholes";
    parameter Real kSoi(unit = "W/(m.K)") = 2.5 "Thermal conductivity of the soil (the volumetric heat capacity stays 1800 kg/m3 x 1200 J/(kg K))";
    parameter Real BBor(unit = "m") = 6 "Spacing of the boreholes in a row";
    parameter Real QMean(unit = "W") = 3000 "Mean heat flow rate into the soil, per borehole";
    parameter Real QAmp(unit = "W") = 0 "Amplitude of the yearly sine wave of the heat flow rate, per borehole";
    parameter Modelica.Units.SI.Time tLoaAgg = 3600 "Time resolution of load aggregation";
    parameter Buildings.Fluid.Geothermal.Borefields.Data.Borefield.Template borFieDat(
      filDat = Buildings.Fluid.Geothermal.Borefields.Data.Filling.Bentonite(),
      soiDat = Buildings.Fluid.Geothermal.Borefields.Data.Soil.Template(kSoi = kSoi, cSoi = 1200, dSoi = 1800),
      conDat = Buildings.Fluid.Geothermal.Borefields.Data.Configuration.Template(
        borCon = Buildings.Fluid.Geothermal.Borefields.Types.BoreholeConfiguration.SingleUTube,
        cooBor = {{(i - 1) * BBor, 0} for i in 1:nBor},
        mBor_flow_nominal = 0.3, dp_nominal = 0, hBor = 100, rBor = 0.075, dBor = 1,
        rTub = 0.02, kTub = 0.5, eTub = 0.002, xC = 0.05));
    Buildings.Fluid.Geothermal.Borefields.BaseClasses.HeatTransfer.GroundTemperatureResponse groTemRes(
      tLoaAgg = tLoaAgg, nCel = 5, nSeg = 12, nClu = nBor, borFieDat = borFieDat, forceGFunCalc = false);
    Modelica.Blocks.Sources.Sine src(amplitude = QAmp * nBor, f = 1 / 31536000, offset = QMean * nBor) "Heat flow rate into the soil, all boreholes";
    Real dTBor(unit = "K") = groTemRes.delTBor "Borehole wall temperature minus the undisturbed soil temperature";
  equation
    connect(src.y, groTemRes.QBor_flow);
    annotation(experiment(StopTime = 31536000, Interval = 86400, Tolerance = 1e-6));
  end GroundBase;

  model Ground1 = GroundBase(nBor = 1);
  model Ground2 = GroundBase(nBor = 2);
  model Ground1k50 = GroundBase(nBor = 1, kSoi = 5.0);
  model Ground1a300 = GroundBase(nBor = 1, tLoaAgg = 300);
  model Ground2b3 = GroundBase(nBor = 2, BBor = 3);

  model BoreholeLoop "One single-U-tube borehole of 100 m (OneUTube). An ideal heater adds QFlu to the fluid: the inlet is the outlet plus QFlu / (m_flow cp). The undisturbed soil is 10 degC at every depth"
    package Medium = Buildings.Media.Water;
    parameter Real QFlu(unit = "W") = 3000 "Heat flow rate added to the fluid";
    parameter Real m_flow(unit = "kg/s") = 0.3 "Mass flow rate in the borehole";
    parameter Buildings.Fluid.Geothermal.Borefields.Data.Borefield.Template borFieDat(
      filDat = Buildings.Fluid.Geothermal.Borefields.Data.Filling.Bentonite(),
      soiDat = Buildings.Fluid.Geothermal.Borefields.Data.Soil.SandStone(),
      conDat = Buildings.Fluid.Geothermal.Borefields.Data.Configuration.Template(
        borCon = Buildings.Fluid.Geothermal.Borefields.Types.BoreholeConfiguration.SingleUTube,
        cooBor = {{0, 0}}, mBor_flow_nominal = 0.3, dp_nominal = 0, hBor = 100, rBor = 0.075, dBor = 1,
        rTub = 0.02, kTub = 0.5, eTub = 0.002, xC = 0.05));
    Buildings.Fluid.Geothermal.Borefields.OneUTube borFie(
      redeclare package Medium = Medium, borFieDat = borFieDat, tLoaAgg = 300, nSeg = 10, nSegGFun = 12, nClu = 1,
      energyDynamics = Modelica.Fluid.Types.Dynamics.FixedInitial, TExt0_start = 283.15, dT_dz = 0);
    Buildings.Fluid.Sources.MassFlowSource_T src(redeclare package Medium = Medium, nPorts = 1, m_flow = m_flow, use_T_in = true);
    Buildings.Fluid.Sources.Boundary_pT sink(redeclare package Medium = Medium, nPorts = 1, p = 300000);
    Buildings.Fluid.Sensors.TemperatureTwoPort senOut(redeclare package Medium = Medium, m_flow_nominal = 0.3, tau = 0);
    Modelica.Blocks.Sources.RealExpression TIn(y = senOut.T + QFlu / (m_flow * Medium.cp_const));
    Real TInC(unit = "degC") = TIn.y - 273.15 "Fluid temperature at the inlet";
    Real TOutC(unit = "degC") = senOut.T - 273.15 "Fluid temperature at the outlet";
    Real TWallC(unit = "degC") = borFie.TBorAve - 273.15 "Average borehole wall temperature";
    Real QWall(unit = "W") = sum(borFie.borHol.port_wall.Q_flow) "Sum of the heat flow rates through the 10 wall ports of the borehole (sign as the library defines it)";
  equation
    connect(src.ports[1], borFie.port_a);
    connect(borFie.port_b, senOut.port_a);
    connect(senOut.port_b, sink.ports[1]);
    connect(TIn.y, src.T_in);
    annotation(experiment(StopTime = 2592000, Interval = 3600, Tolerance = 1e-6));
  end BoreholeLoop;

  model Collector "Buildings.Fluid.SolarCollectors.EN12975 with the shipped record FP_VerificationModel, a constant weather bus, a constant inlet temperature and a constant flow rate"
    package Medium = Buildings.Media.Water;
    parameter Real HDirNor(unit = "W/m2") = 700 "Direct normal irradiation (weather bus)";
    parameter Real HDifHor(unit = "W/m2") = 100 "Diffuse horizontal irradiation (weather bus)";
    parameter Real zen(unit = "rad") = 0.6 "Solar zenith angle put on the weather bus (used by the diffuse model only)";
    parameter Real dayNo(unit = "1") = 172 "Day of the year of the clock time on the bus";
    parameter Real hSol(unit = "h") = 12 "Solar time on the bus";
    parameter Real TAmb(unit = "K") = 293.15 "Ambient temperature (weather bus)";
    parameter Real TIn(unit = "K") = 313.15 "Inlet temperature";
    parameter Real m_flow(unit = "kg/s") = 0.1 "Mass flow rate";
    parameter Real til(unit = "rad") = 0.5236 "Tilt";
    parameter Boolean steady = true "true: steady-state energy balance, false: dynamic with the start temperature TStart";
    parameter Real TStart(unit = "K") = 293.15 "Start temperature of the fluid (dynamic case)";
    parameter Integer nSeg(min = 1) = 3 "Number of segments";
    Buildings.Fluid.SolarCollectors.EN12975 solCol(
      redeclare package Medium = Medium, azi = 0, til = til, rho = 0.2, nSeg = nSeg, nPanels = 1,
      nColType = Buildings.Fluid.SolarCollectors.Types.NumberSelection.Number,
      sysConfig = Buildings.Fluid.SolarCollectors.Types.SystemConfiguration.Series,
      per = Buildings.Fluid.SolarCollectors.Data.GlazedFlatPlate.FP_VerificationModel(),
      energyDynamics = if steady then Modelica.Fluid.Types.Dynamics.SteadyState else Modelica.Fluid.Types.Dynamics.FixedInitial,
      massDynamics = Modelica.Fluid.Types.Dynamics.SteadyState, T_start = TStart);
    Buildings.Fluid.Sources.MassFlowSource_T src(redeclare package Medium = Medium, nPorts = 1, m_flow = m_flow, T = TIn);
    Buildings.Fluid.Sources.Boundary_pT sink(redeclare package Medium = Medium, nPorts = 1, p = 300000);
    Buildings.Fluid.Sensors.TemperatureTwoPort senOut(redeclare package Medium = Medium, m_flow_nominal = 0.1, tau = 0);
    Buildings.BoundaryConditions.WeatherData.Bus weaBus;
    Modelica.Blocks.Sources.Constant cDir(k = HDirNor);
    Modelica.Blocks.Sources.Constant cDif(k = HDifHor);
    Modelica.Blocks.Sources.Constant cGlo(k = HDirNor * cos(zen) + HDifHor);
    Modelica.Blocks.Sources.Constant cTem(k = TAmb);
    Modelica.Blocks.Sources.Constant cZen(k = zen);
    Modelica.Blocks.Sources.Constant cTim(k = (dayNo - 1) * 86400 + hSol * 3600);
    Modelica.Blocks.Sources.Constant cLat(k = 0.6227);
    Modelica.Blocks.Sources.Constant cAlt(k = 10);
    Real incDeg(unit = "deg") = solCol.HDirTil.inc * 180 / Modelica.Constants.pi "Incidence angle of the beam on the collector plane";
    Real HDirTil(unit = "W/m2") = solCol.HDirTil.H "Beam irradiation on the collector plane";
    Real HSkyDifTil(unit = "W/m2") = solCol.HDifTilIso.HSkyDifTil "Sky diffuse irradiation on the collector plane";
    Real HDifTil(unit = "W/m2") = solCol.HDifTilIso.H "Diffuse irradiation on the collector plane that the EN 12975 gain model receives (the sky part plus the ground-reflected part)";
    Real QGain(unit = "W") = sum(solCol.solGai.QSol_flow) "Solar gain, all segments";
    Real QLoss(unit = "W") = sum(solCol.heaLos.QLos_flow) "Heat loss (negative: lost to the environment)";
    Real TInC(unit = "degC") = TIn - 273.15;
    Real TOutC(unit = "degC") = senOut.T - 273.15 "Outlet temperature";
    Real QUse(unit = "W") = m_flow * Medium.cp_const * (senOut.T - TIn) "Heat carried away by the fluid";
    Real TSegLastC(unit = "degC") = solCol.vol[nSeg].T - 273.15 "Temperature of the last fluid volume (what the sensor shows only while the fluid flows)";
  equation
    connect(src.ports[1], solCol.port_a);
    connect(solCol.port_b, senOut.port_a);
    connect(senOut.port_b, sink.ports[1]);
    connect(solCol.weaBus, weaBus);
    connect(cDir.y, weaBus.HDirNor);
    connect(cDif.y, weaBus.HDifHor);
    connect(cGlo.y, weaBus.HGloHor);
    connect(cTem.y, weaBus.TDryBul);
    connect(cZen.y, weaBus.solZen);
    connect(cTim.y, weaBus.solTim);
    connect(cTim.y, weaBus.cloTim);
    connect(cLat.y, weaBus.lat);
    connect(cAlt.y, weaBus.alt);
    annotation(experiment(StopTime = 3600, Interval = 600, Tolerance = 1e-8));
  end Collector;

  model Collector10 = Collector(nSeg = 10);
  model CollectorDyn = Collector(steady = false);

  model Radiator "Buildings.Fluid.HeatExchangers.Radiators.RadiatorEN442_2, 1000 W at 75/65/20 degC, steady state. Air and radiant temperature are both TAir"
    package Medium = Buildings.Media.Water;
    parameter Integer nEle(min = 1) = 5 "Number of elements";
    parameter Real TIn(unit = "K") = 348.15 "Water inlet temperature";
    parameter Real flowRel(unit = "1") = 1 "Water flow rate over the nominal flow rate";
    parameter Real TAir(unit = "K") = 293.15 "Air and radiant temperature";
    parameter Real n(unit = "1") = 1.24 "Exponent";
    parameter Real fraRad(unit = "1") = 0.35 "Fraction of radiant heat transfer";
    parameter Real Q0(unit = "W") = 1000 "Nominal heat flow rate";
    Buildings.Fluid.HeatExchangers.Radiators.RadiatorEN442_2 rad(
      redeclare package Medium = Medium, nEle = nEle, n = n, fraRad = fraRad, Q_flow_nominal = Q0,
      T_a_nominal = 348.15, T_b_nominal = 338.15, TAir_nominal = 293.15,
      energyDynamics = Modelica.Fluid.Types.Dynamics.SteadyState);
    Buildings.Fluid.Sources.MassFlowSource_T src(redeclare package Medium = Medium, nPorts = 1, m_flow = flowRel * rad.m_flow_nominal, T = TIn);
    Buildings.Fluid.Sources.Boundary_pT sink(redeclare package Medium = Medium, nPorts = 1, p = 300000);
    Buildings.Fluid.Sensors.TemperatureTwoPort senOut(redeclare package Medium = Medium, m_flow_nominal = rad.m_flow_nominal, tau = 0);
    Modelica.Thermal.HeatTransfer.Sources.FixedTemperature air(T = TAir);
    Real QRoom(unit = "W") = -rad.Q_flow "Heat given to the room (sum of convective and radiative)";
    Real QCon(unit = "W") = -rad.QCon_flow "Convective part";
    Real QRad(unit = "W") = -rad.QRad_flow "Radiative part";
    Real TOutC(unit = "degC") = senOut.T - 273.15 "Water outlet temperature";
    Real mNom(unit = "kg/s") = rad.m_flow_nominal "Nominal mass flow rate";
  equation
    connect(src.ports[1], rad.port_a);
    connect(rad.port_b, senOut.port_a);
    connect(senOut.port_b, sink.ports[1]);
    connect(air.port, rad.heatPortCon);
    connect(air.port, rad.heatPortRad);
    annotation(experiment(StopTime = 10, Interval = 1, Tolerance = 1e-8));
  end Radiator;

  model Radiator20 = Radiator(nEle = 20);

  model PvBattery "PVSimple, Battery and a load on one 48 V DC node with a grid source. G, the load and the battery power are read from the table file pv_input.txt (columns: time, G, load, battery power)"
    parameter Real A(unit = "m2") = 20 "Gross area of the PV array";
    parameter Real fAct(unit = "1") = 0.9 "Fraction of the area with active cells";
    parameter Real eta(unit = "1") = 0.18 "Module efficiency";
    parameter Real etaCha(unit = "1") = 0.9;
    parameter Real etaDis(unit = "1") = 0.9;
    parameter Real EMax(unit = "J") = 36000000 "Battery capacity, 10 kWh";
    parameter Real SOC0(unit = "1") = 0.5;
    Modelica.Blocks.Sources.CombiTimeTable tabG(tableOnFile = true, tableName = "tab1", fileName = "pv_input.txt", columns = {2}, smoothness = Modelica.Blocks.Types.Smoothness.LinearSegments);
    Modelica.Blocks.Sources.CombiTimeTable tabL(tableOnFile = true, tableName = "tab1", fileName = "pv_input.txt", columns = {3}, smoothness = Modelica.Blocks.Types.Smoothness.LinearSegments);
    Modelica.Blocks.Sources.CombiTimeTable tabB(tableOnFile = true, tableName = "tab1", fileName = "pv_input.txt", columns = {4}, smoothness = Modelica.Blocks.Types.Smoothness.ConstantSegments);
    Buildings.Electrical.DC.Sources.ConstantVoltage grid(V = 48);
    Buildings.Electrical.DC.Sources.PVSimple pv(A = A, fAct = fAct, eta = eta, V_nominal = 48);
    Buildings.Electrical.DC.Storage.Battery bat(EMax = EMax, V_nominal = 48, etaCha = etaCha, etaDis = etaDis, SOC_start = SOC0);
    Buildings.Electrical.DC.Loads.Conductor loa(mode = Buildings.Electrical.Types.Load.VariableZ_P_input, V_nominal = 48, P_nominal = 0);
    Buildings.Electrical.DC.Sensors.GeneralizedSensor sen "Power sensor at the grid";
    Modelica.Electrical.Analog.Basic.Ground ground;
    Modelica.Blocks.Math.Gain loaSign(k = -1) "The load is a negative generation";
    Real G(unit = "W/m2") = tabG.y[1];
    Real PPv(unit = "W") = pv.P "Power generated by the PV array";
    Real PLoad(unit = "W") = tabL.y[1] "Power used by the load";
    Real PBat(unit = "W") = tabB.y[1] "Commanded battery power (positive: charging)";
    Real SOC(unit = "1") = bat.SOC;
    Real PSen(unit = "W") = sen.P "Power at the grid sensor (sign as the library defines it)";
  equation
    connect(tabG.y[1], pv.G);
    connect(tabL.y[1], loaSign.u);
    connect(loaSign.y, loa.Pow);
    connect(tabB.y[1], bat.P);
    connect(grid.terminal, sen.terminal_p);
    connect(sen.terminal_n, pv.terminal);
    connect(sen.terminal_n, bat.terminal);
    connect(sen.terminal_n, loa.terminal);
    connect(grid.n, ground.p);
    annotation(experiment(StopTime = 86400, Interval = 900, Tolerance = 1e-8));
  end PvBattery;

  model BatteryCycle "Buildings.Electrical.DC.Storage.Battery: charge at PCha for tCha, rest for 1 h, then discharge at PDis (negative) without end. The battery alone on a grid source"
    parameter Real PCha(unit = "W") = 2000;
    parameter Real tCha(unit = "s") = 10800;
    parameter Real PDis(unit = "W") = -2000;
    parameter Real etaCha(unit = "1") = 0.9;
    parameter Real etaDis(unit = "1") = 0.9;
    parameter Real EMax(unit = "J") = 36000000 "10 kWh";
    parameter Real SOC0(unit = "1") = 0.1;
    Buildings.Electrical.DC.Sources.ConstantVoltage grid(V = 48);
    Buildings.Electrical.DC.Storage.Battery bat(EMax = EMax, V_nominal = 48, etaCha = etaCha, etaDis = etaDis, SOC_start = SOC0);
    Buildings.Electrical.DC.Sensors.GeneralizedSensor sen;
    Modelica.Electrical.Analog.Basic.Ground ground;
    Modelica.Blocks.Sources.RealExpression PCmd(y = if time < tCha then PCha elseif time < tCha + 3600 then 0 else PDis);
    Real SOC(unit = "1") = bat.SOC;
    Real PBat(unit = "W") = PCmd.y "Commanded battery power (positive: charging)";
    Real PSen(unit = "W") = sen.P "Power at the grid sensor (sign as the library defines it)";
  equation
    connect(PCmd.y, bat.P);
    connect(grid.terminal, sen.terminal_p);
    connect(sen.terminal_n, bat.terminal);
    connect(grid.n, ground.p);
    annotation(experiment(StopTime = 43200, Interval = 60, Tolerance = 1e-8));
  end BatteryCycle;

end RenewablesExperiments;
