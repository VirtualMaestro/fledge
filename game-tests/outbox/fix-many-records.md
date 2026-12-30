# The time to replace many maps or large arrays grows with the square of their number

branch: fix-many-records
base: claude/next-1229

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

**Fix.** `tn_unbig` still looks at the 16 newest records first, so a loop that replaces a few values works as before. Only when the record is none of these, the loop makes a table from owner to record. New records go into it at the next question. A record found this way stays where it is in the list, which has links in one direction only, and the next map or array of the loop uses it again. That is what the long texts of #177 do already, so this branch stands on #177: please take that one first, then only the last commit is new here. The hash table itself is the one of `tn_young_big`, now with the table as an argument.

After it the time grows in line with the number, I tried it up to 800,000 rows. What the table costs, peak memory in MB, Linux, 1 thread, 20,000 values each replaced four times:

| program | before | here |
|---|---|---|
| the one above | 21.3 | 23.2 |
| `for e in es { e.tags = {..} }` | 17.1 | 19.2 |
| `es[i] = {..}` | 11.5 | 13.0 |
| `c.cells = array(1100, i)` | 177.8 | 179.3 |

**Tests.** `tests/memory/many_records.fdg` replaces and removes 50,000 maps and 1,500 arrays in all these ways, also in a function that frees in the region of its caller. It is done at once here; without the fix I stopped it after 400 seconds. TESTS

`d.text += piece` in a field or an item is still quadratic, as memory.md says. I looked at about 60 other kinds of loops for the same problem (push, pop, maps, texts, callbacks, `delete`, channels, tasks, JSON) and found no more.

Cheers
