within ;
package Vector
  "S271 audit probes: automatic vectorization (spec 12.4.6) with sizes that differ, and with a function of two outputs"
  function add "Scalar function of two inputs"
    input Real a;
    input Real b;
    output Real s;
  algorithm
    s := a + b;
  end add;
  function two "Two outputs"
    input Real a;
    output Real s;
    output Real d;
  algorithm
    s := a + 1;
    d := a - 1;
  end two;
  model SameSize "two arrays of the same size: vectorized"
    Real s[3] = add({1.0, 2.0, 3.0}, {10.0, 20.0, 30.0});
    annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-8, Interval = 1));
  end SameSize;
  model ArrayAndScalar "one array and one scalar: the scalar is used as it is"
    Real s[3] = add({1.0, 2.0, 3.0}, 10.0);
    annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-8, Interval = 1));
  end ArrayAndScalar;
  model SizeMismatch "two arrays of different sizes: the call is invalid (step 4 of 12.4.6)"
    Real s[3] = add({1.0, 2.0, 3.0}, {10.0, 20.0});
    annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-8, Interval = 1));
  end SizeMismatch;
  model TwoOutputs "a function with two outputs called with an array: not a scalar-valued function"
    Real s[3];
    Real d[3];
  equation
    (s, d) = two({1.0, 2.0, 3.0});
    annotation(experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-8, Interval = 1));
  end TwoOutputs;
end Vector;
