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

I tried 16 names of built-ins with 9 signatures each against 64 calls of vector functions: no result changes now. tests/ok/vector_own_names.fdg has the main ones.

Cheers
