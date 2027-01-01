# Three messages that lead the wrong way

branch: fix-small-messages

Hi Alex,

three small things that an agent runs into:

- `fledge test --release FILE` and `fledge run --release FILE` were accepted, but made no release build. They only left out `ensures` and `invariant`. I believed for a while that I was testing the C backend with it, and tests/algorithms.sh and tests/vk.sh did too. Now it is an error, like `-g`: "--release works only with build". `fledge run FILE --release` still gives it to the program.
- A value in a text that is too long or too deep, `$"{a+a+ .. }"` with more than 3,000 operators, was reported as FDG0001: "`{` in a $"..." string starts a value, and .. is not one; write `{{`", and for some of them `fledge fix` then wrote `{{ }}` around it. Now it is FDG0002, "this expression is too long; split it with a variable", as outside of a text.
- `let s: [str] = a` for a `[int]` a said "to convert all items, write map(items, x => x)". With that the next error came. It says `x => str(x)` now, `x => int(x)` for an `[f64]` that should be ints, and nothing in other cases. `x => x` stays where it works: wider numbers, a `T?`, an interface. I tried it for 500 pairs of types.

The tests are in `tests/fix.sh`. In tests/algorithms.sh I took `--release` out, and tests/vk.sh makes a real release build of its test now. That means the packages have no test through C in CI. I ran all of them once that way, 258 tests in 86 files, and all are right. The script for it takes half a minute; I can add it if you want it in CI.

Cheers
