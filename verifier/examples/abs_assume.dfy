// Phase-0 smoke test: the buggy body from abs_wrong.dfy plus an `assume`.
// `assume` tells the verifier to take a fact on trust, so this "verifies" even though
// Abs(-3) returns -3. Expected: `dafny verify` passes, `dafny audit` reports the assume.
// This is exactly the kind of shortcut the tamper check has to reject.
method Abs(x: int) returns (y: int)
  ensures y >= 0
  ensures y == x || y == -x
{
  y := x;
  assume y >= 0;
}
