# Vectors and matrices work wherever a value has such a type

branch: fix-vector-types

Hi Alex,

vector operations were refused in many ordinary places, because the shader lowering runs before types are known and only follows variables, fields, arrays and calls of plain functions. A game hits this soon:

```
struct Enemy { id: int, pos: vec3, vel: vec3 }

fn nearest(es: [Enemy]) -> Enemy? { ... }

if let e = nearest(es) {
	let next = e.pos+e.vel*0.5   // both sides must have the same type, found vec3 and f64
}
byid[7].pos*2.0                      // the same, for a map
```

On main these are refused, for `*`, `+`, swizzles, `m[1].y`, `v[i]`, `dot`, `length` and so on:

- a value from `if let`, `??`, `?`, `? :`, `match`, a map, `pop`, or a function value;
- everything in a generic function, also with a plain `v: vec3` parameter;
- functions of an `impl`, and defaults of an interface;
- module-level variables: `var at = vec3(1.0)*2.0` gives "unknown function `vec3`".

Also `let o: vec3? = v` gave "this is a vec3, not a ?", and an inline function with a written type, `let f: fn(vec2) -> vec2 = v => v+vec2(2.0)`, was refused. A variable that is a function could not have the name of a built-in one (`let mix: fn(vec3) -> vec3 = ..`).

What the branch does:

- The lowering notes the places whose type it does not know. The checker, which knows all types, says which of them are vectors, matrices, structs or numbers, and the program is made once more with that, until nothing new comes. A program where nothing is missing is made once, as before.
- It does this for a right program too, if a vector was not seen: a copy or the rounding of a `u32` depended on it. `u+q.n` for a `u32` u gave 4500000000 when `q` came from `if let`, and 205032704 when it was a parameter; now it is the second one in both.
- The lowering now also visits generic functions, `impl` functions, interface defaults and the values of module-level variables. The rules of ordinary functions hold there now: a lane of a parameter cannot be assigned (FDG0007), which these places did not check.
- A function of the program that has the name of a built-in one comes first, as plain functions do today: generic ones, those of interfaces, and variables that are functions. For vectors that it does not take, the built-in one stays: `sign(v)` works beside `fn sign[T: num](x: T)`.

One program changes its result by that: with `impl Len for vec3 { fn length(x: vec3) -> f32 = 42.0 }`, `length(v)` is 42.0 now. Before, the built-in one was called silently.

The second round costs a parse and a check: 0.19 s in all for a file of 227 KB that needs it.

If you would rather have the types in the lowering itself, or vector operators in the checker, this is easy to take out again.

All `.fdg` files of the repository and our game tests give the same as on main. A generator of vector expressions, plain and with each part sent through options, maps, arrays, generic functions and function values, gives the same for both forms in 300 programs. I changed one test in `tests/shaders.sh`: the inline function with a written type works now, so the refusal is checked with one that has none.

The other test is `tests/ok/vector_types.fdg`.

Cheers
