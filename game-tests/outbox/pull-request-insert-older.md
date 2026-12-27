# own: `insert` into an older array is planned like a push
branch: fix-insert-older

Hi Alex,
a loop that puts an item in front of an older array frees nothing, not even what has nothing to do with that array:

```
struct Game { log: [str], tick: int }

fn main() {
	let g = Game { log: [], tick: 0 }
	for i in 0..200000 {
		insert(g.log, 0, $"tick {i}")
		if len(g.log)>10 { pop(g.log) }
		let near = [i, i+1, i+2]
		g.tick += len(near)
	}
	print(g.log[0]+" "+str(g.tick))
}
```

On main this takes 13 MB with `build --release` and 15 MB with `build`, and more with more rounds, while ten lines are alive. The same with `push(g.log, ..)` and `remove(g.log, 0)` is 2 MB. spec/memory.md names a push, a map store and a growing text, and says nothing about `insert`.

The planner in own.rs only knew `push` as a store into an array. The fix treats `insert(a, i, x)` as the same store:
- `own::pushed` gives the array and the value of both calls, and is used wherever the planner asked for `push`.
- Both native backends keep the value in the arena of the array, get room there, and then call `tn_insert`, which no longer has to grow the array.
- The order stays: the array, the position, the value. A position outside of the array is still FDG1001 at the same line.
- A new array that gets an `insert` before it is stored, `let a = [1, 3]`, `insert(a, 1, 2)`, `w.nums = a`, can be made in its place, as with `push`.

tests/memory/insert_older.fdg took 58 MB and takes 2 MB now. tests/ok/insert_older.fdg checks texts, structs, arrays, small values and structs that are copied, at the front, in the middle and at the end, in every mode.

I have merged main into this branch, as it met #36 in one line of `only_used` in own.rs. It also meets #6 in one line of spec/memory.md, so git may ask there; both changes should stay.

Cheers
