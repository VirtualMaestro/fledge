# Wrong result and use after free: an item that a loop stores back into its array

branch: fix-same-array
base: main

Hi Alex,
two faults of `within` in src/own.rs, both on main, in `run` and in `build --release`. The first gives a wrong result:

```
for i in 0..4 {
	let e = map(range(0, 40), k => [k, i])
	let a = i%2==0 ? w.units : w.dead
	a[0] = a[1]
	a[0].id += len(e)
	print(a[0].id, a[1].id)
}
```

`--interpret` prints `41 41` in the first round, the others `41 1`: after `a[0] = a[1]` the two places have two different units.

`within` lets such a store stand in a loop that frees, because the item is as old as the array says, whatever that is. But a few lines on, the loop asks `keeps_as_is` for the same value. That can't say how old `a` is, since it comes from a `? :`, so the value was moved like a new one, which copies a struct. Now a store of `within` keeps the value as it is. (`w.units = filter(w.units, f)` moves as before, there the array is new.)

With `let a = w.units` it was right already, and so was a store into another array.

The second is a bad memory access:

```
fn put(b: Buf, w: World, more: int) {
	if more > 0 {
		put(b, w, more-1)
		return
	}
	let x = b.items[0]
	b.items = w.units
	b.items[1] = x
}
```

By the text, x goes back into its own array. But `b.items` is another array by then. When a loop calls this with a new `b`, x is of the round, `w.units` is older, and the next round reads memory that is gone (FDG1033 or wrong values). It has to be a function that does not stand in the loop itself, here because it calls itself.

`within` compared the two places only by their text. Now `moved_on` looks at what runs between the read and the store. If anything there may put another array on the way to the place, a store, a `pop` or a `sort` of a type on that way, also in a function that is called, the store counts as any other. A place that starts and ends with a variable, as `a[n]`, can't change like that.

I tested it with 8,000 random programs that move items between arrays and put other arrays in their place, and 1,000 release builds under ASan. All give the same as `--interpret`. New test: tests/ok/same_array.fdg, two of its four tests fail on main.

Cheers
