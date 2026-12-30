# Shaders: `var k = k+1` of a parameter `k` gives an internal error, and `let a = a+1` in an inner block reads garbage in Metal

branch: fix-shader-locals
base: main

Hi Alex,
the compiler says about a changed parameter: "copy it into a `var`". In a shader the obvious way to do that fails:

```
fn grown(k: int) -> int {
	var k = k+1
	k *= 2
	return k
}
```

`check` says `ok`, but WGSL, SPIR-V, HLSL and GLSL give "internal error: the WGSL written is wrong: redefinition of `k`", because WGSL has the parameters in the scope of the body. The same for `let id = int(id.x)` in an entry point.

**In Metal it is worse, there is no error.** This

```
	let a = 1
	if out[1]>0 {
		let a = a+1
		out[0] = a
	}
```

became `int a = a + 1;` in the inner block. In C++ the new `a` hides the old one from its own name on, so it reads itself before it has a value. `for i in 0..3 { let i = i*2` is the same.

Now a local that hides another one gets a name of its own in the shader (`a_1`). Programs without such names give the same text as before.

A few more, found with random edits of the samples (200,000 programs, all targets, `spirv-val` and glslang on the results):

- `let v = vs[0]` and then `v[k] = 1.0`, `m[0] = v` or `m[1][k] = 2.0`: internal error, because the WGSL had `let` and not `var`. `v.x = 1.0` was right.
- `xs[-1]`: `fledge shader` gave an internal error where `check` says FDG0030. It says the same now. `vs[0][3]` of a `vec3` passed `check`, now it is FDG0030 too. So is `atomic_add(xs[-1], 1)`, with the line of the WGSL.
- `@compute(100000)`: internal error, now FDG0015 with the limit.
- One `rgba16float` image that is loaded and stored: GLSL ES and shader model 5 have that for `r32float`, `r32uint` and `r32sint` only, so glslang and FXC refused the text. FDG0023 now.
- A struct with a half-written field that a shader uses: `check` panicked ("no entry found for key" in `prelude.rs`). This happens while one types, so an editor sees it.
- A struct that does not exist, in a helper of a shader (`fn search() -> Found`): the same panic, now FDG0005 at its place. #194 repairs this one too; I took your lines for it, so the two merge.
- `subgroup_broadcast(x, -1)`: internal error, now FDG0030.
- `max(a, 3)` as a statement, where nobody takes the value: internal error, WGSL wants `_ = max(..)`. In Metal `float(n)` as a statement declares a new `n`.
- A column of a constant matrix with a `true` or a call like `abs(1)` in it: internal error.

The new sample `tests/shaders/hidden.fdg` runs on the CPU and the GPU and must agree. I ran it on lavapipe, not on Metal. The errors are in `tests/shaders.sh`. The text for all samples and examples is the same as on main in WGSL, MSL, HLSL and GLSL.

Cheers
