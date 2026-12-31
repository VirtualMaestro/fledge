# Loops that free: a sorted copy of older items no longer stops a loop from freeing

branch: fix-sorted-copies
base: main

Hi Alex,
the usual way to pick the nearest units is to copy the array, sort the copy and keep it or a part of it:

```
let a = filter(w.units, x => x.id != u.id)
sort_by(a, x => dist(x, u))
w.near = a[..3]
```

Any of these in a frame, also in a function that the frame calls, made the whole loop no keep loop, so all that a frame made stayed until the end. The items were there before the round, but this was known only for `w.near = filter(..)` itself, not for a copy in a variable. `sort_by` was not in the list of uses that are fine, and neither was `map(w.ids, k => w.units[k])`.

It stands on #203 (fix-found-values) and #202 (fix-event-queues), so please take those first; the commits about copies are new. What it does in src/own.rs:

- `gathered`: an array that is new while its items are not. Besides `copy`, `filter` and slices, it knows `map` whose function gives a place: `map(ids, i => w.units[i])`, `map(kids, k => k.unit)`.
- `let a = copy(w.units)` with one store later in the same block is made in the arena of this store, as `let b = [..]` already is. So `push(a, unit(i))` goes there too, and an item of `a` counts as older: `u.target = a[0]`.
- `sort_by` is like `sort` and `reverse`: it only reorders.

The type of the items counts as shared, as for `w.near = filter(..)`, so nothing frees an item while a copy still has it.

Peak memory of tests/memory/sorted_copies.fdg, 1,000,000 frames:

| | before | after |
|---|---|---|
| `build --release` | 433 MB | 2 MB |
| `fledge run` | 462 MB | 18 MB |

Bytes that stay per frame, release build, in small loops with one text of 32 bytes and one of these:

| | before | after |
|---|---|---|
| `w.near = nearest(w, u, 3)`, as above | 231 | 0 |
| `order(w)`: a function that sorts a copy and stores it | 199 | 0 |
| `let c = copy(w.units); sort_by(c, f); u.target = c[0]` | 220 | 0 |
| `let c = filter(w.units, f); push(c, w.sel); w.near = c` | 199 | 0 |
| `w.near = map(ids, k => w.units[k])` | 294 | 0 |
| `let c = filter(..); push(c, unit(i)); w.near = c` | 336 | 136 |

The last one keeps the new unit, because its type is shared now.

I tested it with random programs that make such copies, change them before and after the store, store them in loops, branches and functions: 13,000 with `fledge run` and 1,000 release builds under ASan, all the same as `--interpret`.

It touches the same lines of src/own.rs as #200 and #204 (`only_used` has one more argument). When one of them is in, I bring this branch up to date.

Cheers
