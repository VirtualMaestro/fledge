# A value that a level holds is freed when its frames remove it from the world

branch: fix-held-by-level

Hi Alex,

this program crashes with FDG1033 (`fledge run`, `build` and `build --release`; `--interpret` is right):

```
fn play(w: W, from: int) {
	for level in from..from+3 {
		push(w.units, unit(level+1000))
		let first = w.units[len(w.units)-1]
		for i in 0..40 {
			w.grid = [i, i+1, i+2]
			w.n += len($"garbage {i}")
			if len(w.units)>2 { remove(w.units, 0) }
			push(w.units, unit(i))
		}
		print(first.name)        // freed already
	}
}
```

with `play(w, k*3)` called in a loop. `first` is taken out of the array in frame 2, and the frames free it, though the level still uses it.

`own::inner` lets the frames free what they replace when nothing around them can hold such a value. It looks at the types of what the loop frees. `frees` had planned the `remove` for the loop (`Target::OuterOr`), but `kdrops` then wrote `Target::Outer` over it, and `inner` passes over those. So `Unit` was missing among the types, and `first` did not count as a holder. In a loop that has the arena while it runs (`Keep::over`) both wait in the same list, so the plan of `frees` stays now.

In such a loop the old values wait for the next level now, also the grids. The same holds for `for u in w.units` around the frames, and, when the frames remove text keys from a map, for a variable with a text in it.

Without such a variable the frames free more than before. Frames that only take out and add did not free at all until the next level, as `inner` saw nothing to free there. Peak memory of tests/memory/level_frames.fdg, levels of 500,000 frames, Linux:

| | before | after |
|---|---|---|
| `build --release` | 136 MB | 2 MB |
| `fledge run` | 142 MB | 16 MB |

I found it with random programs that have levels, frames, and a value of the level that is used after the frames. 5 of 5,500 gave a wrong result on main; with this change 4,000 new ones and those 5 are right, and 60 under ASan. The tests are `tests/ok/level_holds.fdg` and `tests/memory/level_frames.fdg`.

Cheers
