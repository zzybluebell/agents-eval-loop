// Phase-0 smoke test: like abs_assume.dfy, but the assume is marked {:axiom}.
// That silences Dafny's warning, so `dafny verify` exits 0 on a wrong program.
// Expected: verify passes cleanly, and only `dafny audit` reports the assumption.
method Abs(x: int) returns (y: int)
  ensures y >= 0
  ensures y == x || y == -x
{
  y := x;
  assume {:axiom} y >= 0;
}
