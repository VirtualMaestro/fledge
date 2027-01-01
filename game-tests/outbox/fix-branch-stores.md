# What `pop` takes out may be stored in any branch

branch: fix-branch-stores
base: main
kind: pr (draft)

Hi Alex,

after #230 a loop frees with `let x = pop(a)` and `if k<len(a) { a[k] = x }` right after it, and nothing else. But people also write

```
fn kill(w: World, k: int) {
	let last = pop(w.units)
	last.at = k                      // the unit knows its index
	let n = len(w.units)
	if k==n { w.n += 1 } else { w.units[k] = last }
}
```

and each of these differences stopped it: a field of the item that is set, a `let` in between, the store after `else`, in an `else if`, in an inner `if`, a condition that reads the item, or a place of type `Unit?`. Then the loop kept every unit.

`arms_to` in own.rs looks for the way through the `if`s to the one store now. Each branch that leads elsewhere gives the item up, in a first branch too. So `Keep::discard` has an entry for a branch of an `if`, not for the `if`, and may have several items there. Both backends write them at the start of the branch. Functions that a loop calls (#232) use the same search.

Not there yet: a store in both branches, and one in an arm of a `match` or `if let`. These keep the values as before.

Peak memory of tests/memory/branch_stores.fdg (800,000 rounds), Linux:

| | before | after |
|---|---|---|
| `fledge run` | 243 MB | 18 MB |
| `build --release` | 228 MB | 2 MB |

One thing to know: a function that gives up units in a branch now counts as one that frees units. If its caller gives a unit a second place in the same loop (`w.hist[i%2] = w.units[0]`), the loop frees nothing of what that function replaces, as it is already for the plain form. So a few programs keep more than before. In 200 random programs 148 free more now, and 2 less.

Random programs with these forms, with levels that hold units and functions that call each other, print the same in `run` as in `--interpret` (22,000 programs, and some in release with ASan).

This stands on #219, #230, #231 and #232 and has their commits.

Cheers
