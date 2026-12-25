within ;
package PlantExperiments "Chiller, cooling tower, ice tank and a small chiller plant (hvac deep dive L3-8, L3-9, S238). MSL 4.1.0, Buildings 12.1.2"

  model ChillerEIRSweep "Buildings ElectricEIR (McQuay WSC 471 kW, 5.89 COP record) between a mass-flow source and a pressure boundary on each side. Steady-state volumes, so every time instant is one operating point. During time = 0..1 the condenser entering temperature, the leaving chilled water set point and the evaporator flow move linearly from A to B"
    package Medium = Buildings.Media.Water;
    parameter Buildings.Fluid.Chillers.Data.ElectricEIR.ElectricEIRChiller_McQuay_WSC_471kW_5_89COP_Vanes per;
    parameter Real TConA = 26.67 "Condenser entering temperature at time 0 (degC)";
    parameter Real TConB = 26.67 "at time 1 (degC)";
    parameter Real TSetA = 8.89 "Leaving chilled water set point at time 0 (degC)";
    parameter Real TSetB = 8.89 "at time 1 (degC)";
    parameter Real fA = 1 "Evaporator mass flow / nominal at time 0";
    parameter Real fB = 1 "at time 1";
    parameter Real dTEva = 10.89 "Evaporator entering minus leaving temperature set point (K); with fA = 1 and the nominal flow it is the nominal capacity at 4180 J/(kg K)";
    Modelica.Blocks.Sources.RealExpression TCon(y = 273.15 + TConA + (TConB - TConA)*time);
    Modelica.Blocks.Sources.RealExpression TSet(y = 273.15 + TSetA + (TSetB - TSetA)*time);
    Modelica.Blocks.Sources.RealExpression mEva(y = per.mEva_flow_nominal*(fA + (fB - fA)*time));
    Modelica.Blocks.Sources.RealExpression TEvaIn(y = TSet.y + dTEva);
    Modelica.Blocks.Sources.BooleanConstant on(k = true);
    Buildings.Fluid.Chillers.ElectricEIR chi(redeclare package Medium1 = Medium, redeclare package Medium2 = Medium, per = per,
      energyDynamics = Modelica.Fluid.Types.Dynamics.SteadyState, dp1_nominal = 6000, dp2_nominal = 6000);
    Buildings.Fluid.Sources.MassFlowSource_T souCon(redeclare package Medium = Medium, nPorts = 1, use_T_in = true, m_flow = per.mCon_flow_nominal);
    Buildings.Fluid.Sources.MassFlowSource_T souEva(redeclare package Medium = Medium, nPorts = 1, use_T_in = true, use_m_flow_in = true);
    Buildings.Fluid.Sources.Boundary_pT sinCon(redeclare package Medium = Medium, nPorts = 1, p = 300000);
    Buildings.Fluid.Sources.Boundary_pT sinEva(redeclare package Medium = Medium, nPorts = 1, p = 300000);
  equation
    connect(TCon.y, souCon.T_in);
    connect(TEvaIn.y, souEva.T_in);
    connect(mEva.y, souEva.m_flow_in);
    connect(TSet.y, chi.TSet);
    connect(on.y, chi.on);
    connect(souCon.ports[1], chi.port_a1);
    connect(chi.port_b1, sinCon.ports[1]);
    connect(souEva.ports[1], chi.port_a2);
    connect(chi.port_b2, sinEva.ports[1]);
    annotation(experiment(StartTime = 0, StopTime = 1, Interval = 0.01, Tolerance = 1e-8));
  end ChillerEIRSweep;

  model ChillerCarnotSweep "Buildings Carnot_TEva with the same sources, set point and flows as ChillerEIRSweep. The Carnot effectiveness is fixed so that the COP is 5.89 at 8.89 degC leaving the evaporator and 33.52 degC leaving the condenser (the EIR record's nominal point), part-load efficiency a = {1}"
    package Medium = Buildings.Media.Water;
    parameter Real mCon = 19.24 "Condenser mass flow (kg/s), as in the EIR record";
    parameter Real mEvaNom = 10.35 "Evaporator nominal mass flow (kg/s), as in the EIR record";
    parameter Real TConA = 26.67;
    parameter Real TConB = 26.67;
    parameter Real TSetA = 8.89;
    parameter Real TSetB = 8.89;
    parameter Real fA = 1;
    parameter Real fB = 1;
    parameter Real dTEva = 10.89;
    parameter Real QEvaNom = -471200 "Nominal cooling (W, negative)";
    parameter Real COPNom = 5.89;
    parameter Real TConLvgNom = 33.52 "Condenser leaving temperature at the nominal point (degC)";
    parameter Real TEvaLvgNom = 8.89 "Evaporator leaving temperature at the nominal point (degC)";
    Modelica.Blocks.Sources.RealExpression TCon(y = 273.15 + TConA + (TConB - TConA)*time);
    Modelica.Blocks.Sources.RealExpression TSet(y = 273.15 + TSetA + (TSetB - TSetA)*time);
    Modelica.Blocks.Sources.RealExpression mEva(y = mEvaNom*(fA + (fB - fA)*time));
    Modelica.Blocks.Sources.RealExpression TEvaIn(y = TSet.y + dTEva);
    Buildings.Fluid.Chillers.Carnot_TEva chi(redeclare package Medium1 = Medium, redeclare package Medium2 = Medium,
      QEva_flow_nominal = QEvaNom, dTEva_nominal = -dTEva, dTCon_nominal = -QEvaNom*(1 + 1/COPNom)/mCon/4180,
      use_eta_Carnot_nominal = false, COP_nominal = COPNom, TCon_nominal = 273.15 + TConLvgNom, TEva_nominal = 273.15 + TEvaLvgNom,
      dp1_nominal = 6000, dp2_nominal = 6000);
    Buildings.Fluid.Sources.MassFlowSource_T souCon(redeclare package Medium = Medium, nPorts = 1, use_T_in = true, m_flow = mCon);
    Buildings.Fluid.Sources.MassFlowSource_T souEva(redeclare package Medium = Medium, nPorts = 1, use_T_in = true, use_m_flow_in = true);
    Buildings.Fluid.Sources.Boundary_pT sinCon(redeclare package Medium = Medium, nPorts = 1, p = 300000);
    Buildings.Fluid.Sources.Boundary_pT sinEva(redeclare package Medium = Medium, nPorts = 1, p = 300000);
  equation
    connect(TCon.y, souCon.T_in);
    connect(TEvaIn.y, souEva.T_in);
    connect(mEva.y, souEva.m_flow_in);
    connect(TSet.y, chi.TSet);
    connect(souCon.ports[1], chi.port_a1);
    connect(chi.port_b1, sinCon.ports[1]);
    connect(souEva.ports[1], chi.port_a2);
    connect(chi.port_b2, sinEva.ports[1]);
    annotation(experiment(StartTime = 0, StopTime = 1, Interval = 0.01, Tolerance = 1e-8));
  end ChillerCarnotSweep;

  partial model TowerBase "Cooling tower between a mass-flow source and a pressure boundary, steady-state volume. During time = 0..1 the wet-bulb temperature, the fan signal, the water flow (relative to nominal) and the water inlet temperature move linearly from A to B"
    package Medium = Buildings.Media.Water;
    parameter Real mNom = 19.24 "Nominal water flow (kg/s)";
    parameter Real wbA = 22 "Entering air wet-bulb temperature at time 0 (degC)";
    parameter Real wbB = 22;
    parameter Real yA = 1 "Fan signal at time 0";
    parameter Real yB = 1;
    parameter Real fwA = 1 "Water flow / nominal at time 0";
    parameter Real fwB = 1;
    parameter Real TinA = 33.52 "Water inlet temperature at time 0 (degC)";
    parameter Real TinB = 33.52;
    Modelica.Blocks.Sources.RealExpression wb(y = 273.15 + wbA + (wbB - wbA)*time);
    Modelica.Blocks.Sources.RealExpression yFan(y = yA + (yB - yA)*time);
    Modelica.Blocks.Sources.RealExpression mWat(y = mNom*(fwA + (fwB - fwA)*time));
    Modelica.Blocks.Sources.RealExpression TIn(y = 273.15 + TinA + (TinB - TinA)*time);
    Buildings.Fluid.Sources.MassFlowSource_T sou(redeclare package Medium = Medium, nPorts = 1, use_T_in = true, use_m_flow_in = true);
    Buildings.Fluid.Sources.Boundary_pT sin(redeclare package Medium = Medium, nPorts = 1, p = 300000);
  equation
    connect(TIn.y, sou.T_in);
    connect(mWat.y, sou.m_flow_in);
    annotation(experiment(StartTime = 0, StopTime = 1, Interval = 0.01, Tolerance = 1e-8));
  end TowerBase;

  model TowerYork "Buildings YorkCalc: design wet bulb 22 degC, design approach 4.67 K (water leaves at 26.67 degC), design range 6.85 K"
    extends TowerBase;
    Buildings.Fluid.HeatExchangers.CoolingTowers.YorkCalc tow(redeclare package Medium = Medium, m_flow_nominal = mNom, dp_nominal = 30000,
      TAirInWB_nominal = 273.15 + 22, TApp_nominal = 4.67, TRan_nominal = 6.85, PFan_nominal = 8000,
      energyDynamics = Modelica.Fluid.Types.Dynamics.SteadyState);
  equation
    connect(sou.ports[1], tow.port_a);
    connect(tow.port_b, sin.ports[1]);
    connect(wb.y, tow.TAir);
    connect(yFan.y, tow.y);
  end TowerYork;

  model TowerMerkel "Buildings Merkel with the same design point as TowerYork (water 33.52 -> 26.67 degC at 22 degC wet bulb, water-to-air mass ratio 1.2). cDifWB = {1, 0, 0} switches off the wet-bulb correction of UA; the flow corrections of the default record stay"
    extends TowerBase;
    parameter Real cDifWB1 = 0.0081 "Linear coefficient of the UA correction for design minus actual wet bulb (record default 0.0081)";
    parameter Real ratWatAir = 1.2;
    Buildings.Fluid.HeatExchangers.CoolingTowers.Merkel tow(redeclare package Medium = Medium, m_flow_nominal = mNom, dp_nominal = 30000,
      TAirInWB_nominal = 273.15 + 22, TWatIn_nominal = 273.15 + 33.52, TWatOut_nominal = 273.15 + 26.67, ratWatAir_nominal = ratWatAir, PFan_nominal = 8000,
      UACor(cDifWB = {1, cDifWB1, 0}), energyDynamics = Modelica.Fluid.Types.Dynamics.SteadyState);
  equation
    connect(sou.ports[1], tow.port_a);
    connect(tow.port_b, sin.ports[1]);
    connect(wb.y, tow.TAir);
    connect(yFan.y, tow.y);
  end TowerMerkel;

  model TowerFixed "Buildings FixedApproach with an approach of 4.67 K"
    extends TowerBase;
    Buildings.Fluid.HeatExchangers.CoolingTowers.FixedApproach tow(redeclare package Medium = Medium, m_flow_nominal = mNom, dp_nominal = 30000,
      TApp = 4.67, energyDynamics = Modelica.Fluid.Types.Dynamics.SteadyState);
  equation
    connect(sou.ports[1], tow.port_a);
    connect(tow.port_b, sin.ports[1]);
    connect(wb.y, tow.TAir);
  end TowerFixed;

  model IceCycle "Buildings Ice.Tank (EnergyPlus performance curves) in a propylene-glycol loop: the inlet temperature is TCha for tCha seconds, then TDis for the rest. Tank of mIce_max kg of ice, start at SOC_start"
    package Medium = Buildings.Media.Antifreeze.PropyleneGlycolWater(property_T = 293.15, X_a = 0.30);
    parameter Real mIceMax = 1000 "Maximum mass of ice (kg)";
    parameter Real SOC_start = 0.05 "0 never starts charging in this model: see the page";
    parameter Real mFlow = 1 "Glycol flow (kg/s)";
    parameter Real TCha = 268.15 "Inlet temperature while charging (K)";
    parameter Real TDis = 283.15 "Inlet temperature while discharging (K)";
    parameter Real tCha = 43200 "Charging time (s)";
    parameter Buildings.Fluid.Storage.Ice.Data.Tank.EnergyPlus perEP(mIce_max = mIceMax);
    Buildings.Fluid.Storage.Ice.Tank tan(redeclare package Medium = Medium, m_flow_nominal = mFlow, dp_nominal = 10000, SOC_start = SOC_start, per = perEP,
      energyDynamicsHex = Modelica.Fluid.Types.Dynamics.FixedInitial);
    Modelica.Blocks.Sources.RealExpression TIn(y = if time < tCha then TCha else TDis);
    Buildings.Fluid.Sources.MassFlowSource_T sou(redeclare package Medium = Medium, nPorts = 1, use_T_in = true, m_flow = mFlow);
    Buildings.Fluid.Sources.Boundary_pT sin(redeclare package Medium = Medium, nPorts = 1, p = 300000);
  equation
    connect(TIn.y, sou.T_in);
    connect(sou.ports[1], tan.port_a);
    connect(tan.port_b, sin.ports[1]);
    annotation(experiment(StartTime = 0, StopTime = 86400, Interval = 300, Tolerance = 1e-6));
  end IceCycle;

  model Plant "One chiller (ElectricEIR, McQuay record), one cooling tower (YorkCalc), a chilled-water pump, a condenser-water pump and a load that adds heat to the chilled water, over one synthetic day. Each loop has an expansion vessel as the pressure reference. The tower fan follows a PI controller that holds the tower leaving temperature at TConSet. The chiller holds the leaving chilled water at TSetChw. The load is shape(t) * QPeak (the shape: the L1-9 summer design day normalised to its peak); the wet bulb comes from the same day's dry bulb at a humidity ratio of 9 g/kg"
    package Medium = Buildings.Media.Water;
    parameter Buildings.Fluid.Chillers.Data.ElectricEIR.ElectricEIRChiller_McQuay_WSC_471kW_5_89COP_Vanes per;
    parameter Real QPeak = 377000 "Load at shape = 1 (W)";
    parameter Real TSetChw = 8.89 "Leaving chilled water set point (degC)";
    parameter Real TConSet = 22 "Tower leaving water set point (degC)";
    parameter Boolean varChw = false "true: chilled-water mass flow follows the load at a fixed temperature difference dTChw (not below minChw of the nominal)" annotation(Evaluate = true);
    parameter Real dTChw = 10.89 "Design chilled-water temperature difference (K)";
    parameter Real minChw = 0.3;
    parameter Real kFan = 1 "Gain of the fan PI controller (1/K)";
    parameter Real TiFan = 120 "Integral time of the fan PI controller (s)";
    parameter Real dpChw = 60000 "Pump head at nominal flow, chilled loop (Pa)";
    parameter Real dpCw = 70000 "Pump head at nominal flow, condenser loop (Pa)";
    parameter Real mChwNom = per.mEva_flow_nominal;
    parameter Real mCwNom = per.mCon_flow_nominal;
    Modelica.Blocks.Sources.CombiTimeTable tab(
      table = [0, 0.0894, 17.45; 3600, 0.0631, 17.27; 7200, 0.0454, 17.17; 10800, 0.0358, 17.17; 14400, 0.0335, 17.27; 18000, 0.0427, 17.45;
               21600, 0.0654, 17.70; 25200, 0.0966, 18.00; 28800, 0.3764, 18.34; 32400, 0.4350, 18.68; 36000, 0.4868, 19.01; 39600, 0.5296, 19.30;
               43200, 0.5940, 19.53; 46800, 0.7143, 19.69; 50400, 0.8436, 19.78; 54000, 0.9482, 19.78; 57600, 1.0000, 19.69; 61200, 0.9579, 19.53;
               64800, 0.5237, 19.30; 68400, 0.3932, 19.01; 72000, 0.3031, 18.68; 75600, 0.2304, 18.34; 79200, 0.1719, 18.00; 82800, 0.1254, 17.70;
               86400, 0.0894, 17.45],
      columns = {2, 3}, smoothness = Modelica.Blocks.Types.Smoothness.LinearSegments, extrapolation = Modelica.Blocks.Types.Extrapolation.Periodic);
    Buildings.Fluid.Chillers.ElectricEIR chi(redeclare package Medium1 = Medium, redeclare package Medium2 = Medium, per = per, dp1_nominal = 6000, dp2_nominal = 6000,
      T1_start = 273.15 + 26, T2_start = 273.15 + 9);
    Buildings.Fluid.HeatExchangers.CoolingTowers.YorkCalc tow(redeclare package Medium = Medium, m_flow_nominal = mCwNom, dp_nominal = 30000,
      TAirInWB_nominal = 273.15 + 22, TApp_nominal = 4.67, TRan_nominal = 6.85, PFan_nominal = 8000, T_start = 273.15 + 26);
    Buildings.Fluid.HeatExchangers.HeaterCooler_u load(redeclare package Medium = Medium, m_flow_nominal = mChwNom, dp_nominal = 20000, Q_flow_nominal = QPeak, T_start = 273.15 + 12);
    Buildings.Fluid.Movers.FlowControlled_m_flow pumChw(redeclare package Medium = Medium, m_flow_nominal = mChwNom, dp_nominal = dpChw, nominalValuesDefineDefaultPressureCurve = true, T_start = 273.15 + 12);
    Buildings.Fluid.Movers.FlowControlled_m_flow pumCw(redeclare package Medium = Medium, m_flow_nominal = mCwNom, dp_nominal = dpCw, nominalValuesDefineDefaultPressureCurve = true, T_start = 273.15 + 26);
    Buildings.Fluid.FixedResistances.PressureDrop resChw(redeclare package Medium = Medium, m_flow_nominal = mChwNom, dp_nominal = 30000);
    Buildings.Fluid.FixedResistances.PressureDrop resCw(redeclare package Medium = Medium, m_flow_nominal = mCwNom, dp_nominal = 30000);
    Buildings.Fluid.Storage.ExpansionVessel vesChw(redeclare package Medium = Medium, V_start = 1, T_start = 273.15 + 12);
    Buildings.Fluid.Storage.ExpansionVessel vesCw(redeclare package Medium = Medium, V_start = 1, T_start = 273.15 + 26);
    Buildings.Controls.Continuous.LimPID conFan(controllerType = Modelica.Blocks.Types.SimpleController.PI, k = kFan, Ti = TiFan, reverseActing = false, yMin = 0, yMax = 1, initType = Modelica.Blocks.Types.Init.InitialOutput, y_start = 0.5);
    Modelica.Blocks.Sources.Constant TSetCon(k = 273.15 + TConSet);
    Modelica.Blocks.Sources.Constant TSetEva(k = 273.15 + TSetChw);
    Modelica.Blocks.Sources.BooleanConstant on(k = true);
    Modelica.Blocks.Sources.RealExpression mChw(y = if varChw then max(minChw*mChwNom, tab.y[1]*QPeak/4180/dTChw) else mChwNom);
    Modelica.Blocks.Sources.RealExpression mCw(y = mCwNom);
    Modelica.Blocks.Sources.RealExpression wb(y = 273.15 + tab.y[2]);
    Modelica.Blocks.Sources.RealExpression u(y = tab.y[1]);
    Real ELoad(start = 0, fixed = true) "Heat added to the chilled water (J)";
    Real EEva(start = 0, fixed = true) "Heat removed at the evaporator (J)";
    Real EChi(start = 0, fixed = true) "Compressor energy (J)";
    Real EChw(start = 0, fixed = true) "Chilled-water pump energy (J)";
    Real ECw(start = 0, fixed = true) "Condenser-water pump energy (J)";
    Real EFan(start = 0, fixed = true) "Tower fan energy (J)";
    Real ETow(start = 0, fixed = true) "Heat released to the air by the tower (J)";
    Real Estore "Internal energy of the loop volumes (J)";
    parameter Real Estore0(fixed = false) "Estore at time 0 (J)";
    Real PLRsum(start = 0, fixed = true) "Integral of chi.PLR1 dt (s)";
  initial equation
    Estore0 = Estore;
  equation
    der(ELoad) = load.Q_flow;
    der(EEva) = -chi.QEva_flow;
    der(EChi) = chi.P;
    der(EChw) = pumChw.P;
    der(ECw) = pumCw.P;
    der(EFan) = tow.PFan;
    der(ETow) = -tow.Q_flow;
    der(PLRsum) = chi.PLR1;
    Estore = chi.vol1.U + chi.vol2.U + tow.vol.U + load.vol.U;
    connect(TSetEva.y, chi.TSet);
    connect(on.y, chi.on);
    connect(mChw.y, pumChw.m_flow_in);
    connect(mCw.y, pumCw.m_flow_in);
    connect(wb.y, tow.TAir);
    connect(u.y, load.u);
    connect(tow.TLvg, conFan.u_m);
    connect(TSetCon.y, conFan.u_s);
    connect(conFan.y, tow.y);
    connect(pumChw.port_b, chi.port_a2);
    connect(chi.port_b2, resChw.port_a);
    connect(resChw.port_b, load.port_a);
    connect(load.port_b, pumChw.port_a);
    connect(vesChw.port_a, pumChw.port_a);
    connect(pumCw.port_b, chi.port_a1);
    connect(chi.port_b1, tow.port_a);
    connect(tow.port_b, resCw.port_a);
    connect(resCw.port_b, pumCw.port_a);
    connect(vesCw.port_a, pumCw.port_a);
    annotation(experiment(StartTime = 0, StopTime = 172800, Interval = 300, Tolerance = 1e-6));
  end Plant;

  model PlantVarChw "Plant with the chilled-water mass flow following the load (a structural parameter, so it needs its own build)"
    extends Plant(varChw = true);
  end PlantVarChw;

end PlantExperiments;
