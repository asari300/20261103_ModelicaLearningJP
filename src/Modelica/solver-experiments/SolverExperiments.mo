// S131: ソルバーの掘り下げ資料 L3-1 の実験用モデル。教材の package.mo は変えない（RC と RoomControl はそちらを使う）。
package SolverExperiments
  // 剛い 2 状態の線形系。固有値は -1 と -1000（L1-5 と同じ）。a(0)=1、b(0)=0 の厳密解は
  //   a = exp(-t),  b = (1000/999) * (exp(-t) - exp(-1000 t))
  model Stiff2
    Real a(start=1, fixed=true);
    Real b(start=0, fixed=true);
  equation
    der(a) = -a;
    der(b) = -1000*(b - a);
    annotation(experiment(StopTime=5));
  end Stiff2;
end SolverExperiments;
