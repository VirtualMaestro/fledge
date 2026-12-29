# Loops keep a new value that is stored in an if, or as a part of a literal

branch: fix-read-and-store

Hi Alex,

this loop keeps every path for good, also those that nothing refers to any more:

```
for i in 0..n {
	let path = array(500, i)
	if good(i) { w.cur = Route { cost: 1, path: path } }
}
```

`w.cur.path = path` in the `if` is fine, and so is the store of the `Route` without the `if`. These everyday forms keep their data as well:

- `return Room { size: len(tiles), tiles: tiles }`, `push(w.rooms, Room { .. })`, `w.last = Room { .. }`: the statement that stores `tiles` also reads its length. With `let n = len(tiles)` on a line before, it stays flat.
- `let r = Room { tiles: tiles }`, then `push(w.rooms, r)` or `return r`.
- `if a { w.cur = Room { tiles: tiles } } else { push(w.rooms, Room { tiles: tiles }) }`, also `w.one = tiles` in both branches.
- `Room { tiles: tiles, more: make(i) }`: a variable beside a call.

`spec/memory.md` already says that a variable moves when nothing uses it after the store, also in an `if`. The analysis did it only for a variable that is the whole value, that one statement stores and that this statement names once. In `src/own.rs` it is one rule now (`moves_out`): every statement that stores the variable is the last one to use it, each in a branch of its own, and may read numbers and texts out of it. `gives_new` and `ends` had a rule each and both use this one.

If something uses the value later (`push(path, 9)` after the store), it stays where it is, as before. `tests/ok/store_then_change.fdg` fails without that condition.

Peak memory after 100,000 rounds, 500 numbers in each array, `build --release`:

| store | main | here |
|---|---|---|
| `if good(i) { w.cur = Route { cost: 1, path: path } }` | 196 MB | 2 MB |
| `return Room { size: len(tiles), tiles: tiles }` | 396 MB | 2 MB |
| `let r = Room { .. }`, `return r` | 396 MB | 2 MB |
| `push(w.rooms, Room { size: len(tiles), .. })` | 396 MB | 2 MB |
| a store in each branch of `if` and `else` | 198 MB | 2 MB |
| `Room { tiles: tiles, more: make(i) }` | 200 MB | 2 MB |

What a function gives back (`gives_new`) is now looked into once for a program and not again at each call. Functions that call themselves in many places, or chains of functions with many returns, took very long to compile, on main too.

The interpreters do not free these stores, also not the simple ones, so nothing changes there.

I compared random programs around one value with two or three names (made, put into another, stored in branches, returned, changed through each name at any place) with `--interpret`: about 20,000 programs, 0 wrong. About 350 of them whose C differs from main also ran under ASan without a report. Builds with one condition taken out were a check of the generator, and it finds them.

This branch contains the commit of `fix-inline-items` (rows kept by `sum(rows, row => keep(w, row))`), because it touches the same rule.

It changes what is freed, so if you want nothing of that kind before the release, it can wait.

Cheers
