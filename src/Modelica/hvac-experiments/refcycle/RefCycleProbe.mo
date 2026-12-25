// S221: 冷凍サイクルの掘り下げ資料（L1-5・L2-8・L3-4）の実験用モデル。Modelica.Media.R134a.R134a_ph（MSL 4.1.0）の関数だけで冷媒の状態を出す。
// 教材の package.mo は変えない。結果は refresh_hvac_refcycle.py が data/hvac-refcycle-omc/ に CSV で残す。冷媒の物性式は Python に書かない。
package RefCycleProbe
  package Medium = Modelica.Media.R134a.R134a_ph;

  // 飽和線の掃引。T = 223.15 K（-50 degC）から、1 s ごとに 2.5 K 上げる（StopTime = 60 s で 373.15 K = 100 degC）。
  // h_l_eos・h_v_eos は、スプラインで出した飽和密度を状態方程式に入れ直した値（R134a_liqofdT・R134a_vapofdT）。スプラインのエンタルピーとの差が、飽和線の近似の大きさ
  model Sat
    Real T = 223.15 + 2.5*time "K";
    Medium.SaturationProperties sat = Medium.setSat_T(T);
    Modelica.Media.R134a.Common.PhaseBoundaryProperties liq = Medium.R134a_liqofdT(T);
    Modelica.Media.R134a.Common.PhaseBoundaryProperties vap = Medium.R134a_vapofdT(T);
    Real p_sat "Pa";
    Real T_back "saturationTemperature(p_sat), K";
    Real h_l "bubbleEnthalpy, J/kg";
    Real h_v "dewEnthalpy, J/kg";
    Real s_l "bubbleEntropy, J/(kg K)";
    Real s_v "dewEntropy, J/(kg K)";
    Real d_l "bubbleDensity, kg/m3";
    Real d_v "dewDensity, kg/m3";
    Real h_l_eos "J/kg";
    Real h_v_eos "J/kg";
    Real s_l_eos "J/(kg K)";
    Real s_v_eos "J/(kg K)";
  equation
    p_sat = sat.psat;
    T_back = Medium.saturationTemperature(p_sat);
    h_l = Medium.bubbleEnthalpy(sat);
    h_v = Medium.dewEnthalpy(sat);
    s_l = Medium.bubbleEntropy(sat);
    s_v = Medium.dewEntropy(sat);
    d_l = Medium.bubbleDensity(sat);
    d_v = Medium.dewDensity(sat);
    h_l_eos = liq.h;
    h_v_eos = vap.h;
    s_l_eos = liq.s;
    s_v_eos = vap.s;
    annotation (experiment(StartTime=0, StopTime=60, Interval=1));
  end Sat;

  // 1 つのサイクルの 4 点（絶対圧・K・J/kg）。1 蒸発器出口（飽和蒸気か過熱蒸気）、2s 等エントロピー圧縮後、2 実際の圧縮機出口、3 凝縮器出口（飽和液か過冷却液）、4 膨張弁出口（h4 = h3）
  // h2s は p-h から s を出す関数 specificEntropy の二分法（s(pc, h) = s1 を解く）。h2s_msl は isentropicEnthalpy（setState_psX 経由）、h2s_tight は
  // setState_psX が呼ぶ dtofpsOnePhase を収束判定 1e-9 で直接呼んだ値。ds_* は、その h2s の状態の specificEntropy から s1 を引いた差（J/(kg K)）
  record Cycle
    Real pe "evaporating pressure, Pa";
    Real pc "condensing pressure, Pa";
    Real h1; Real s1; Real T1; Real d1 "density at the evaporator outlet, kg/m3";
    Real h2s; Real T2s; Real ds_bis;
    Real h2s_msl; Real ds_msl;
    Real h2s_tight; Real ds_tight;
    Real h2; Real T2;
    Real h3; Real T3;
    Real h4; Real x4 "vapour quality after the expansion valve";
    Real hl_e "saturated liquid enthalpy at pe";
    Real hv_e "saturated vapour enthalpy at pe";
  end Cycle;

  function sph "specific entropy from p and h"
    input Real p;
    input Real h;
    output Real s;
  algorithm
    s := Medium.specificEntropy(Medium.setState_phX(p, h, fill(0, 0)));
  end sph;

  function cyc "one refrigeration cycle of R134a"
    input Real Te "evaporating temperature, K";
    input Real Tc "condensing temperature, K";
    input Real dTsh "superheat at the evaporator outlet, K (0 = saturated vapour; otherwise at least 2 K because setState_pTX refuses states within 1 K of the saturation line)";
    input Real dTsc "subcooling at the condenser outlet, K (0 = saturated liquid; otherwise at least 2 K)";
    input Real eta_is "isentropic efficiency of the compressor, h2 = h1 + (h2s - h1)/eta_is";
    output Cycle c;
  protected
    Medium.SaturationProperties se = Medium.setSat_T(Te);
    Medium.SaturationProperties sc = Medium.setSat_T(Tc);
    Medium.ThermodynamicState st1;
    Medium.ThermodynamicState st2s;
    Medium.ThermodynamicState st2;
    Medium.ThermodynamicState st3;
    Modelica.Media.Common.HelmholtzDerivs f;
    Real lo;
    Real hi;
    Real mid;
    Real d_t;
    Real T_t;
    Integer err;
  algorithm
    c.pe := se.psat;
    c.pc := sc.psat;
    c.hl_e := Medium.bubbleEnthalpy(se);
    c.hv_e := Medium.dewEnthalpy(se);
    if dTsh > 0 then
      st1 := Medium.setState_pTX(c.pe, Te + dTsh, fill(0, 0));
    else
      st1 := Medium.setState_phX(c.pe, c.hv_e, fill(0, 0));
    end if;
    c.h1 := Medium.specificEnthalpy(st1);
    c.s1 := Medium.specificEntropy(st1);
    c.T1 := Medium.temperature(st1);
    c.d1 := Medium.density(st1);
    // isentropic compression, three ways
    c.h2s_msl := Medium.isentropicEnthalpy(c.pc, st1);
    c.ds_msl := sph(c.pc, c.h2s_msl) - c.s1;
    (d_t, T_t, err) := Medium.dtofpsOnePhase(c.pc, c.s1, 1e-9, 1e-9);
    f := Medium.f_R134a(d_t, T_t);
    c.h2s_tight := Modelica.Media.R134a.R134aData.R_s*T_t*(f.tau*f.ftau + f.delta*f.fdelta);
    c.ds_tight := sph(c.pc, c.h2s_tight) - c.s1;
    lo := c.h1;
    hi := c.h1 + 100e3;
    for i in 1:60 loop
      mid := 0.5*(lo + hi);
      if sph(c.pc, mid) < c.s1 then
        lo := mid;
      else
        hi := mid;
      end if;
    end for;
    c.h2s := 0.5*(lo + hi);
    c.ds_bis := sph(c.pc, c.h2s) - c.s1;
    st2s := Medium.setState_phX(c.pc, c.h2s, fill(0, 0));
    c.T2s := Medium.temperature(st2s);
    c.h2 := c.h1 + (c.h2s - c.h1)/eta_is;
    st2 := Medium.setState_phX(c.pc, c.h2, fill(0, 0));
    c.T2 := Medium.temperature(st2);
    if dTsc > 0 then
      st3 := Medium.setState_pTX(c.pc, Tc - dTsc, fill(0, 0));
    else
      st3 := Medium.setState_phX(c.pc, Medium.bubbleEnthalpy(sc), fill(0, 0));
    end if;
    c.h3 := Medium.specificEnthalpy(st3);
    c.T3 := Medium.temperature(st3);
    c.h4 := c.h3;
    c.x4 := (c.h4 - c.hl_e)/(c.hv_e - c.hl_e);
  end cyc;

  // ケース表。k = 0, 1, 2, ... を time の整数部から読み、群 g と条件を返す（Python 側は time が整数の行だけを使う）
  //   g=0 k=0          基準（蒸発 0 degC・凝縮 40 degC、理想）
  //   g=1 k=1..19      蒸発温度の掃引 -30..15 degC（2.5 K 刻み）、凝縮 40 degC、理想
  //   g=2 k=20..28     凝縮温度の掃引 30..70 degC（5 K 刻み）、蒸発 0 degC、理想
  //   g=3 k=29..39     等エントロピー効率 0.50..1.00（0.05 刻み）、蒸発 0 degC・凝縮 40 degC
  //   g=4 k=40..239    過熱度の格子 5 蒸発 × 5 凝縮 × 過熱 {0,5,10,20} K × 効率 {1.0, 0.7}、過冷却 0
  //   g=5 k=240..439   過冷却度の格子 同じ 5 × 5 × 過冷却 {0,5,10,20} K × 効率 {1.0, 0.7}、過熱 0
  //   g=6 k=440..475   過熱度の効果の向きを探す広い範囲: 蒸発 {-40,-20,0,20,40,60} degC × 凝縮 {70,80,90} degC × 過熱 {0,10} K、効率 1.0、過冷却 0
  record Case
    Integer g;
    Real Te; Real Tc; Real dTsh; Real dTsc; Real eta;
  end Case;

  function caseOf "k-th case of the table above"
    input Integer k;
    output Case r;
  protected
    constant Real TeL[5] = {253.15, 263.15, 273.15, 278.15, 283.15};
    constant Real TcL[5] = {308.15, 313.15, 323.15, 333.15, 343.15};
    constant Real dL[4] = {0, 5, 10, 20};
    constant Real eL[2] = {1.0, 0.7};
    constant Real TeW[6] = {233.15, 253.15, 273.15, 293.15, 313.15, 333.15};
    constant Real TcW[3] = {343.15, 353.15, 363.15};
    constant Real dW[2] = {0, 10};
    Integer j;
  algorithm
    r := Case(g=0, Te=273.15, Tc=313.15, dTsh=0, dTsc=0, eta=1.0);
    if k >= 1 and k <= 19 then
      r.g := 1;
      r.Te := 243.15 + 2.5*(k - 1);
    elseif k >= 20 and k <= 28 then
      r.g := 2;
      r.Tc := 303.15 + 5*(k - 20);
    elseif k >= 29 and k <= 39 then
      r.g := 3;
      r.eta := 0.5 + 0.05*(k - 29);
    elseif k >= 40 and k <= 239 then
      j := k - 40;
      r.g := 4;
      r.Te := TeL[mod(j, 5) + 1];
      r.Tc := TcL[mod(div(j, 5), 5) + 1];
      r.dTsh := dL[mod(div(j, 25), 4) + 1];
      r.eta := eL[div(j, 100) + 1];
    elseif k >= 240 and k <= 439 then
      j := k - 240;
      r.g := 5;
      r.Te := TeL[mod(j, 5) + 1];
      r.Tc := TcL[mod(div(j, 5), 5) + 1];
      r.dTsc := dL[mod(div(j, 25), 4) + 1];
      r.eta := eL[div(j, 100) + 1];
    elseif k >= 440 and k <= 475 then
      j := k - 440;
      r.g := 6;
      r.Te := TeW[mod(j, 6) + 1];
      r.Tc := TcW[mod(div(j, 6), 3) + 1];
      r.dTsh := dW[div(j, 18) + 1];
    end if;
  end caseOf;

  model Cases
    Integer k = integer(time + 0.5);
    Case cs = caseOf(k);
    Cycle c = cyc(cs.Te, cs.Tc, cs.dTsh, cs.dTsc, cs.eta);
    Real q_evap "h1 - h4, J/kg";
    Real w_comp "h2 - h1, J/kg";
    Real q_cond "h2 - h3, J/kg";
    Real cop_cool "q_evap/w_comp";
    Real cop_heat "q_cond/w_comp";
  equation
    q_evap = c.h1 - c.h4;
    w_comp = c.h2 - c.h1;
    q_cond = c.h2 - c.h3;
    cop_cool = q_evap/w_comp;
    cop_heat = q_cond/w_comp;
    annotation (experiment(StartTime=0, StopTime=475, Interval=1));
  end Cases;

  // 使える範囲の端。k = 0, 1, 2, ... の入力を edgeOf が返し、種類 kind の関数を edgeVal が呼ぶ（kind 1: saturationPressure(a)、2: saturationTemperature(a)、
  // 3: temperature(setState_phX(a, b))、4: specificEnthalpy(setState_pTX(a, b))）。範囲外でも assert は出ず、値が返る（表は edges.csv）
  record Edge
    Integer kind;
    Real a; Real b;
  end Edge;

  function edgeOf "k-th probe of the range edges"
    input Integer k;
    output Edge r;
  protected
    constant Real kinds[24] = {1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 4, 4, 4, 3};
    constant Real A[24] = {150, 169.85, 200, 300, 370, 374.2, 380, 400, 100, 389.6, 1e6, 4.05e6, 4.1e6, 5e6, 1e5, 1e5, 1e5, 1e5, 8e7, 100, 1e5, 1e5, 1e5, 5e5};
    constant Real B[24] = {0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4e5, 1e6, 0, -1e5, 4e5, 4e5, 300, 600, 100, 3e5};
  algorithm
    if k >= 1 and k <= 24 then
      r := Edge(kind=integer(kinds[k]), a=A[k], b=B[k]);
    else
      r := Edge(kind=0, a=0, b=0);   // k = 0 は使わない行
    end if;
  end edgeOf;

  function edgeVal "value of the k-th probe"
    input Integer k;
    output Real v;
  protected
    Edge e = edgeOf(k);
  algorithm
    if e.kind == 1 then
      v := Medium.saturationPressure(e.a);
    elseif e.kind == 2 then
      v := Medium.saturationTemperature(e.a);
    elseif e.kind == 3 then
      v := Medium.temperature(Medium.setState_phX(e.a, e.b, fill(0, 0)));
    elseif e.kind == 4 then
      v := Medium.specificEnthalpy(Medium.setState_pTX(e.a, e.b, fill(0, 0)));
    else
      v := 0;
    end if;
  end edgeVal;

  model Edges
    Integer k = integer(time + 0.5);
    Edge e = edgeOf(k);
    Real value = edgeVal(k);
    annotation (experiment(StartTime=0, StopTime=24, Interval=1));
  end Edges;

  // 外の表との照合用。NIST の飽和表（data/hvac-refcycle-omc/nist_rows.csv の 8 行）の圧力を入れて、MSL の飽和温度・エンタルピー・エントロピーを出す
  model NistRows
    constant Real pn[8] = {54508, 291280, 298040, 1015100, 1684800, 2631900, 3491000, 4045800};
    Integer k = integer(time + 0.5);
    Real p = pn[min(k, 7) + 1];
    Medium.SaturationProperties sat = Medium.setSat_p(p);
    Real Tsat = sat.Tsat;
    Real h_l = Medium.bubbleEnthalpy(sat);
    Real h_v = Medium.dewEnthalpy(sat);
    Real s_l = Medium.bubbleEntropy(sat);
    Real s_v = Medium.dewEntropy(sat);
    annotation (experiment(StartTime=0, StopTime=7, Interval=1));
  end NistRows;

  // setState_pTX が assert で止まる 2 つの状態（飽和線から 1 K 以内。二相域）。1 つずつ simulate して、omc のメッセージを残す
  model NearSat
    Real h = Medium.specificEnthalpy(Medium.setState_pTX(1.0e5, 247.5, fill(0, 0)));
  end NearSat;

  model TwoPhase
    Real h = Medium.specificEnthalpy(Medium.setState_pTX(5.0e5, 288.0, fill(0, 0)));
  end TwoPhase;
end RefCycleProbe;
