# Wrong values in a map after any `delete`: two maps share one table

branch: fix-deleted-tables
base: main

Hi Alex,
this one gives a wrong result without any error, on main and on the branch for 1.0:

```
struct W { a: {int: int}, b: {int: int} }
fn main() {
	let t = [1]
	delete t
	let w = W { a: {}, b: {} }
	for i in 0..3 {
		w.a = {}
		w.b = {}
		w.b[7] = 7
		for k in 0..5 { w.a[k] = k }
		print(join(map(keys(w.a), k => str(k)), " "), "|", join(map(keys(w.b), k => str(k)), " "))
	}
}
```

The second line should be `0 1 2 3 4 | 7`. `run` and `build --release` print `0 1 2 3 4 | 0`. With text keys it can also stop with "bad memory access".

**Cause.** Once a program has run a `delete`, all arrays and maps grow through the lists of blocks that were given back. `tn_del_map_grow` puts the table that a map has outgrown there. When the map belongs to a loop that frees what it replaces, `tn_map_put_drop` then puts the same table on the list of the loop as well. So it is handed out twice, and two maps write into it. Arrays do not have this: `tn_grow_in` returns first.

**Repair.** `tn_map_put_drop` leaves the table alone when growth goes that way.

**Tests.** `tests/ok/deleted_tables.fdg` fails on main. I also wrote random programs with maps and arrays that grow and are replaced in a loop, next to some `delete`: 269 of 4,000 gave a wrong result on main, none with this. Memory does not grow: 300,000 rounds of such a loop need 2 MB in release.

Cheers
