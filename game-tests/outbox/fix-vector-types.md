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

- The lowering notes the places whose type it does not know. The checker, which knows all types, says which of them are vectors, matrices, structs or numbers, and the program is made once more with that, until nothing new comes.
- It does this for a program with type errors, and for a right one where a result depends on it: a `u32` or `f16` beside a number of unknown type, a struct with an `f16` field, a `uint` or `half` vector, a vector that is written. `u+q.n` for a `u32` u gave 4500000000 when `q` came from `if let`, and 205032704 when it was a parameter; now it is the second one in both. Other programs are made as often as before.
- The lowering now also visits generic functions, `impl` functions, interface defaults and the values of module-level variables. The rules of ordinary functions hold there now: a lane of a parameter cannot be assigned (FDG0007), which these places did not check.
- A function of the program that has the name of a built-in one comes first, as plain functions do today: generic ones, those of interfaces, and variables that are functions. For arguments that it does not take, the built-in one stays: `sign(v)` works beside `fn sign[T: num](x: T)`, and `step(0.5, 0.75)` beside a `step` of an interface. In a shader the built-in one is always meant, since generic functions cannot run there.
- A module-level variable that is read in a shader is FDG0013 now. Before, `let up = 2.0` gave Metal code without a definition of `up`.
- `fledge shader` does not look for races any more. The vector functions have no bodies there, so with vectors as ordinary types a `parallel for` beside the shader could get a wrong FDG0011.

Some programs change their result by that:

- With `impl Len for vec3 { fn length(x: vec3) -> f32 = 42.0 }`, `length(v)` is 42.0 now, and `sign(5)` beside `fn sign[T: num](x: T) -> T = x*x` is 25, as it was already in a program without vectors. Before, the built-in one was called silently.
- `q.hs[0]*3.0`, `q.h==0.1` for `f16` and `q.uv.x*2` for a `uvec2` give for every `q` what they give for a parameter of a plain function: rounded to `f16`, and the low 32 bits. Before, that was not so after `if let q = ..`, for `c ? a : b`, values of `match`, parameters of generic functions and module-level variables.
- `q = vec3(1.0)` for a variable of `if let` or `match`, or a parameter of a generic or `impl` function, is accepted, as it is for a parameter of a plain function today. Before, it was FDG0007 there.

Time: `check` of all 1,274 files of the repository takes the same as on main. A file with such an error or such a place takes one more parse and check. A chain `let b = id(a*1.5)`, `let c = id(b*1.5)` through a generic function needs one for each step: 200 steps take 0.2 s.

If you would rather have the types in the lowering itself, or vector operators in the checker, this is easy to take out again.

All `.fdg` files of the repository give the same as on main, with `check` and with `shader` for eight targets. A generator of vector expressions, plain and with each part sent through options, maps, arrays, generic functions and function values, gives the same for both forms in 400 programs. I changed one test in `tests/shaders.sh`: the inline function with a written type works now, so the refusal is checked with one that has none. More checks are new there: generic functions, module-level variables and parallel code beside a shader, and an impl of another file's interface.

The other tests are `tests/ok/vector_types.fdg` and `tests/ok/vector_lanes.fdg`.

Cheers
