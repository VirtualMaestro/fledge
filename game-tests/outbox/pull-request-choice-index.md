# `c ? f(x)?[0] : b` does not parse

branch: fix-choice-index
base: claude/last-1229

Hi Alex,

on claude/last-1229 `c ? num(n)? : 3` works already. These do not yet:

```
let a = c ? nums(n)?[0] : 7
let b = c ? num(n)?-1 : 3
let d = c ? num(n)? - 1 : 3
```

They give "unexpected `nums` after the statement; start a new line". The `?` of `nums(n)?` has a `[` after it, which could be a value too, so it counted as a choice of its own and took the only `:`.

Now the parser knows how many `:` the choices around still need, and a `?` that would take one of them passes the error on. What parsed before parses the same, also `c?[1]:[2]` and `c ? d ? [1] : [2] : [3]`: 3,000 random expressions with and without blanks gave no other result than before. Still refused are a few without any blanks, such as `c?[1][0]+f(x)?[0]:3`, and `c ? f(x)? -1 : 3`, where the `? -1` looks like a choice; `f(x)?-1` and `f(x)? - 1` work.

Test: `tests/ok/choice_pass.fdg`.

Cheers
