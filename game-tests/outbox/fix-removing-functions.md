# Loops that free: a function that only removes items frees them

branch: fix-removing-functions
base: main

Hi Alex,
in most games a function takes dead units, old shots and so on out of the world:

```
fn kill(w: World, id: int) {
	for i in 0..len(w.units) {
		if w.units[i].id==id {
			remove(w.units, i)
			return
		}
	}
}
```

The same `remove` in the main loop frees the unit. In a function it did not: the unit, its texts and its arrays stayed until the program ended. spec/memory.md had this as a limit for maps, but arrays had it too. It was the same for `pop`, for `while` loops that cut a list, and when `step(w)` called `kill(w, id)`, and when the function gives the item back: `fn next(q: Queue) -> Item? { .. return remove(q.items, 0) }`.

The machinery was there already. A function that stores something gets the arena of the loop that calls it (`Facts::pkeep`), and may free there what `pop` and `remove` take out (`kdrops`). A function that stores nothing "keeps nothing", so it never got that arena. Now it does when it takes something out, and so does a function that calls such a one (`Facts::removers`). All the conditions are the old ones: the loop lets it free only when no value of that type may have another place.

Peak memory of tests/memory/removing_functions.fdg, 1,000,000 frames, four new objects in each:

| | before | after |
|---|---|---|
| `build --release` | 206 MB | 2 MB |
| `fledge run` | 221 MB | 18 MB |

Hot reload is as before: under `--hot` functions do not free for the loop, so nothing changes there and no new edit needs a restart.

An item that a function gives back stays until the next round of the loop, or as long as the place that the loop stores it into.

I tested it with random programs whose functions remove items after they gave them a second name, stored them or gave them back: 10,000 with `fledge run` and 1,000 release builds under ASan, all the same as `--interpret`. New tests: tests/ok/removing_functions.fdg and tests/memory/removing_functions.fdg.

It touches the lines about `idle` in src/fast.rs that #203 changes too. When one of the two is in, I bring the other up to date.

It can wait for 1.1.

Cheers
