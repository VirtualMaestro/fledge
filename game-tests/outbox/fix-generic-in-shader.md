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

Generic functions cannot run in a shader, and with #151 a name such as `clamp` or `mix` means the built-in function there. But `min`, `max`, `abs`, `sqrt`, `floor` and `int` of numbers are left to the checker, and that one took the generic function of the program.

Now the lowering says that the built-in one is meant, so the function gives the same in the shader and when it runs on the CPU. Outside of shaders the generic one is called as before.

Test: tests/ok/generic_beside_shader.fdg, in tests/shaders.sh also for five targets.

This stands on #151 and #222 and has their commits. Its own change is a few lines in src/shader/lower.rs.

Cheers
