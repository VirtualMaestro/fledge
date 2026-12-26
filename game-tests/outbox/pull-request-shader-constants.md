# shaders: constants, comparisons as arguments, code after a return, the sign of zero

branch: fix-shader-constants

Hi Alex,

I made random compute shaders and compared `fledge run` with the SPIR-V on lavapipe. Out of about 10000 programs the results agree almost everywhere, which is very good. These are the differences, each with a small case:

1. **Floats without a type became f16.** In `int(100000.0)`, `int(FAR*2.0)` with a `const FAR = 70000.0`, or `FAR>65504.0`, nothing says f32, so the checker gives the literal f64, and `fledge shader` takes every f64 for an f16. The shader got `enable f16;` and `i32(65504.0h)`: 65504 on the GPU, 100000 on the CPU. An f16 of the source always stands next to a variable or a conversion, so an expression of literals alone is written as f32 now.

2. **Two comparisons as arguments.** `both(i<n, j>k)` was "internal error: the WGSL written is wrong", because WGSL reads `both(i < n, j > k)` as the template `i<n, j>`. The first comparison keeps its parentheses now: `both((i < n), j > k)`.

3. **Constants alone.** `mix(1.0, 3.0, 0.5)` and `smoothstep(0.0, 2.0, 1.0)` were "internal error: the WGSL written does not validate: Abstract types may only appear in constant expressions". `select(ivec3(1, ivec2(2, 3)), ivec3(4, 5, 6), true)` was a panic inside naga (constant_evaluator.rs, "entered unreachable code"). All three are limits of naga, so the WGSL is written another way in these cases only.

4. **Code after a return.** This was an internal error too ("The `return` expression None does not match the declared return type"), while MSL was fine:

```
fn sure(x: float) -> float {
	if x>1.0 { return 2.0 } else { return 3.0 }
	if x>5.0 { return 4.0 }
}
```

The same for an `if` with a constant condition and an `else`, such as `if false { } else { return 1.0 }` as the last statement of a function.

5. **`bitcast_int(-0.0)` on the CPU** gave 0. The page says "read the 32 bits of x as another type", which is -2147483648, as on the GPU. The same for `bitcast_u32`.

6. **`array(4, 3)` in code of the CPU.** After `let xs = array(4, 3)`, `count_ones(xs[0])`, `u32(xs[0])`, `ivec2(xs[0], 1)` and `clamp(xs[0], 1, 2)` were errors such as "u32(x) takes one number" or "unknown function `clamp`"; with `let xs: [int] = ...` they were fine.

The test is `tests/shaders/constants.fdg`, with a `.gpu` file. I have no Mac, so on Metal it hasn't run yet: your CI will be the first. Here it ran on lavapipe, and `tests/shaders.sh` passes with spirv-val, glslang and WebGL2 in Chromium. With glslang 15.1 from Ubuntu the "reserved words" part complains about structs named `float16_t` and so on, on main too, so I left that alone.

Cheers
