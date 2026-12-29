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

1. `long`, `u64`, `i128` and `u128` give x the wide type as a hint, so that `long(n*n)` is computed as a long. For a `? :` this hint is a rule for each arm. Now a choice of floats gets no hint. One of whole numbers gets it as before, so `long(c ? n*n : 1)` still does not overflow and `i128(c ? n : u)` takes an int and a u64.
2. The lowering of vectors did not know the type of a `? :`. Now it has the type of its arms if they are the same number, and a choice of literals counts as a literal, also beside an f16 or a u32, and in `min`, `max` and `clamp` with one. `min(0.1, h)` is now taken like `min(h, 0.1)`.
3. In the checker, a choice of f64 literals becomes f32 like one literal, and the look at the first argument that finds `collections.deque_push_back` or `fixed.q32_abs` sees through a `? :`.
4. The parser takes `{` as the start of a value after the `?`. As before, it needs a `:` on the same line, so `while next()? {` stays what it is.

5. `sqrt(h)` of an f16 or a half vector stopped the compiler ("shader prelude: no function shader_fn_sqrt_f16"), without any choice in it. It works now.

tests/ok/choice_places.fdg has ten tests, also of the sums that must stay long. It passes in every mode and with ASan. I also compared about 28,000 small programs that main accepts. The only differences: beside a u32 or an f16 from a vector a choice now follows the same rules as the value itself, so `min(a, c ? i : j)` and `h+(c ? d : e)` with an f16 h are refused, and `a*(c ? 1 : 3000000000)` with a u32 a wraps as `a*3000000000` does. The branch merges with claude/last-1229 and with the pull request for vector types.

Cheers
