// S194: L3-4 の「objective= が効かない」の原因を切り分けるモデル。読み込む前に setCommandLineOptions("-g=Optimica") が要る。
// BatchReactor は手引き（Optimization with OpenModelica）の回分反応器そのまま。クラスは目的の書き方だけが違う。
package OptimalCauses
  model BatchReactor
    Real x1(start=1, fixed=true, min=0, max=1);
    Real x2(start=0, fixed=true, min=0, max=1);
    input Real u(min=0, max=5);
  equation
    der(x1) = -(u + u^2/2)*x1;
    der(x2) = u*x1;
  end BatchReactor;

  // V0: S137 の書き方（時刻の引数なし、startTime・finalTime なし）
  optimization V0(objective=-x2)
    extends BatchReactor;
  end V0;

  // V1 以降（V1・V2・V4・R1）は finalTime を宣言した BatchReactorT・RoomJT を使う（宣言が無いと "Variable finalTime not found in scope" で読み込めない）
  model BatchReactorT
    extends BatchReactor;
    parameter Real startTime = 0;
    parameter Real finalTime = 1;
  end BatchReactorT;

  // V1: 手引きの Optimica の例の形（終端の値 x2(finalTime) と startTime・finalTime）
  optimization V1(objective=-x2(finalTime), startTime=0, finalTime=1)
    extends BatchReactorT;
  end V1;

  // V2: x2(finalTime) だけ（startTime・finalTime なし）
  optimization V2(objective=-x2(finalTime))
    extends BatchReactorT;
  end V2;

  // V3: startTime・finalTime だけ（objective の式は時刻の引数なし）
  optimization V3(objective=-x2, startTime=0, finalTime=1)
    extends BatchReactor;
  end V3;

  // V4: 符号を逆にした対照（V1 と同じ形で objective=x2(finalTime)。最小化なら x2 が 0 側へ行くはず）
  optimization V4(objective=x2(finalTime), startTime=0, finalTime=1)
    extends BatchReactorT;
  end V4;

  model RoomJ
    parameter Real R = 3;
    parameter Real C = 3;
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

  model RoomJT
    extends RoomJ;
    parameter Real startTime = 0;
    parameter Real finalTime = 24;
  end RoomJT;

  // R0: S137 の書き方
  optimization R0(objective=J)
    extends RoomJ;
  end R0;

  // R1: 終端の値 J(finalTime) と startTime・finalTime
  optimization R1(objective=J(finalTime), startTime=0, finalTime=24)
    extends RoomJT;
  end R1;

  model RoomBase
    parameter Real R = 3;
    parameter Real C = 3;
    parameter Real w = 0.002;
    parameter Real setpoint = 21;
    Real T(start=19, fixed=true);
    input Real q(min=0, max=6, start=1);
    Real tout = 5 + 4*sin(2*3.141592653589793*(time - 8)/24);
  equation
    der(T) = ((tout - T)/R + 0.6 + q)/C;
  end RoomBase;

  // R2: 積分の項 objectiveIntegrand（状態 J を持たない形）
  optimization R2(objectiveIntegrand=(T - 21)^2 + 0.002*q^2, startTime=0, finalTime=24)
    extends RoomBase;
  end R2;
end OptimalCauses;
