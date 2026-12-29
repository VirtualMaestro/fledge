# Loops keep a value whose store also reads its length, or that goes through a second name

branch: fix-read-and-store

Hi Alex,

this loop keeps the array of every room for good, although `w.rooms` is emptied:

```
fn build(w: World, i: int) -> Room {
	var tiles: [int] = []
	for k in 0..500 { push(tiles, i+k) }
	return Room { size: len(tiles), tiles: tiles }
}

for i in 0..n {
	push(w.rooms, build(w, i))
	if len(w.rooms)>20 { w.rooms = [] }
}
```

With `let n = len(tiles)` on a line before the `return`, or without `size`, it stays flat. The analysis wants the statement that stores a variable to name it exactly once, so `len(tiles)` beside `tiles: tiles` makes it give up. The same happens with `push(w.rooms, Room { .. })`, `w.last = Room { .. }` and `w.grid[0] = Room { .. }`, in the loop itself and in a function.

The second form that kept everything has one more name: `let r = Room { tiles: tiles }`, then `push(w.rooms, r)` or `return r`.

What changes in `src/own.rs`:

- The statement may also read numbers and texts out of the variable, as other statements could already (`stores_once`).
- The value of a `let` may have a variable in it that has no other name and that nothing uses after that `let`. Then both move together. If something does use it later (`push(tiles, 9)` after the store of r), the value stays where it is, as before: `tests/ok/store_then_change.fdg` fails without this condition.

Peak memory, 500 numbers in each room, `build --release`:

| store | rounds | main | here |
|---|---|---|---|
| `return Room { size: len(tiles), tiles: tiles }` | 10,000 | 43 MB | 2 MB |
| | 100,000 | 397 MB | 2 MB |
| `let r = Room { .. }`, `return r` | 100,000 | 397 MB | 2 MB |
| `push(w.rooms, Room { .. })` | 100,000 | 397 MB | 2 MB |
| `let r = Room { .. }`, `w.grid[0] = r` | 100,000 | 395 MB | 2 MB |

The interpreters do not free these stores, also not the simple ones, so nothing changes there.

I compared random programs around one value with two or three names (made, put into another, stored, returned, changed through each name at any place) with main, in `run` and `--interpret`, and those whose C differs also under ASan: FUZZ. Three builds with one condition taken out were a check of the generator; it found two of them, and the third gave the same C.

It changes what is freed, so if you want nothing of that kind before the release, it can wait.

Cheers
