within ;
package H6Ctl "Controls for the S236 audit (hvac sixth pages, symbol h6). Needs NominalExperiments.mo and StorageExperiments.mo to be loaded first. MSL 4.1.0, Buildings 12.1.2"

  function f "y = 2 x, annotated with an inverse that is NOT the true inverse (g is y/3)"
    input Real x;
    output Real y;
  algorithm
    y := 2*x;
    annotation(Inline = false, smoothOrder = 2, inverse(x = g(y = y)));
  end f;

  function g
    input Real y;
    output Real x;
  algorithm
    x := y/3;
    annotation(Inline = false, smoothOrder = 2, inverse(y = f(x = x)));
  end g;

  function f2 "the same y = 2 x without the inverse annotation"
    input Real x;
    output Real y;
  algorithm
    y := 2*x;
    annotation(Inline = false, smoothOrder = 2);
  end f2;

  model InvTest "y = f(x), y = 5: with the annotation omc returns g(5) = 5/3; solving f numerically gives 2.5"
    Real x;
    Real y = 5;
  equation
    y = f(x);
  end InvTest;

  model NoInvTest "the same without the annotation"
    Real x;
    Real y = 5;
  equation
    y = f2(x);
  end NoInvTest;

  model MixS60 "NominalExperiments.MixingNearZero with the sink at 60 degC (the sensor shares the connection of the sink)"
    extends NominalExperiments.MixingNearZero(sink(T = 333.15));
  end MixS60;

  model MixS60Th3 "the same, built with --flowThreshold=1e-3"
    extends MixS60;
  end MixS60Th3;

  model FarSmall "NominalExperiments.FarFromNominal with m_flow_nominal 0.01"
    extends NominalExperiments.FarFromNominal(mNom = 0.01);
  end FarSmall;

  model FarBig "NominalExperiments.FarFromNominal with m_flow_nominal 100"
    extends NominalExperiments.FarFromNominal(mNom = 100);
  end FarBig;

  model FarHuge "NominalExperiments.FarFromNominal with m_flow_nominal 1e5 (m_flow_small/1e3 = 0.01 kg/s, above the actual flow of 0.001 kg/s)"
    extends NominalExperiments.FarFromNominal(mNom = 1e5);
  end FarHuge;

end H6Ctl;
