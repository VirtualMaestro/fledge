# Three messages that lead the wrong way

branch: fix-small-messages

Hi Alex,

three small things that an agent runs into:

- `fledge test --release FILE` and `fledge run --release FILE` were accepted, but made no release build. They only left out `ensures` and `invariant`. I believed for a while that I was testing the C backend with it. Now it is an error, like `-g`: "--release works only with build". After the file name `--release` still belongs to the program.
- A value in a text that is too long, `$"{a+a+ .. }"` with more than 3,000 operators, was reported as FDG0001: "`{` in a $"..." string starts a value, and .. is not one; write `{{`". Now it is FDG0002, "this expression is too long; split it with a variable", as outside of a text.
- `let s: [str] = a` for a `[int]` a said "to convert all items, write map(items, x => x)". With that the next error came. It says `x => str(x)` now, `x => int(x)` for an `[f64]` that should be ints, and nothing where there is no such conversion. `x => x` stays where it is right.

The tests are in `tests/fix.sh`.

Cheers
