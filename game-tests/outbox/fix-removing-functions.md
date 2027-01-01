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

The machinery was there already. A function that stores something gets the arena of the loop that calls it (`Facts::pkeep`), and may free there what `pop` and `remove` take out (`kdrops`). A function that stores nothing "keeps nothing", so it never got that arena. Now it does when it takes something out of data that it did not make itself, and so does a function that calls such a one with such data (`Facts::removers`). All the conditions are the old ones: the loop lets it free only when no value of that type may have another place.

Three things had to come with it, or other programs would have lost what they have today:

- Levels outside, frames inside: when a frame called a function that gets the arena, nothing was freed until the next level (`own::inner`). Now the types that such a function frees count like those of the loop itself, and the frames free them. When the level holds a unit (`let last = w.units[i]`), the frames free the old grids as today, and the functions that only take out get no leave there. This helps programs that have no `remove` in a function too, when `step(w)` replaces something in each frame.
- A loop in a function uses the arena of the caller only when it calls nobody who wants that arena too. A function that only takes out may have it now: its own loops do not use the arena, what they take out waits for the round of the caller.
- `step(w)` frees the old grid, and calls `kill(w, id)`. When a unit may have a second place, the loop did not let `step` free at all. The leave has two bits now (`own::Lets`): one for what the function replaces, one for what functions take out that only remove.

And one more: a loop that makes nothing except what it stores (`push(w.log, line)`, then `if len(w.log)>20 { forget(w) }`) was no loop that frees, as it has no waste of its own. Now it is one when a function that it calls takes something out.

Peak memory, Linux:

| | before | after |
|---|---|---|
| tests/memory/removing_functions.fdg: 1,000,000 frames, four new objects in each, `build --release` | 206 MB | 2 MB |
| the same, `fledge run` | 221 MB | 17 MB |
| tests/memory/removing_levels.fdg: levels of 1,000,000 frames in several forms, `build --release` | 223 MB | 2 MB |
| the same, `fledge run` | 237 MB | 17 MB |
| tests/memory/removing_only.fdg: 4,000,000 rounds that only store, `build --release` | 111 MB | 2 MB |
| the same, `fledge run` | 188 MB | 17 MB |

Hot reload is as before: under `--hot` functions do not free for the loop, so nothing changes there and no new edit needs a restart.

An item that a function gives back stays until the next round of the loop, or as long as the place that the loop stores it into.

I tested it with random programs whose functions remove items after they gave them a second name, stored them or gave them back, and with a new generator for levels and frames, where the level still has a name for what a frame removes: some thousand with `fledge run` and some hundred release builds under ASan on this state, all the same as `--interpret`. An earlier state had a fault there that the generator found; the same fault is on main without this change, see "A value that a level holds is freed when its frames remove it from the world". This branch stands on that one, so its change in `kdrops` and its test are in the diff here too.

A call of such a function costs more in `fledge run`, since it asks the runtime for the arena: a tiny function that is called very often and takes nothing out most of the time can take 2 to 4 times as long there. Release builds do not change. New tests: removing_functions.fdg and removing_levels.fdg in tests/ok and tests/memory, and removing_only.fdg in tests/memory.

It touches the lines about `idle` in src/fast.rs that #203 changes too. When one of the two is in, I bring the other up to date.

Cheers
