// S116: 教材のモデルを 1 か所だけ変えた実験用のモデル。教材の package.mo は変えない。
package OmcBehaviour
  // 演習 03 の問 4: SpringMass の x から fixed=true を外す（start=1 は残す）
  model SpringMassXNotFixed
    parameter Real m(unit="kg")=1;
    parameter Real k(unit="N/m")=1;
    parameter Real d(unit="N.s/m")=0.1;
    Real x(unit="m", start=1);
    Real v(unit="m/s", start=0, fixed=true);
  equation
    der(x)=v;
    m*der(v)=-k*x-d*v;
    annotation(experiment(StopTime=20));
  end SpringMassXNotFixed;

  // 比較用: x も v も fixed=true を外す（初期条件が 2 つ足りない）
  model SpringMassNoneFixed
    parameter Real m(unit="kg")=1;
    parameter Real k(unit="N/m")=1;
    parameter Real d(unit="N.s/m")=0.1;
    Real x(unit="m", start=1);
    Real v(unit="m/s", start=0);
  equation
    der(x)=v;
    m*der(v)=-k*x-d*v;
    annotation(experiment(StopTime=20));
  end SpringMassNoneFixed;

  // 比較用: x の start も無い（start の既定は 0）
  model SpringMassXNoStart
    parameter Real m(unit="kg")=1;
    parameter Real k(unit="N/m")=1;
    parameter Real d(unit="N.s/m")=0.1;
    Real x(unit="m");
    Real v(unit="m/s", start=0, fixed=true);
  equation
    der(x)=v;
    m*der(v)=-k*x-d*v;
    annotation(experiment(StopTime=20));
  end SpringMassXNoStart;

  // 項目 3: experiment 注釈の無いモデル。既定値を見る
  model NoExperiment
    Real v(start=0, fixed=true);
  equation
    der(v)=1-v;
  end NoExperiment;
end OmcBehaviour;
