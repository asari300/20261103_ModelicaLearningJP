within ;
model RangeSizeB
  "size of an array expression, size((1:N) .- 1, 1): this one does not build on omc 1.27.2 (CI run 52441958705): the generated C calls add_alloc_integer_array_scalar, which is not declared, and clang stops; the original RangeProbe failed because of it (language arrays, L1-1)"
  parameter Integer N = 5;
  Integer nB = size((1:N) .- 1, 1) "(1:N) .- 1 is the array 0, 1, ..., N-1: N elements";
  annotation(
    uses(Modelica(version = "4.1.0")),
    experiment(StartTime = 0, StopTime = 1, Tolerance = 1e-10, Interval = 1));
end RangeSizeB;
