package Probe2
  package Medium = Modelica.Media.R134a.R134a_ph;

  record Res
    Real s1; Real pc; Real h_msl; Real ds_msl_state; Real dp_msl_state;
    Real h_v0; Real ds_v0; Real dp_v0;
    Real ds_v1; Real ds_v2; Real ds_v3; Real h_v3; Real dp_v3; Real ds_v4; Real ds_v5; Real ds_v6; Real ds_v7;
  end Res;

  function entp "entropy and pressure error of the state found by the library iteration dtofpsOnePhase"
    input Real pc;
    input Real s1;
    input Real delp;
    input Real dels;
    output Real ds;
    output Real dp;
    output Real h;
  protected
    Real d;
    Real T;
    Integer err;
    Medium.ThermodynamicState st;
  algorithm
    (d, T, err) := Medium.dtofpsOnePhase(pc, s1, delp, dels);
    st := Medium.setState_dTX(d, T, fill(0, 0));
    ds := Medium.specificEntropy(st) - s1;
    dp := Medium.pressure(st) - pc;
    h := Medium.specificEnthalpy(st);
  end entp;

  function probe "one row: evaporator saturated vapour at Te, compression to the saturation pressure at Tc"
    input Real Te;
    input Real Tc;
    output Res r;
  protected
    Medium.SaturationProperties se = Medium.setSat_T(Te);
    Medium.SaturationProperties sc = Medium.setSat_T(Tc);
    Medium.ThermodynamicState st1;
    Medium.ThermodynamicState stm;
    Real dummy1;
    Real dummy2;
    Real dummy3;
  algorithm
    st1 := Medium.setState_phX(se.psat, Medium.dewEnthalpy(se), fill(0, 0));
    r.s1 := Medium.specificEntropy(st1);
    r.pc := sc.psat;
    r.h_msl := Medium.isentropicEnthalpy(r.pc, st1);
    stm := Medium.setState_psX(r.pc, r.s1, fill(0, 0));
    r.ds_msl_state := Medium.specificEntropy(stm) - r.s1;
    r.dp_msl_state := Medium.pressure(stm) - r.pc;
    (r.ds_v0, r.dp_v0, r.h_v0) := entp(r.pc, r.s1, 1e-2, 1e-1);
    (r.ds_v1, dummy1, dummy2) := entp(r.pc, r.s1, 1e-9, 1e-1);
    (r.ds_v2, dummy1, dummy2) := entp(r.pc, r.s1, 1e-2, 1e-9);
    (r.ds_v3, r.dp_v3, r.h_v3) := entp(r.pc, r.s1, 1e-9, 1e-9);
    (r.ds_v4, dummy1, dummy2) := entp(r.pc, r.s1, 1e-2/r.pc, 1e-1/r.s1);
    (r.ds_v5, dummy1, dummy2) := entp(r.pc, r.s1, 1e-4, 1e-4);
    (r.ds_v6, dummy1, dummy2) := entp(r.pc, r.s1, 1e-3, 1e-3);
    (r.ds_v7, dummy1, dummy2) := entp(r.pc, r.s1, 1e-6, 1e-6);
  end probe;

  model SweepTe "evaporating temperature -20..15 degC in 0.5 K steps, condensing 40 degC"
    Integer k = integer(time + 0.5);
    Real Te = 253.15 + 0.5*k;
    Res r = probe(Te, 313.15);
    annotation (experiment(StartTime=0, StopTime=70, Interval=1));
  end SweepTe;

  model SweepTc "condensing temperature 25..70 degC in 1 K steps, evaporating 0 degC"
    Integer k = integer(time + 0.5);
    Real Tc = 298.15 + 1.0*k;
    Res r = probe(273.15, Tc);
    annotation (experiment(StartTime=0, StopTime=45, Interval=1));
  end SweepTc;
end Probe2;
