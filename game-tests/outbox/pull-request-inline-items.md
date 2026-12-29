# `sum(rows, row => keep(w, row))`: rows that are kept are freed with the round

branch: fix-inline-items

Hi Alex,

this prints wrong data in `run` and `build`, and the right data with `--interpret`:

```
fn grab(w: World, row: [int]) -> int {
	push(w.rows, row)
	return len(row)
}

for i in 0..n {
	let rows = [[i], [i, i]]
	w.k += sum(rows, row => grab(w, row))
	..
}
```

`grab` stores its argument as it is, so the caller may only give it values that are older than the round. `Walk::old_at` took `row` for old, because a parameter of an inline function had no entry in `decl`. The loop freed the rows, and `w.rows` pointed to memory that the next round used again (`8,8,8 8` instead of `8,8 8` in the test).

The second one is close to it:

```
let rows = [[i], [i, i]]
let n = sum(rows, row => stash(h, row))
if i%2==0 { w.grid = rows }
push(h.row, 99)
```

`only_used` counted `sum` among the built-ins that only read, so `rows` moved to `w.grid` and `h.row` was no longer the same array: the push is missing in `w.grid[1]`, and with other sizes ASan reports a use after free.

Now a parameter of an inline function is as old as the array whose items it gets, and young if that is not known. `sum` with a function counts as reading only for numbers and texts. A loop that does this with an older array (`sum(w.units, u => see(w, u))`) still frees its rounds; I measured 2 MB after 4,000 and after 20,000.

`tests/ok/inline_items.fdg` has both and fails on main.

Cheers
