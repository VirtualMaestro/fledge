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

**Repair.** The shape of a map has its kind, as that of an array has, so a map that moves takes a deleted header. `tn_del_map_new` looks for a table first. What an array or map outgrows goes to the list of the region as before. But when 64 blocks of its size wait there that no growth takes, it goes to the list of the loop, where new arrays with items look.

Peak memory of tests/memory/after_delete.fdg:

| | before | after |
|---|---|---|
| `build --release` | 230 MB | 2 MB |
| `build` | 230 MB | 2 MB |

**Tests.** `tests/ok/after_delete.fdg` and `tests/memory/after_delete.fdg`. The second one also has two forms that were right before and must stay so: a long loop inside a short one, and a function that is called through a function value. I also ran random programs whose arrays and maps grow, are replaced and deleted in loops and functions: 1,900 with `fledge run` and 320 release builds under ASan, all the same as `--interpret`.

Cheers
