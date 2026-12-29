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

What the branch does:

- The lowering notes the places whose type it does not know. The checker, which knows all types, says which of them are vectors, matrices or numbers. If the program has errors of types or names, it is made once more with that. A program that compiled before is made once, as before.
- The lowering now also visits generic functions, `impl` functions, interface defaults and the values of module-level variables.

The test is `tests/ok/vector_types.fdg`. It goes further than #136, which gave the lowering the type of what `map` and `filter` make; that one is still useful, since it saves the second round.

Cheers
