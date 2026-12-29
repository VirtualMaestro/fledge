# c ? [] : xs is refused, c ? xs : [] is fine

branch: fix-empty-arm

Hi Alex,

a value without a type of its own takes one from the values before it, but not from those after it:

```
let parts = s=="" ? [] : split(s, ",")    // an empty array needs a type: var items: [int] = []
let size = s=="" ? none : find_size(s)    // `none` needs a known type
let rows = [[], [1, 2]]                   // an empty array needs a type
let links = {"a": [], "b": ["a"]}         // the same
```

Turned round (`s!="" ? split(s, ",") : []`, `[[1, 2], []]`) all of these compile. The special case first is how most people write it, and the message does not help there, since it asks for a type at a place that has none.

Now a leading `[]`, `{}` or `none` takes the type of the first value after it that has one: in `? :`, in `match` (arms without names or lines of their own), in arrays and in maps. Nothing changes where the first value has a type or where the place gives one.

It is in the checker only: the later value is checked once ahead, on a copy, as `f32_args` does it. For a long chain the time grows with the square of its length at most, because the type then goes down as a hint. tests/ok/choice_empty.fdg has five tests, run in every mode and with ASan.

It stands on top of my pull request for `c ? a : b` (fix-wide-choice).

Cheers
