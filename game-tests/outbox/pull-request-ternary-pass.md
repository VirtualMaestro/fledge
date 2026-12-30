# `c ? f(x)? : b` does not parse

branch: fix-ternary-pass
base: main

Hi Alex,

```
fn num(n: int) -> int! {
	if n<0 { fail("negative") }
	return n
}

fn pick(c: bool, n: int) -> int! {
	let a = c ? num(n)? : 3
	return a
}

fn main() { print(pick(true, 1) ?? 0) }
```

gives FDG0002: "unexpected `num` after the statement; start a new line". The other side is fine: `c ? 3 : num(n)?`. So is `c ? (num(n)?) : 3`, but the message does not lead there.

`at_ternary` looks ahead for the `:` and counted every `?` on the way as a choice of its own, so the `?` of `num(n)?` took the only `:`. Now a `?` counts only when a value can follow it. For `f(x)?[0]`, `f(x)?-1` and `f(x)?(1)`, which can be read both ways, the parser knows how many `:` the choices around still need, and a `?` that would take one of them passes the error on.

What parsed before parses the same: `c?[1]:[2]`, `c ? d ? [1] : [2] : [3]`.

Test: `tests/ok/choice_pass.fdg`.

Cheers
