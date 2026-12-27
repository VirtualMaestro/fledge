# own: map and filter of a stream are planned as the loop that they are
branch: fix-stream-values

Hi Alex,
`w.rows = map(stream, f)` in a loop keeps every array that it replaces, and the loop then frees nothing at all:

```
struct Src { at: int, end: int }
struct Row { n: int, xs: [int] }
struct World { rows: [Row] }

fn next(s: Src) -> int? {
	if s.at>=s.end { return none }
	s.at += 1
	return s.at
}

fn main() {
	let w = World { rows: [] }
	var s: long = 0
	for i in 0..1000000 {
		w.rows = map(Src { at: 0, end: 3 }, z => Row { n: z, xs: [z, i] })
		s += w.rows[2].xs[1]
	}
	print(s)
}
```

On main this takes 175 MB. The same loop written by hand (`let a: [Row] = []`, `for z in .. { push(a, ..) }`, `w.rows = a`) takes 2 MB, and so does `map` of an array.

The checker turns `map` of a stream into a block with this loop, as the value of an expression. The planner in own.rs does not look into such a block, so it takes the value for one that it does not know.

The fix:
- `own::stream_values` puts the block in front of its statement when the block is the first thing that the statement computes. `let a = map(q, f)` fills `a` itself.
- The order stays as it is: in `w.lists[at()] = map(q, f)` the place is found first, so `w.lists` and `at()` get a `let` before the block. `w.n += len(map(q, f))` on a field is left as it was, because `w.n` is read before the stream.
- The array that `map` and `filter` fill is a `let` now and no `var`: it is never set again, and the planner only follows a `let`.
- One line in spec/memory.md names the two among the values that are made in place.

A `filter` of an array of structs still keeps its values, as spec/memory.md says, also when that array comes from a stream.

tests/memory/stream_values.fdg took 147 MB and takes 13 MB now; the rest is the case of the pull request `fix-array-blocks`, and with both it is 2 MB. tests/ok/stream_values.fdg checks the order and the values, also for streams in streams, in every mode.

Cheers
