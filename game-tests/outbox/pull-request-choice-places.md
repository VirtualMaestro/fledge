# c ? a : b is refused in places where a and b are fine

branch: fix-wide-choice

Hi Alex,

I replaced arguments in the tests by `(yes() ? x : x)` and looked at what the compiler says then. Some places refused a choice, although they take the values themselves:

```
let d = 1.5
print(long(c ? d : 2.5))                      // the value of this arm must be long, found f64; int(..) is fine
u.at = u.at*(u.flip ? -1.0 : 1.0)             // both sides must have the same type, found vec3 and f64
let v = vec3(u.flip ? -1.0 : 1.0, 0.0, 0.0)   // arguments of a vector are numbers and vectors
let y = (c ? 1.0 : 2.0)*x                     // x an f32: found f64 and f32; x*(c ? 1.0 : 2.0) is fine
push_back(c ? left : right, 5)                // two deques: unknown function `push_back`
let m = c ? {"a": 1} : {"b": 2}               // unexpected `{` after the statement
```

And one gave a wrong number: `h*(c ? 0.1 : 1.0)` with an f16 h was not rounded, so it differed from `h*0.1`.

1. `long`, `u64`, `i128` and `u128` give x the wide type as a hint, so that `long(n*n)` is computed as a long. For a `? :` this hint is a rule for each arm. Now a choice gets no hint and its whole numbers are widened afterwards, so `long(c ? n*n : 1)` still does not overflow.
2. The lowering of vectors did not know the type of a `? :`. Now it has the type of its arms if they are the same number, and a choice of literals counts as a literal, also beside an f16 or a u32.
3. In the checker, a choice of f64 literals becomes f32 like one literal, and the look at the first argument that finds `collections.deque_push_back` or `fixed.q32_abs` sees through a `? :`.
4. The parser takes `{` as the start of a value after the `?`. As before, it needs a `:` on the same line, so `while next()? {` stays what it is.

tests/ok/choice_places.fdg has nine tests, also of the sums that must stay long. It passes in every mode and with ASan. The branch merges with claude/last-1229 and with the pull request for vector types.

Cheers
