# A function of the program named `min` or `sqrt` changes `clamp` and `length` of vectors

branch: fix-own-min

Hi Alex,

this prints 7.0 with every backend on the CPU:

```
fn sqrt(x: f32) -> f32 {
	return 7.0
}
fn main() {
	print(length(vec3(3.0, 4.0, 0.0)))
}
```

"A function of yours with the name of a built-in replaces it" is right for the calls of the program. But the functions of vectors are written in Fledge too and stand in the main file (src/shader/prelude.rs), so their `sqrt` was the one of the program as well. It is the same with `min` and `max` under `clamp`, `saturate` and `smoothstep`, with `floor` under `fract`, and with `int`, `abs` and others. On the GPU the built-in one runs, so there CPU and GPU differ.

With another signature the program did not compile, and the error stood at 1:1:

```
fn min[T: ord](xs: [T]) -> T { .. }
.. clamp(v, 0.0, 1.0)      // FDG0006 "min([T]) takes 1 argument(s), got 2", at 1:1
```

Now these functions do not see the functions of the program: `Names::prelude`, set while the checker is in one of them. Calls in the program are as before.

The same could happen with calls that the compiler adds to a function of the program. They name the built-in function directly now:

- `v[i]` with a `u32` as i, and a shift by a `u32`, call `int`. With an own `fn int(x: long)` the wrong lane was read;
- `@uniform(n)`, a field `[T; n]` and `requires` clauses call `len`. An own `fn len(v: vec2) -> f32` is easy to have in shader code, and right programs were refused;
- `map` over a stream calls `push`. With an own `fn push(xs: [int], a: int)` the result was empty;
- `array(4, 0.5)` in a shader calls `f32`.

I tried 16 names of built-ins with 9 signatures each against 64 calls of vector functions: no result changes now. Tests: tests/ok/vector_own_names.fdg and tests/ok/own_names_made.fdg.

Cheers
