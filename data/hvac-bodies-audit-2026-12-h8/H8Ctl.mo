within ;
package H8Ctl "Control for the S240 audit (hvac eighth pages, symbol h8): the stagnating collector with the downstream boundary at a different temperature. Needs RenewablesExperiments.mo to be loaded first. MSL 4.1.0, Buildings 12.1.2"

  model StagSink30 "the stagnating collector (CollectorDyn) with the sink boundary at 30 degC instead of 20 degC"
    extends RenewablesExperiments.CollectorDyn(sink(T = 303.15));
  end StagSink30;

  model StagSink10 "the same with the sink boundary at 10 degC"
    extends RenewablesExperiments.CollectorDyn(sink(T = 283.15));
  end StagSink10;

end H8Ctl;
