# After a `delete`, arrays and maps that a loop makes again grow without end

branch: fix-after-delete
base: main

Hi Alex,

in two cases a program with `delete` keeps memory that it gave back. The results are right, only the memory grows.

**1. `delete` of a map, and then a map with entries in its place.**

```
for frame in 0..1000000 {
	delete w.near
	w.near = {"a": frame, "b": 1}
}
```

This is just what `delete` is for, and it keeps about 80 bytes per round, more with larger maps. With `w.near = {}` it was right. The new map is made in the round and then moves to the older data, and there it took a new header and not the deleted one. `tn_del_map_new` with entries did not look for a free table either.

**2. Any `delete` in the program, and an array literal that grows in a loop.**

```
let first = ["x"]
delete first
...
	w.path = [frame, 1, 2, 3]
	push(w.path, 4)
```

After the first `delete` all growth goes through `tn_del_grow`, which puts the outgrown items on the list of the region. But a literal takes its items from the list of the loop, so the first list only gets longer.

**Repair.** The shape of a map has its kind, as that of an array has, so a map that moves takes a deleted header. `tn_del_map_new` looks for a table first. What an array or map outgrows goes to the list of the region as before, and the items of a new array are looked for there too when the loop has none, if this run of the loop made the block and so can free it again. A program without `delete` has almost none of this code: one test of an address.

Peak memory of tests/memory/after_delete.fdg:

| | before | after |
|---|---|---|
| `build --release` | 230 MB | 2 MB |
| `build` | 230 MB | 2 MB |

**Tests.** `tests/ok/after_delete.fdg`, `tests/memory/after_delete.fdg` and `after_delete_grid.fdg`. The memory tests also have three forms that take little memory on main and must stay so: a long loop inside a short one, a function that is called through a function value, and a hundred arrays that are deleted and filled side by side. I also ran random programs whose arrays and maps grow, are replaced and deleted in loops and functions: 1,400 with `fledge run` and 240 release builds under ASan, all the same as `--interpret`.

Cheers
