# A new value stored in a free place of a pool is freed when it is replaced

branch: fix-pool-stores
base: main
kind: pr (draft)

Hi Alex,

the usual pool of a game looks for a free place, stores the new unit there and stops:

```
fn place(w: World, u: Unit) {
	for i in 0..len(w.units) {
		if w.units[i].hp==0 {
			w.units[i] = u
			return
		}
	}
	push(w.units, u)
}

for i in 0..n { place(w, Unit { .. }) }
```

A loop that calls this frees nothing, so all that it makes stays, 50 to 75 bytes for each small unit and the rest of the frame on top. The same happens when the loop is written in place and ends with `break`. There were two reasons:

1. own.rs takes a store in an inner loop as one that may happen again, so u could get two places. But with `break` or `return` after it on every way this is the last thing that happens to u. Now `after` follows where a `break` and a `return` go to, also out of two loops, as in the search through a grid. It also knows the form with a flag: `done = true`, `break`, and after the loop `if !done { push(w.units, u) }`.
2. splice.rs puts the body of a function that only stores what it gets in place of the call, but not when a `return` stands in a loop. Now it does, for functions that give nothing, an int, a long or a bool. So `let at = place(w, u)` with the index works, and `n += place(w, u)` too.

Peak memory of tests/memory/pool_stores.fdg (1,000,000 rounds), Linux:

| | before | after |
|---|---|---|
| `fledge run` | 330 MB | 18 MB |
| `build --release` | 253 MB | 2 MB |

To see that nothing is freed too early I compared some 7,000 random programs with such loops, flags and functions in `run` and `--interpret`, and 200 of them in release with ASan. No difference. The same generator finds the error when I break the new rules on purpose.

What is left: a call inside a larger expression, as in `w.n = w.n+place(w, u)` or `if place(w, u) { .. }`, stays a call, and then the loop frees as little as before.

This stands on "A list that a function read or filled before the loop stores it is freed when it is replaced" (branch fix-made-by-calls) and has its commits too. Only the last three commits are new.

Cheers
