# Loops that free: a queue of events that loses its first items no longer grows

branch: fix-event-queues
base: main

Hi Alex,
a loop that cuts an array of enums, or copies an array of structs, never gave its memory back:

```
enum Event {
	Quiet
	Say(str)
	Hit(Blow)
}
...
for frame in 0..n {
	push(g.queue, event(frame))
	if len(g.queue)>8 { g.queue = g.queue[1..] }
}
```

With `[[int]]` or an array of structs, `g.queue[1..]` and `filter` are fine: only the new array is kept, and what is left out is freed. For an array of enums or options, and for `copy` of an array of structs, there was no such rule, so the whole loop was no keep loop, and everything that a frame made stayed until the end.

The items of such an array are pointers too, and the runtime already handles them (`tn_drop_rest` goes by the shape of the item). So the fix is one condition in `shallow_copy` in src/own.rs: `copy`, `filter` and a part of an array now take arrays of arrays, structs, enums and options alike. One of these around another, `filter(g.queue[1..], f)`, counts as well.

Peak memory of tests/memory/event_queues.fdg, 1,000,000 frames:

| | before | after |
|---|---|---|
| `build --release` | 417 MB | 2 MB |
| `fledge run` | 439 MB | 18 MB |

With 4,000,000 frames it is the same after the fix.

Bytes that stay per frame, release build, in small loops with one of these:

| | before | after |
|---|---|---|
| `push(w.q, Say(..)); if len(w.q)>5 { w.q = w.q[1..] }` | 189 | 0 |
| the same with a struct in the event | 325 | 0 |
| the same with an array of `Unit?` | 178 | 0 |
| `w.q = filter(w.q, f)` | 105 | 0 |
| `w.q = copy(w.q[2..])` when it is full | 136 | 0 |
| `w.near = copy(w.units)` | 199 | 0 |

`let c = copy(w.units)`, a change of `c` and then `w.near = c` still grows. I left this for another time.

I tested it with random programs that fill and cut such arrays, with items that have a name or a second place: 13,500 with `fledge run` and 1,350 release builds under ASan, all the same as `--interpret`. New tests: tests/ok/event_queues.fdg and tests/memory/event_queues.fdg. The paragraph in spec/memory.md is updated.

Cheers
