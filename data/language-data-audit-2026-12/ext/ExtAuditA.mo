within ;
model ExtAuditA
  "S290 audit probe: two outputs (12.9.5.2, 12.9.5.3) and the default mapping of Integer, Boolean, an enumeration and String to C (12.9.1.1)"
  type Mode = enumeration(low, mid, high);
  function two "No function value: both outputs are pointers (12.9.5.2)"
    input Real x;
    input Integer y;
    output Real u1;
    output Integer u2;
  external "C" a_two(x, u1, y, u2)
    annotation(Include = "static void a_two(double x, double *u1, int y, int *u2) { *u1 = 2.0 * x; *u2 = y + 4; }");
  end two;
  function both "A function value and an output parameter (12.9.5.3)"
    input Real x;
    input Integer y;
    output Real fv;
    output Integer o1;
  external "C" fv = a_both(x, y, o1)
    annotation(Include = "static double a_both(double x, int y, int *o1) { *o1 = y + 1; return x * y; }");
  end both;
  function kinds "Integer, Boolean, enumeration and String inputs; the C side adds them with weights"
    input Integer n;
    input Boolean b;
    input Mode m;
    input String s;
    output Real r;
  external "C" r = a_kinds(n, b, m, s)
    annotation(Include = "#include <string.h>
static double a_kinds(int n, int b, int m, const char *s) { return n + 10.0 * b + 100.0 * m + 1000.0 * (double) strlen(s); }");
  end kinds;
  function word "A String as the function value: a pointer to a literal"
    input Integer n;
    output String w;
  external "C" w = a_word(n)
    annotation(Include = "static const char *a_word(int n) { return n > 1 ? \"many\" : \"one\"; }");
  end word;
  function word2 "A String as an output parameter: const char **"
    input Integer n;
    output String w;
  external "C" a_word2(n, w)
    annotation(Include = "static void a_word2(int n, const char **w) { *w = n > 1 ? \"many\" : \"one\"; }");
  end word2;
  function len "Length of a String in C"
    input String s;
    output Real l;
  external "C" l = a_len(s)
    annotation(Include = "#include <string.h>
static double a_len(const char *s) { return (double) strlen(s); }");
  end len;
  Integer k "0 to 4, one step per 5000 s";
  Real z1;
  Integer i2;
  Real fv;
  Integer o1;
  Real r;
  Real l1;
  Real l2;
equation
  k = integer(time / 5000);
  (z1, i2) = two(time, k);
  (fv, o1) = both(time, k);
  r = kinds(k, k > 1, if k > 2 then Mode.high elseif k > 0 then Mode.mid else Mode.low, "ab");
  l1 = len(word(k));
  l2 = len(word2(k));
  annotation(experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 1000));
end ExtAuditA;
