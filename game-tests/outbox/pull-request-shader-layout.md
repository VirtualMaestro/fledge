# Metal: ivec3 and uvec3 fields in buffers take 12 bytes

branch: fix-shader-layout

Hi Alex,

a struct in a buffer with an `ivec3` or `uvec3` field has another layout in Metal than everywhere else:

```
struct Cell {
	at: ivec3
	kind: int
	mass: float
}
```

`kind` is at 12 in `Shaders.layouts` and on every other target. In MSL the field was an `int3`, which takes 16 bytes, so `kind` was read from 16, `mass` from 20, and each item of `[Cell]` was too long. No error, the shader just gets wrong numbers. `vec3` and `half3` were right already, as `packed_float3` and `packed_half3`.

Now each field of three lanes is packed. `tests/shaders/intvecs.fdg` has them in a uniform, in a struct in a struct and in a storage buffer.

I found it with random structs: each field is read and written by a shader and compared with the table of `spec/shaders.md`. On a Mac of GitHub (macOS 15, Intel) main gets 30 of 40 such structs wrong, now all 280 are right. DXC and FXC on Windows, SPIR-V, GLSL and WGSL agreed with the table before as well.

The table in the spec did not say how an `ivec3` lies in a buffer, so I added it.

Cheers
