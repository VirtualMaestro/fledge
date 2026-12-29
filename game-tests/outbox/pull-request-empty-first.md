# c ? 0.0 : x and c ? [] : xs are refused, the other way round is fine

branch: fix-empty-arm

Hi Alex,

a value without a type of its own takes one from the values before it, but not from those after it. With `x: f32` and `id: u64`:

```
let v = hit ? 0.0 : x                     // the value of this arm must be f64, found f32
let n = first ? 0 : id                    // must be int, found u64
let ws = [0.5, x]                         // an array item must be f64, found f32
let parts = s=="" ? [] : split(s, ",")    // an empty array needs a type: var items: [int] = []
let size = s=="" ? none : find_size(s)    // `none` needs a known type
let rows = [[], [1, 2]]                   // an empty array needs a type
```

Turned round (`hit ? x : 0.0`, `[x, 0.5]`, `[[1, 2], []]`) all of these compile, and so does `0.5*x`, where the checker already looks at the other side first. The special case first is how most people write it, above all in a game where everything is f32.

Now a leading `[]`, `{}`, `none` or number as written takes the type of the first value after it that has one: in `? :` and chains of it, in `match` (arms without names or lines of their own), in arrays and in maps. A number only becomes an f32 or a wider integer, as beside an operator. Nothing changes where the first value has a type or where the place gives one.

It is in the checker only. The later value is checked once ahead, on a copy, as `f32_args` does it, and not deeper than three levels, so the time does not grow with the nesting: a chain of 150 `? :` is checked at once. All .fdg files of the repository check as before.

tests/ok/choice_empty.fdg has eight tests, run in every mode and with ASan. I found these with a table of number expressions in 37 places that want a type (12,000 small programs): what one place takes, all should take.

This stands on top of my pull request for `c ? a : b` (fix-wide-choice), so its commit is in here too.

Cheers
