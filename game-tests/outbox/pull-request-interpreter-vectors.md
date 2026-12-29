# --interpret: a vector stored in a struct, array or map is a copy

branch: fix-interpreter-vectors

Hi Alex,

```
fn main() {
	let a = vec2(1.0, 2.0)
	var m = {1: a}
	m[1].x = 9.0
	print(a.x)
}
```

`run`, `build` and `build --release` print `1.0`, `run --interpret` prints `9.0`: the interpreter keeps a vector on the heap, and the map holds the same one. The shader lowering puts copies where it knows the type (`var b = a`, `P { at: a }`, `[a]`, `push`), but it does not see all places. I tried each form alone; these share the vector on main:

- `{1: a}`, `m[k] = a`, `insert(xs, 0, a)`, a payload of an enum, a variable that a closure captures;
- a variable set from `m[k]`, `get`, `pop`, `c ? a : b`, an option, a payload in `match`, a function value or a generic function;
- the items that `map(xs, x => x)` gives.

`value struct` is right in all these places, thanks to `values::copies`. The branch runs the same pass for vectors and matrices, only for the interpreter (also in embedded programs). Compiled code does not change. The functions of the shader prelude get their arguments without copies, as they only read them or change the first one in place, so I see no difference in the time of a loop of vector math.

Test: `tests/ok/vector_copies.fdg`; on main all four parts fail with `--interpret`.

Cheers
