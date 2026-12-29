within ;
model ExtAuditB
  "S290 audit probe: arrays without an explicit call (the size_t follows the array), a matrix in row-major order, an output array, and a function without Include"
  function sumv "No explicit call: a pointer and one size_t (12.9.1.2); the C name is the Modelica name"
    input Real x[:];
    output Real s;
  external "C"
    annotation(Include = "#include <stddef.h>
static double sumv(const double *x, size_t n) { double s = 0; size_t i; for (i = 0; i < n; i++) s += (i + 1) * x[i]; return s; }");
  end sumv;
  function mat "A 2 x 3 matrix goes to C in row-major order"
    input Real a[:, :];
    output Real r;
  external "C" r = b_mat(a, size(a, 1), size(a, 2))
    annotation(Include = "#include <stddef.h>
static double b_mat(const double *a, size_t n, size_t m) { return 100.0 * (double) n + 10.0 * (double) m + a[1 * m + 0] / 10.0 + a[0 * m + 1] / 100.0; }");
  end mat;
  function fill "An output array is allocated by the caller; C gets a pointer and the size"
    input Real a;
    output Real y[3];
  external "C" b_fill(a, y, size(y, 1))
    annotation(Include = "#include <stddef.h>
static void b_fill(double a, double *y, size_t n) { size_t i; for (i = 0; i < n; i++) y[i] = a * (double) (i + 1); }");
  end fill;
  function noinc "No Include of its own: omc writes the prototype; the body is defined (not static) in the Include of another function"
    input Real x;
    output Real y;
  external "C" y = b_noinc(x);
  end noinc;
  function carrier "Carries the definition of b_noinc, with the prototype omc generates"
    input Real x;
    output Real y;
  external "C" y = b_carrier(x)
    annotation(Include = "double b_noinc(double x) { return x + 0.5; }
static double b_carrier(double x) { return x; }");
  end carrier;
  Real s;
  Real r;
  Real y[3];
  Real w;
  Real c;
equation
  s = sumv({time, 1.0, 2.0});
  r = mat([1, 2, 3; 4, 5, 6] * (1 + time));
  y = fill(time);
  w = noinc(time);
  c = carrier(time);
  annotation(experiment(StartTime = 0, StopTime = 20, Tolerance = 1e-10, Interval = 5));
end ExtAuditB;
