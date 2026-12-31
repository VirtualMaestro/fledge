# Loops that free: a map that a function fills keeps its table for good

branch: fix-map-tables
base: main

Hi Alex,
an inventory or a score counts like this:

```
fn found(q: Quest, what: str) { q.got[what] = get(q.got, what, 0)+1 }
...
if frame%2==0 { w.quest = quest(frame) }
found(w.quest, "wood")
```

When the loop replaces the quest, it frees it with the table of its map. But the next map, which the function fills, took new memory for its table: 184 bytes with each new map, more for larger ones. Without the function, `w.quest.got["wood"] = ..` in the loop itself, it was right.

`tn_map_put_in`, which such a function calls, did not look at the lists of freed blocks, and it did not give back a table that the map outgrows. `tn_grow_in` does both for arrays, and `tn_map_put_drop` for a map in the loop. Now `tn_map_put_in` goes there when the arena is one of a loop that frees. That is all, two lines in src/runtime.c.

spec/memory.md says already that what a map outgrows is freed, so the page stays as it is.

Peak memory of tests/memory/map_tables.fdg, 1,000,000 frames:

| | before | after |
|---|---|---|
| `build --release` | 150 MB | 2 MB |
| `fledge run` | 164 MB | 17 MB |

It stands on #212 (after a `delete`, both together would give the same table back twice), so please take that one first.

I tested it with random programs that hold keys, texts and values of maps while loops and functions replace them: 3,000 with `fledge run` and 500 release builds under ASan, all the same as `--interpret`. New tests: tests/ok/map_tables.fdg and tests/memory/map_tables.fdg.

Cheers
