within ;
package Events
  "S271 audit probes: does a comparison or an if inside a function make events? (spec 12.8, GenerateEvents)"
  function stepFn "Set point by if on the argument"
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
  end stepFn;
  function stepGen "The same with GenerateEvents = true"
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
    annotation(GenerateEvents = true);
  end stepGen;
  function slowFn "Rate of a state: 1 below 0.5, 0.5 above"
    input Real x;
    output Real y;
  algorithm
    if x < 0.5 then
      y := 1;
    else
      y := 0.5;
    end if;
  end slowFn;
  function slowGen "The same with GenerateEvents = true"
    input Real x;
    output Real y;
  algorithm
    if x < 0.5 then
      y := 1;
    else
      y := 0.5;
    end if;
    annotation(GenerateEvents = true);
  end slowGen;
  model TimeFn "if on time inside a function, time passed as an argument"
    Real T(start = 18, fixed = true);
  equation
    1800 * der(T) = stepFn(time) - T;
    annotation(experiment(StartTime = 0, StopTime = 10800, Tolerance = 1e-8, Interval = 60));
  end TimeFn;
  model TimeGen "the same, GenerateEvents = true"
    Real T(start = 18, fixed = true);
  equation
    1800 * der(T) = stepGen(time) - T;
    annotation(experiment(StartTime = 0, StopTime = 10800, Tolerance = 1e-8, Interval = 60));
  end TimeGen;
  model TimeInline "the same if written in the model: events expected"
    Real T(start = 18, fixed = true);
  equation
    1800 * der(T) = (if time <= 3600 then 18 elseif time >= 7200 then 22 else 18 + 4 * (time - 3600) / 3600) - T;
    annotation(experiment(StartTime = 0, StopTime = 10800, Tolerance = 1e-8, Interval = 60));
  end TimeInline;
  model StateFn "if on a state inside a function"
    Real T(start = 0, fixed = true);
  equation
    der(T) = slowFn(T);
    annotation(experiment(StartTime = 0, StopTime = 2, Tolerance = 1e-8, Interval = 0.02));
  end StateFn;
  model StateGen "the same, GenerateEvents = true"
    Real T(start = 0, fixed = true);
  equation
    der(T) = slowGen(T);
    annotation(experiment(StartTime = 0, StopTime = 2, Tolerance = 1e-8, Interval = 0.02));
  end StateGen;
  model StateInline "the same if written in the model"
    Real T(start = 0, fixed = true);
  equation
    der(T) = if T < 0.5 then 1 else 0.5;
    annotation(experiment(StartTime = 0, StopTime = 2, Tolerance = 1e-8, Interval = 0.02));
  end StateInline;
end Events;
