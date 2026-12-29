# sign and abs of integers work in shaders on every target

branch: fix-shader-sign

Hi Alex,

spec/shaders.md lists `abs sign min max clamp` "also for int and u32". Two of them do not work for all of these types today:

- `sign` of an int or ivec: the MSL is `sign(x)`, and Metal has `sign` for floats only, so the shader does not compile there. All the other targets are fine.
- `sign` of a u32 or uvec: it runs on the CPU, but `fledge shader` stops with FDG0000, "internal error: the WGSL written is wrong", for every target.
- `abs` of a u32 or uvec: FDG0006, "abs does not take (u32)".

```
@compute(1)
fn go(@builtin(global_invocation_id) id: uvec3, xs: [int], out: [int]) {
	out[int(id.x)] = sign(xs[int(id.x)])
}
fn main() { }
```

Here MSL gets `clamp(x, -1, 1)` for the sign of an int, and `sign` of a u32 is `min(x, 1)` everywhere. `abs` of a u32 is the number itself. It has to be left out of the WGSL and not only allowed: from `abs(u)` naga writes `uint(abs(int(u)))` for GLSL and HLSL, and that turns 4294967295 into 1.

The new sample tests/shaders/integers.fdg has all five functions for int, u32 and their vectors, and runs on the GPU like the others.

I found these with a table of small shaders: every function and operator of the spec with every type it takes, with literals and with values from a buffer, 760 in all, each compared with the CPU. With this change all of them compile and agree on Metal (macOS 15), Direct3D 11 through FXC, SPIR-V, GLSL and WGSL. Through DXC all agree but `tanh(8.0)`, which WARP itself rounds to 1.07.

Cheers
