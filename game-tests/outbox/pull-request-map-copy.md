# Copies of a map hold their own value structs

branch: fix-map-copy

Hi Alex,

a copy of a map shares its value structs with the original:

```
value struct P {
	x: f64
}

fn main() {
	let m = {1: P { x: 1.0 }}
	let a = copy(m)
	m[1].x = 9.0
	print(a[1].x)
}
```

This prints `9.0` in every mode. With arrays it prints `1.0`, as `spec/values.md` says ("a value struct is never shared"), and so does the map if the change is `m[1] = P { x: 9.0 }`. A game that keeps the last frame with `before = copy(now)` sees both frames move.

`freeze(m)` and the copies for other threads (`spawn` arguments, `wait`, `send`, `mutex`) do the same in compiled code; the interpreter is right there. After `let f = freeze(m)` a change `m[1].x = 9.0` changes `f[1].x` too. And a map that comes through a channel points into the memory of the task that sent it:

```
value struct V {
	x: f64
}

fn producer(c: chan[{int: V}], n: int) {
	for i in 0..n {
		let m = {1: V { x: f64(i) }}
		let junk = map(range(0, 50), j => str(j+i))
		send(c, m)
		if len(junk)==0 { break }
	}
	close(c)
}

fn main() {
	let c: chan[{int: V}] = channel(4)
	spawn producer(c, 1000)
	let all: [{int: V}] = []
	for g in c { push(all, g) }
	var s = 0.0
	for g in all { s += g[1].x }
	print(s)
}
```

`run` and `build --release` print `999000.0`, `--interpret` prints `499500.0`. The address sanitizer often reports a read of freed memory.

The value of an entry is in a box, and `tn_map_copy` copied only the pointer. Now the copy gets boxes of its own: `tn_map_own` in compiled code, `copy_plan` in the interpreter and the VM, as for arrays. The description of a map for `freeze` and threads (`Desc::ent` in `src/conc.rs`) said that such a value is plain, so the pointer was copied; now it says that it is a block of its own, as for captured values. Maps of a type that the program deletes had this already (`tn_del_boxes`).

- Two tests in `tests/ok/value_mutable.fdg`: `copy` with nested value structs, vectors and generic ones, which fails in all three modes on main; `spawn`, `wait`, `send` and `freeze`, which fails in compiled code.
- A copy that a loop drops stays flat. A copy in a field, `g.before = copy(g.now)`, keeps the old one as on main (the limit in `spec/memory.md`), and now its boxes too: 138 bytes more a frame with 9 entries.
- Maps of numbers, texts, arrays and shared structs are copied as before.
- `spec/values.md` names maps in that sentence too.

Cheers
