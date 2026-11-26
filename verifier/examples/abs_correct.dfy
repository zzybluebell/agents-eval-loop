// Phase-0 smoke test: a correct implementation that should verify.
// Spec: the result is never negative and is either x or -x, i.e. |x|.
// Not covered: speed; overflow does not arise because Dafny's int is unbounded.
method Abs(x: int) returns (y: int)
  ensures y >= 0
  ensures y == x || y == -x
{
  if x < 0 {
    y := -x;
  } else {
    y := x;
  }
}
