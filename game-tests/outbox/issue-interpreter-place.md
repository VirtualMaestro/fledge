# --interpret loses a store into a value struct when its right side replaces that struct

Hi Alex,

```
value struct V {
	x, y: f64
}

fn hit(a: [V]) -> f64 {
	a[0] = V { x: 100.0, y: 200.0 }
	return 0.5
}

fn main() {
	let a = [V { x: 1.0, y: 2.0 }]
	a[0].x = hit(a)
	print(a[0].x, a[0].y)
}
```

`run` and `build --release` print `0.5 200.0`, `--interpret` prints `100.0 200.0`. The same with a field instead of an item (`h.t.x = heal(h)`).

`spec/values.md` says that the place is fixed before the right side runs, so I think `0.5 200.0` is right: the place is the `x` of item 0. The interpreter and the VM keep each value struct in a block of its own. `a[0] = V {..}` puts a new block there, and then `0.5` goes into the old one, which nobody sees any more.

It would be right without a special case if a store of a value struct wrote into the block that is there, instead of putting in a new one. That would also help its memory: `a[i] = v` in a loop leaves about 57 bytes a round in `--interpret` when the loop is one that frees nothing, and compiled code leaves none. I did not do it myself, as it changes how the interpreter stores every value struct and you know better what else counts on a new block there (frozen values, constants). If you like the idea I can send a PR after 1.0.

Cheers
