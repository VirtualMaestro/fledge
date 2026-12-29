# long(c ? a : b) refused arms that int(c ? a : b) takes

branch: fix-wide-choice

Hi Alex,

`long`, `u64`, `i128` and `u128` do not take a choice between floats, strs or bools:

```
let a = 1.5
let b = 2.5
print(int(a<b ? a : b))     // 1
print(long(a<b ? a : b))    // FDG0006: the value of this arm must be long, found f64
print(long((a<b ? a : b)*2.0))    // three errors
```

`long(x)` gives x the type long as a hint, so that `long(n*n)` is computed as a long. For a `? :` this hint is a rule that each arm must follow. Now a choice gets no hint, and its whole numbers are widened afterwards as those of any other expression, so `long(c ? n*n : 1)` still does not overflow.

The change is in the checker only, a few lines. The new tests/ok/wide_choice.fdg has the float arms and also the sums that must stay long; it passes in every mode and with ASan.

Cheers
