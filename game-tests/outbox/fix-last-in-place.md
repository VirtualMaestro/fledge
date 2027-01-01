# `a[k] = a[len(a)-1]` and then `pop(a)` frees the item that was replaced

branch: fix-last-in-place
base: main
kind: pr (draft)

Hi Alex,

the other way to remove item k quickly, and the one that people know from other languages:

```
w.units[k] = w.units[len(w.units)-1]
pop(w.units)
```

Between the two lines the last item has two places, so a loop that does this frees no value of that type, for as long as it runs. Each unit that dies stays.

Now a small rewrite in splice.rs turns the two lines into

```
let last = pop(w.units)
if k<len(w.units) { w.units[k] = last }
```

which the loop understands. Both items are read before that, so a wrong k stops the program at the same line with the same message, with an empty list too (tests/fix.sh checks this in all modes). It also takes `let n = len(a)-1` before it, and `if k<n` or `if k!=n` around the store. k has to be a number, a variable or a field. A list whose place the store itself may change stays as it is written: `g[g[0][0][0]]`, or `n.kids[0].kids`, where `n.kids[0]` may be n. `-g` and `--hot` keep the lines as they are written, like the calls.

Peak memory of tests/memory/swap_out.fdg (1,500,000 rounds), Linux:

| | before | after |
|---|---|---|
| `fledge run` | 299 MB | 18 MB |
| `build --release` | 284 MB | 2 MB |

4,000 random programs with these forms print the same in `run` and `--interpret`, and 80 of them in release with ASan.

This stands on #230 and has its commits too. New is only "Loops that free: a[k] = a[len(a)-1] with pop(a) after it takes the last item out first".

Cheers
