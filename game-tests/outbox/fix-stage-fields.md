# Shaders: `check` accepts wrong fields between the stages, and Metal gets a `void` in a struct

branch: fix-stage-fields
base: main

Hi Alex,

`check` looks at the parameters of entry points, but not at the fields of the structs that go from the vertex to the fragment shader or to the targets:

```
struct Out {
	@builtin(position) pos: vec4
	@location(0) world: mat4
}

@fragment
fn fs(o: Out) -> vec4 = o.world*o.pos
```

`check` says ok. `fledge shader` then gives "internal error: the WGSL written does not validate" for WGSL, SPIR-V, HLSL and GLSL. For MSL there is no error, only code that Metal refuses later. The same happens with

- `@location` fields of type bool, `bvec2`, arrays, optionals, enums, strings, textures;
- `@builtin(position)` that is no vec4, `@builtin(front_facing)` that is no bool;
- builtins that are no input or output there, like `vertex_index` in the input of a fragment shader;
- two fields or parameters with the same `@location` or `@builtin`, also in two input structs.

All of these are FDG0015 now, at the field or the parameter. For a matrix the message says to give each column a field of its own.

A related one: a shader that makes a struct with an `int?` or an enum in it, `S { n: 1 }`. MSL got `void n;`, the others an internal error. It is FDG0013 now.

What worked still works, also the small integers (`u8`, `i16`) and other names of a type (`i32`, `double`). `check` of all `.fdg` files of the repository gives the same as main.

Three things that gave code for some targets are refused now:

- `@builtin(sample_mask) m: u32` in the input struct of a fragment shader. The WGSL and HLSL looked right, the MSL had no attribute for it, and spirv-val refuses the SPIR-V. As a parameter it was refused already, and spec/shaders.md does not list it, so I took the same rule for the field. If you want it, it should come for both.
- `@builtin(position)` as a `half4`. GLSL and HLSL 5 took it, WGSL and SPIR-V gave an internal error.
- `@location` of an `i128`, which went through as 64 bits.

**Tests.** In `tests/shaders.sh`. Two lines in `spec/shaders.md` say which types a `@location` takes.

Cheers
