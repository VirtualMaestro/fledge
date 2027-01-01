# A shader beside a generic `min` of the program

branch: fix-generic-in-shader
base: main
kind: pr (draft)

Hi Alex,

this gives an internal error for WGSL, SPIR-V, HLSL and GLSL, and Metal code that does not compile:

```
fn min[T: num](a: T, b: T) -> T = a<b ? a : b

@compute(1)
fn k1(@builtin(global_invocation_id) id: uvec3, us: [u32], out: [u32]) {
	out[int(id.x)] = min(us[int(id.x)], 5)
}
```

`uint min[long](uint a, uint b) { return /*not for the GPU*/; }`

A call `f(x)` of a generic function is refused in a shader, and a name such as `clamp` or `mix` means the built-in function there. But `min`, `max`, `abs`, `sqrt`, `floor`, `int`, `float` and `f32` of numbers are left to the checker, and that one took the generic function of the program.

Now the lowering says that the built-in one is meant. So the function gives the same in the shader and when it runs on the CPU. Elsewhere the generic one is called as before. A helper that a shader calls counts as shader code, so its `min` is the built-in one for CPU code too.

Functions of an `impl` are not changed: `abs(ps[0])` with `impl Big for P { fn abs(..) }` runs in a shader as before. In the body of such a function a generic `min` is still taken, often with the same internal error; that is not repaired here.

Test: tests/ok/generic_beside_shader.fdg, in tests/shaders.sh also for five targets, with the errors, `abs` of a u64 and a function of an `impl`.

This stands on #151 and #222 and has their commits. Its own change is `Callee::Plain` in src/ast.rs, set in src/shader/lower.rs and read in src/check.rs.

Cheers
