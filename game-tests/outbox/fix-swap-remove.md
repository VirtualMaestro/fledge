# Removing an item by putting the last one in its place frees it

branch: fix-swap-remove
base: main
kind: pr (draft)

Hi Alex,

the usual fast way to take a dead unit out of a list:

```
fn kill(w: World, k: int) {
	let last = pop(w.units)
	if k<len(w.units) { w.units[k] = last }
}
```

In a loop each dead unit stays in memory for good, with its name and its lists, and no other value of that type is freed in the loop either. `remove(w.units, k)` is fine, and so is `filter`, but this is what people write when the list is long.

own.rs already knows `let x = pop(a)` followed by `if keep { push(b, x) }`: the item moves on the true branch and is dropped on the other. It took only a `push` that stands alone in the branch. Now a store into an item, a field or a map entry is as good, the branch may do more, and there may be an `else`. Nothing before the store may leave the branch, as then the item would be neither stored nor dropped.

Peak memory of tests/memory/swap_out.fdg (1,500,000 rounds), Linux:

| | before | after |
|---|---|---|
| `fledge run` | 207 MB | 18 MB |
| `build --release` | 191 MB | 2 MB |

4,500 random programs with such branches print the same in `run` and `--interpret`, and 60 of them in release with ASan.

In a release build an `if` with more than 100 `else if` after it is written side by side (`chain` in cgen.rs). It drops the item too now, and `Keep::check` counts these drops, so a backend that forgets one stops.

The other way to write it, `a[k] = a[len(a)-1]`, then `pop(a)`, is in #231, and functions with loops of their own are in #232.

Cheers
