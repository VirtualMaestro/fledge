# A loop that stores what a function found keeps nothing of its rounds any more: `u.target = nearest(w, u)`

branch: fix-found-values
base: main

Hi Alex,
most games have a function that looks for something, and store what it gives:

```
fn weakest(w: World) -> Unit {
	var best = w.units[0]
	for u in w.units { if u.hp < best.hp { best = u } }
	return best
}
...
for frame in 0..n {
	w.log = $"frame {frame} of many"
	w.sel = weakest(w)
}
```

`w.sel = w.units[k]` is fine in a keep loop: the unit was there before the round. But the loop could not know this of what `weakest` gives, so it was no keep loop, and all that a frame made stayed until the end: the log line, each text and array. The same went for `Unit?`, for an array of units that a function fills, and for `var best` in the loop itself.

Now each function has a summary (`Find` in src/own.rs): does every `return` give a value from the data of its parameters? Then the call is as old as these arguments. The value may also stand in a new one: `Unit?`, `Hit { unit: u, at: p }`, `filter(..)`, or an array that the function fills with `push(out, u)`. Then only this new part moves into the arena of the loop, with `tn_keep_made`, and the units stay where they are. Their type counts as shared, as with a store of `w.units[k]`, so nothing frees a unit. When a type is among both the new parts and the older ones, there is no summary, because `tn_keep_made` goes by the type.

An enum never changes, so a copy of it is as good as the old one. That is why a function may also give the state that was there or a new one, as state machines do: `g.state = next(g, g.state)`. A search that calls itself, `for k in t.kids { if let u = seek(k, id) { return u } }`, works too. A function that sometimes gives a unit that it made has no summary. Hot reload starts the program again when an edit takes the summary away.

Peak memory of tests/memory/found_values.fdg, 1,000,000 frames:

| | before | after |
|---|---|---|
| `build --release` | 401 MB | 2 MB |
| `fledge run` | 449 MB | 18 MB |

Bytes that stay per frame, release build, in small loops with one text of 32 bytes and one of these:

| | before | after |
|---|---|---|
| `w.sel = weakest(w)` | 32 | 0 |
| `u.target = find(w, id)` | 31 | 0 |
| `if let t = find(w, id) { u.target = t }` | 52 | 0 |
| `w.near = strong(w, 5)` | 126 | 0 |
| `g.state = next(g, g.state)` | 32 | 0 |
| `for u in w.units { u.target = find(w, id) }` | 283 | 0 |
| `for t in filter(w.units, f) { t.target = w.units[k] }` | 136 | 0 |

I tested it with random programs whose functions find, make, or do both, and also put something new into the world first: 16,000 with `fledge run` and 1,400 release builds under ASan, all the same as `--interpret`. New tests: tests/ok/found_values.fdg, tests/memory/found_values.fdg and a case in tests/hot.sh.

This is the largest of these changes, so it can well wait for 1.1.

Cheers
