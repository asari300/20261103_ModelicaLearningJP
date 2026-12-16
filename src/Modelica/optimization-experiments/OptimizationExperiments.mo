// S137: 最適化の掘り下げ資料 L3-1・L3-3・L3-4 の実験用モデル。教材の package.mo は変えない。
package OptimizationExperiments
  // 36 章の部屋（src/Python/examples/hvac_capstone.py の simulate、1 ステップ MPC）と同じ離散の収支。
  // 時刻は秒。0.25 h = 900 s ごとに 1 回、MPC の暖房量と次の室温を決める（前進 Euler）。連続の状態は持たない。
  model RoomMPC
    parameter Real R(unit="K/kW") = 2 "thermal resistance";
    parameter Real cap(unit="kW") = 6 "heater upper limit";
    parameter Real setpoint(unit="degC") = 21;
    parameter Real C(unit="kWh/K") = 3;
    parameter Real COP = 3;
    parameter Real w = 0.002 "MPC penalty on heat^2";
    parameter Real dt(unit="h") = 0.25;
    discrete Real T(start=19, fixed=true) "room temperature, degC";
    discrete Real energy(start=0, fixed=true) "electric energy so far, kWh";
    discrete Real dev(start=0, fixed=true) "sum |setpoint - T| dt so far, K h";
    discrete Integer n(start=0, fixed=true);
  protected
    Real hour, tout, qint, loss, free, gain, heat;
  algorithm
    assert(R > 0, "resistance must be finite and positive");
    when sample(0, 900) then
      if pre(n) < 96 then
        hour := pre(n)*dt;
        tout := 5 + 4*sin(2*3.141592653589793*(hour - 8)/24);
        qint := 0.3 + (if hour >= 8 and hour < 18 then 0.7 else 0);
        loss := (tout - pre(T))/R;
        gain := dt/C;
        free := pre(T) + dt*(loss + qint)/C;
        heat := max(0, min(cap, gain*(setpoint - free)/(gain*gain + w)));
        energy := pre(energy) + heat*dt/COP;
        dev := pre(dev) + abs(setpoint - pre(T))*dt;
        T := pre(T) + dt*(loss + qint + heat)/C;
        n := pre(n) + 1;
      end if;
    end when;
    annotation(experiment(StopTime=86400));
  end RoomMPC;

  // -override で何が効くかを調べる小さなモデル。y_* は der(y_*) = パラメータ を 1 s 積分した値で、積分の後の値が各パラメータの値になる
  model OverrideProbe
    parameter Real a = 2 "plain";
    parameter Real b = 3*a "depends on a";
    final parameter Real f = 5 "final";
    parameter Real e = 7 "Evaluate=true" annotation(Evaluate=true);
    parameter Real g = 2*e "depends on an evaluated parameter";
    parameter Integer n = 2 "array size";
    parameter Boolean useA = true "condition of an if-equation";
    Real x[n];
    Real y_a(start=0, fixed=true), y_b(start=0, fixed=true), y_f(start=0, fixed=true), y_e(start=0, fixed=true),
         y_g(start=0, fixed=true), y_n(start=0, fixed=true), y_size(start=0, fixed=true), y_if(start=0, fixed=true);
    Real y_expr(start=0, fixed=true);
    Real rate_if;
  equation
    for i in 1:n loop
      x[i] = i;
    end for;
    der(y_a) = a;
    der(y_b) = b;
    der(y_f) = f;
    der(y_e) = e;
    der(y_g) = g;
    der(y_n) = n;
    der(y_size) = size(x, 1);
    der(y_if) = rate_if;
    if useA then
      rate_if = 1;
    else
      rate_if = 2;
    end if;
    der(y_expr) = if useA then 10 else 20;
    annotation(experiment(StopTime=1));
  end OverrideProbe;

  // 33 章の 1R1C（fig_identification.py の C・G・TOUT・Q）。閉形式 T = TOut + (Q/G)(1 - exp(-t G/C))。
  model Room1R1C
    parameter Real C(unit="J/K") = 1e6;
    parameter Real G(unit="W/K") = 100;
    parameter Real TOut(unit="degC") = 5;
    parameter Real Q(unit="W") = 1500;
    Real T(unit="degC", start=5, fixed=true);
  equation
    C*der(T) = G*(TOut - T) + Q;
    annotation(experiment(StopTime=10000));
  end Room1R1C;

  // 手引き（Parameter Sensitivities with OpenModelica）の Listing 8 そのまま
  model LotkaVolterra
    Real x(start=5, fixed=true), y(start=3, fixed=true);
    parameter Real mu1=5, mu2=2;
    parameter Real lambda1=3, lambda2=1;
  equation
    0 = x*(mu1 - lambda1*y) - der(x);
    0 = -y*(mu2 - lambda2*x) - der(y);
  end LotkaVolterra;
end OptimizationExperiments;
