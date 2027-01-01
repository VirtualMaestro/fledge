# Metal: one [[stage_in]] when a fragment shader takes a struct and other inputs

branch: fix-stage-in

Hi Alex,

a fragment shader may take the struct of the vertex shader and a `@location` beside it, or two structs:

```
@fragment
fn fs(v: In, @location(1) k: vec2) -> vec4 { return vec4(v.uv, k) }
```

The MSL for it had two of them, and Metal takes only one for a function:

```
fragment float4 fs(fs_in in_ [[stage_in]], In v [[stage_in]]) {
```

Now all inputs go into the one struct, and `v` is put together from it: `In v = In{in_.v_pos, in_.v_uv};`. A shader with a struct alone is written as before.

Three smaller things in the same lines: an integer at a `@location` parameter has `[[flat]]` now, as the field of a struct had; an input with the name `in_` no longer clashes with the name of that struct; and neither do a struct `fs_in` or a function `in_` of the program.

The new sample tests/shaders/stageins.fdg goes through the Metal compiler on macOS, and tests/shaders.sh looks for a second `[[stage_in]]` in every sample on the other systems.

Cheers
