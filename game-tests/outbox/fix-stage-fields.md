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
- two fields, two parameters, or a field and a parameter with the same `@location`.

All of these are FDG0015 now, at the field. For a matrix the message says to give each column a field of its own.

A related one: a shader that makes a struct with an `int?` or an enum in it, `S { n: 1 }`. MSL got `void n;`, the others an internal error. It is FDG0013 now.

I ran every type through every place and target before and after. What worked still works, also the small integers (`u8`, `i16`, `uint`). `check` of all `.fdg` files of the repository gives the same as main.

**Tests.** In `tests/shaders.sh`; main fails 19 of them. Two lines in `spec/shaders.md` say which types a `@location` takes.

Cheers
