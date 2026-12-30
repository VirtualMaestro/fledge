# Comment for issue #72: a callback that collects

(comment for issue #72, no greeting)

One more shape for this list, and I think for games it is the most common one: a query that takes a callback, and a callback that pushes what it gets into a local array. Everything made around it stays for ever, here 19 KB a frame, in every mode:

```
struct Unit { x: int, name: str }

fn near(units: [Unit], x: int, f: fn(Unit) -> bool) {
	for u in units {
		if abs(u.x-x)<50 {
			if !f(u) { return }
		}
	}
}

fn target(units: [Unit], x: int) -> Unit? {
	let found: [Unit] = []
	near(units, x, u => take(found, u))
	return len(found)>0 ? found[len(found)/2] : none
}

fn take(l: [Unit], u: Unit) -> bool {
	push(l, u)
	return true
}

fn main() {
	let units = map(range(0, 1000), i => Unit { x: i*7%1000, name: $"unit {i}" })
	var n = 0
	for frame in 0..int(args()[0]) {
		for x in 0..10 {
			if let u = target(units, x*100) { n = (n+u.x+frame)%1000 }
		}
	}
	print(n)
}
```

Peak memory after 1,000 and 10,000 frames:

| | 1,000 | 10,000 |
|---|---|---|
| as above | 21 MB | 191 MB |
| the loop of `near` written out in `target`, no callback | 1.8 MB | 1.8 MB |

It follows from rule 9 in spec/memory.md, so it is a limit and no fault. `take` stores into a captured value, so its type is not quiet, a call of that type makes `near` wild, and `near` makes `target` and the loop in `main` wild. All callbacks of one type count together: one that collects is enough for all the others of `fn(Unit) -> bool`.

What I think would solve most of it: a third kind of type between quiet and unknown. All functions of such a type store only into what they captured or got, never into module-level variables. For a call `f(x)` of such a type `links.rs` can put `f`, the arguments and the result into one class and note a store into that class, instead of `wild = true`. The closure is already in one class with what it captured, so `found` above is seen as made in the round. Where the class may be older than the round, all stays as it is now.

A loop that frees replaced values would have to treat such a call as it does today, because the callback may have pushed an old text somewhere.

I have not written it: it touches `fast.rs`, `links.rs` and `own.rs`, and that is nothing for the last day before 1.0. If you like the idea I can do it for 1.1.
