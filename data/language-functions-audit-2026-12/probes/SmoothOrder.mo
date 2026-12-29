within ;
package SmoothOrder
  "S271 audit probes: does omc use smoothOrder (spec 12.7, Annotation 12.1) where a function has no derivative annotation?"
  function rampSO "The set-back ramp of FnHoldNoDer with smoothOrder = 1"
    input Real t;
    output Real y;
  algorithm
    if t <= 3600 then
      y := 18;
    elseif t >= 7200 then
      y := 22;
    else
      y := 18 + 4 * (t - 3600) / 3600;
    end if;
    annotation(smoothOrder = 1);
  end rampSO;
  pure function erfSO "libm erf with smoothOrder = 2 and no derivative annotation"
    input Real x;
    output Real y;
    external "C" y = erf(x);
    annotation(smoothOrder = 2);
  end erfSO;
  model HoldRampSO
    parameter Real C = 1e5;
    Real T;
    Real Q;
  equation
    T = rampSO(time);
    C * der(T) = Q;
    annotation(experiment(StartTime = 0, StopTime = 10800, Tolerance = 1e-10, Interval = 60));
  end HoldRampSO;
  model HoldExtSO
    parameter Real C = 1e5;
    Real T;
    Real Q;
  equation
    T = 20 + 2 * erfSO((time - 7200) / 3600);
    C * der(T) = Q;
    annotation(experiment(StartTime = 0, StopTime = 14400, Tolerance = 1e-10, Interval = 60));
  end HoldExtSO;
end SmoothOrder;
