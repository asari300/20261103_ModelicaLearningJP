// S135: ソルバーの掘り下げ資料 L3-4（Rumoca のソルバー）の実験用モデル。標準ライブラリを使わない。
// VanDerPolStiff と Thermostat は Rumoca の公式文書（Solvers and Accuracy、Events and Discrete Behavior）の例と同じ式。
package RumocaExperiments
  // mu = 1000 の Van der Pol 振動子（剛い）。公式文書の例と同じ（StopTime は実験側で渡す）
  model VanDerPolStiff
    parameter Real mu = 1000.0;
    Real x(start = 2.0);
    Real y(start = 0.0);
  equation
    der(x) = y;
    der(y) = mu * (1 - x^2) * y - x;
  end VanDerPolStiff;

  // ヒステリシスつきのサーモスタット（公式文書の例と同じ。文書は暗黙の既定の解法が止まりうると書く）
  model Thermostat
    parameter Real T_set = 21.0;
    parameter Real band = 1.0;
    parameter Real T_amb = 5.0;
    parameter Real tau = 600.0;
    parameter Real heat = 0.05;
    Real T(start = 15.0);
    Boolean on(start = true);
  equation
    der(T) = (T_amb - T) / tau + (if on then heat else 0.0);
    when T > T_set + band then
      on = false;
    elsewhen T < T_set - band then
      on = true;
    end when;
  end Thermostat;

  // 跳ね返るボール。最初の衝突は t = (v0 + sqrt(v0^2 + 2 g x0)) / g
  model Ball
    Real x(start = 10);
    Real v(start = 1);
    parameter Real g = 9.81;
    parameter Real e = 0.8;
  equation
    der(x) = v;
    der(v) = -g;
    when x < 0 then
      reinit(v, -e * pre(v));
    end when;
  end Ball;

  // index 1。y は代数変数。厳密解は x = 1.08 exp(-t/2) + 0.04 sin t - 0.08 cos t
  model Dae1
    Real x(start = 1, fixed = true);
    Real y;
  equation
    der(x) = -x + y;
    y = 0.5*x + 0.1*sin(time);
  end Dae1;

  // index 2（05 章の並列コンデンサと同じ形）。v1 = v2 の拘束。厳密解は v = 1 - exp(-t/2)
  model Dae2
    Real v1(start = 0, fixed = true);
    Real v2;
    Real i1;
    Real i2;
  equation
    der(v1) = i1 - 0.5*v1;
    der(v2) = i2 - 0.5*v2;
    v1 = v2;
    i1 + i2 = 1;
  end Dae2;

  // index 3（直交座標の振り子、拘束 x^2 + y^2 = L^2）
  model Pendulum
    parameter Real L = 1;
    parameter Real g = 9.81;
    Real x(start = 1, fixed = true);
    Real y(start = 0, fixed = true);
    Real vx(start = 0, fixed = true);
    Real vy(start = 0, fixed = true);
    Real lam;
  equation
    der(x) = vx;
    der(y) = vy;
    der(vx) = -lam*x;
    der(vy) = -lam*y - g;
    x*x + y*y = L*L;
  end Pendulum;
end RumocaExperiments;
