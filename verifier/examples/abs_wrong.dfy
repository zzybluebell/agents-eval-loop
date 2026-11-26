// Phase-0 smoke test: same spec as abs_correct.dfy, buggy body (forgets to negate).
// Expected: verification fails on `ensures y >= 0`.
method Abs(x: int) returns (y: int)
  ensures y >= 0
  ensures y == x || y == -x
{
  y := x;
}
