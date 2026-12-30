# The time to replace many maps or large arrays grows with the square of their number

branch: fix-many-records
base: main

Hi Alex,
this one is about time, not memory. A loop that replaces maps, or arrays of more than 4 KB, in older data gets slower and slower the more of them there are:

```
struct Row { name: str, tags: {str: int}, k: int }

struct Tab { rows: [Row] }

fn trow(i, r: int) -> Row = Row { name: str(i), tags: {"a": i, "b": r}, k: i }

fn main() {
	let n = int(args()[0])
	let t = Tab { rows: [] }
	for r in 0..4 { t.rows = map(range(0, n), i => trow(i, r)) }
	print(len(t.rows))
}
```

Twice the rows take about four times as long, and more once the list does not fit in the cache. With 20,000 rows, each with a small map, the program seems to hang. The same happens with `e.tags = {..}` for each entity, `m[k] = {..}`, `remove(m, k)` and `chunk.cells = array(1100, 0)`, in `run` and `build --release`, also on main.

**Cause.** Every map, and every array of more than 4 KB, has a record in the list of its region. `tn_unbig` searches this list from the newest one for each value that is freed. When a table is replaced, the old maps are at the far end, behind all the new ones.

**Fix.** `tn_unbig` still looks at the 16 newest records first, so a loop that replaces a few values works as before. Only when the record is none of these, the loop makes a table from owner to record. It is filled from the newest record on, and only as far as the one that is asked for, so a question never takes more steps than the walk did. The list has links in one direction only, so a record found through the table is marked `TN_GONE` first. When there are half as many of these as living ones, one walk takes them all out and their blocks go to the free lists as before. The hash table is the one of `tn_young_big`, now with the table as an argument.

What is freed, and when, stays the same. Only the search for it is new, so I hope it can still go into 1.0.

After it the time grows in line with the number, I tried it up to 800,000 rows. What the table costs, peak memory in MB, Linux, 1 thread, 20,000 values each replaced four times:

| program | before | here |
|---|---|---|
| the one above | 21.3 | 23.5 |
| `for e in es { e.tags = {..} }` | 17.3 | 21.3 |
| `es[i] = {..}` | 11.4 | 12.9 |
| `c.cells = array(1100, i)` | 177.8 | 179.2 |

**Tests.** `tests/memory/many_records.fdg` replaces and removes maps and large arrays in all these ways, also in a function that frees in the region of its caller. It takes minutes without the fix and is done at once with it. `tests/memory/record_rounds.fdg` checks that the records themselves do not pile up over many rounds. I also ran the random programs of our generators with a compiler that always uses the table, against `run` and under ASan, and compared the memory of a few hundred programs with main for few and for many rounds: no difference in the results, and the memory is the same but for the table. growth.py finds the same cases as its list, also with that compiler.

The table costs most where a loop replaces maps and also keeps making many new ones: 32 to 64 bytes for each map or large array that the loop made. In the worst program I could think of, one that logs 80 new maps a frame, the peak was 1.2 to 1.4 times that of main.

`d.text += piece` in a field or an item is still quadratic, as memory.md says. I looked at about 60 other kinds of loops for the same problem (push, pop, maps, texts, callbacks, `delete`, channels, tasks, JSON) and found no more.

Cheers
