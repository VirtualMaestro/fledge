# Wrong result: `a[0] = a[1]` in a loop makes a copy when `a` is one of two arrays

branch: fix-same-array
base: main

Hi Alex,
this one gives a wrong result on main, in `run` and in `build --release`:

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

`within` in src/own.rs lets such a store stand in a loop that frees, because the item is as old as the array says, whatever that is. But a few lines on, the loop asks `keeps_as_is` for the same value. That can't say how old `a` is, since it comes from a `? :`, so the value was moved like a new one, which copies a struct. Now a store of `within` keeps the value as it is. (`w.units = filter(w.units, f)` moves as before, there the array is new.)

With `let a = w.units` it was right already, and so was a store into another array.

The repair is one condition. I tested it with 3,000 random programs that swap and move items between arrays, all the same as `--interpret`. New test: tests/ok/same_array.fdg, the first of its tests fails on main.

I think it belongs in 1.0, it is a repair only.

Cheers
