# Shaders: four internal errors get a message

branch: fix-shader-internal

Hi Alex,

`fledge check` took these, and `fledge shader` then ended with "internal error: the WGSL written is wrong" (the MSL was written, with `void` in it):

- a value of an enum in a shader (`let k = Kind.Metal`), and a constant that stands for an enum value, a text, a function or a `T?` (`let s = NAME`): FDG0013 now, as for `Kind` as a written type and for a text in quotes;
- `@workgroup(4) items: [Item]` where a field of `Item` is a text, an array, a map, an enum or a `T?`: FDG0015 at the field;
- `@compute(4, 4)` with `@builtin(subgroup_invocation_id)`: naga takes it only in a workgroup of one dimension. FDG0023 now says so and what to write instead. MSL is as before. spec/shaders.md says it too.

And two things beside them:

- GLSL with `subgroup_size` or `subgroup_invocation_id`, but no function of subgroups, had no `#extension GL_KHR_shader_subgroup_basic`, so a driver refuses it. It has the line now.
- "field `n`: a ? cannot be in a GPU buffer" names the type: "`i32` cannot be ..".

A struct with a field of type `int?` that a shader makes is still an internal error here; #190 has the message for it.

Tests are in tests/shaders.sh. This one and #151 change the same lines in lower.rs, and fix-shader-made-names in emit.rs; I merge the second one when one of them is in.

Cheers
