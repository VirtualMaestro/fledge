# A called function that takes an item out and stores it through a `let` frees too

branch: fix-taken-in-functions
base: main
kind: pr (draft)

Hi Alex,

a function that stores `push(g.pool, pop(g.units))` frees what it replaces when a loop calls it. With a name for the unit it freed nothing:

```
fn step(w: World, i: int) {
	for k in 0..3 {
		let last = pop(w.units)
		if k<len(w.units) { w.units[k] = last }
	}
	...
}
```

`last` counted as a value from before the call that gets a second place, so the loop of the caller kept every `Unit`. Most functions that go through the units of a world and have such a line are written this way, since they need the unit for something in between. A function without a loop was fine, as its body goes in place of the call.

`taken_lets` in own.rs finds such variables now: what `pop` or `remove` took out of an array, for one store in the same block, or in an `if` right after it. The value has one place all the time, so it is no lent value. When the `if` doesn't store it, it is freed there, like in a loop.

Peak memory of tests/memory/taken_in_functions.fdg (300,000 rounds), Linux:

| | before | after |
|---|---|---|
| `fledge run` | 209 MB | 18 MB |
| `build --release` | 193 MB | 2 MB |

I let random programs run against it, where functions with loops take units out, store them, hold some of them and call each other: 4,500 in `run` against `--interpret`, and 120 in release with ASan. All print the same.

This stands on fix-swap-remove and fix-last-in-place and has their commits. Only the commits after them are new.

Cheers
