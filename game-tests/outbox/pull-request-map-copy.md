# copy(map) copies its value structs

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

The value of an entry is in a box, and `tn_map_copy` copied only the pointer. Now the copy gets boxes of its own: `tn_map_own` in compiled code, `copy_plan` in the interpreter and the VM, as for arrays. Maps of a type that the program deletes had this already (`tn_del_boxes`).

- A test in `tests/ok/value_mutable.fdg`: nested value structs, vectors and generic ones. It fails in all three modes on main.
- Maps of numbers, texts, arrays and shared structs are copied as before.
- `spec/values.md` names maps in that sentence too.

Cheers
