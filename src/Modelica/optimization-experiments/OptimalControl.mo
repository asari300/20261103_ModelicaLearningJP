// S137: 最適化の掘り下げ資料 L3-4 の実験用モデル。読み込む前に setCommandLineOptions("-g=Optimica") が要る
// （optimization クラスは Optimica の拡張で、旗なしの omc は構文として受け付けない）。
package OptimalControl
  // 手引き（Optimization with OpenModelica、Listing 6）の回分反応器そのまま
  model BatchReactor
    Real x1(start=1, fixed=true, min=0, max=1);
    Real x2(start=0, fixed=true, min=0, max=1);
    input Real u(min=0, max=5);
  equation
    der(x1) = -(u + u^2/2)*x1;
    der(x2) = u*x1;
  end BatchReactor;

  // 目的を optimization クラスの objective で書く形（手引きの Optimica の節）
  optimization BatchReactorClass(objective=-x2)
    extends BatchReactor;
  end BatchReactorClass;

  // 同じ問題で、目的の符号だけ逆（objective=x2）。objective の式が効いているかを見るための対照
  optimization BatchReactorMin(objective=x2)
    extends BatchReactor;
  end BatchReactorMin;

  // 目的を isMayer の注釈で書く形（手引きの「annotations」の節）。u の初期値を start で与える
  model BatchReactorMayer
    Real x1(start=1, fixed=true, min=0, max=1);
    Real x2(start=0, fixed=true, min=0, max=1);
    input Real u(min=0, max=5, start=1);
    Real cost = -x2 annotation(isMayer=true);
  equation
    der(x1) = -(u + u^2/2)*x1;
    der(x2) = u*x1;
  end BatchReactorMayer;

  // 1 状態の熱モデル。36 章の部屋に近いが、内部発熱は一定 0.6 kW、外気は滑らかな正弦（時刻は h）
  // C der(T) = (Tout - T)/R + Qint + q、最小にするのは ∫ ((T - 21)^2 + w q^2) dt、q は 0〜6 kW
  model RoomOCP
    parameter Real R(unit="K/kW") = 3;
    parameter Real C(unit="kWh/K") = 3;
    parameter Real w = 0.002;
    parameter Real setpoint = 21;
    Real T(start=19, fixed=true);
    input Real q(min=0, max=6, start=1);
    Real tout = 5 + 4*sin(2*3.141592653589793*(time - 8)/24);
    Real cost = (T - setpoint)^2 + w*q^2 annotation(isLagrange=true);
  equation
    der(T) = ((tout - T)/R + 0.6 + q)/C;
  end RoomOCP;

  // 同じ問題を、積分を状態 J にして objective=J と書いた形
  model RoomJ
    parameter Real R(unit="K/kW") = 3;
    parameter Real C(unit="kWh/K") = 3;
    parameter Real w = 0.002;
    parameter Real setpoint = 21;
    Real T(start=19, fixed=true);
    Real J(start=0, fixed=true);
    input Real q(min=0, max=6, start=1);
    Real tout = 5 + 4*sin(2*3.141592653589793*(time - 8)/24);
  equation
    der(T) = ((tout - T)/R + 0.6 + q)/C;
    der(J) = (T - setpoint)^2 + w*q^2;
  end RoomJ;

  optimization RoomJClass(objective=J)
    extends RoomJ;
  end RoomJClass;
end OptimalControl;
