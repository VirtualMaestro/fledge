# Direct3D 11 and 12: a fragment shader that takes only some values of the vertex shader reads other ones

branch: fix-part-inputs

Hi Alex,

a vertex shader that several fragment shaders share is common, and not each of them needs everything:

```
struct Vary {
	@builtin(position) pos: vec4
	@location(0) normal: vec3
	@location(1) uv: vec2
}

@fragment
fn part(@location(1) uv: vec2) -> vec4 { ... }
```

Metal, Vulkan and OpenGL match the two stages by location. Direct3D 11 and 12 match them by register. FXC and DXC count the registers of each stage from 0, so the vertex shader writes `uv` to register 1 and `part` reads register 0:

```
vs    TEXCOORD 1   xy   register 1
part  TEXCOORD 1   xy   register 0
```

On WARP, Direct3D 11 draws the normal where it should draw `uv` (GPU 7, 8, 9, CPU -1.875, 1.875, 3.9375), without any error, and Direct3D 12 refuses the pipeline (`CreateGraphicsPipelineState: 0x80070057`). With this branch GPU and CPU agree on both. The position is concerned too, because naga puts it last: a fragment shader that takes only `@builtin(position)` looks for it in register 0. Direct3D 9 goes by the semantics and is fine.

Now the HLSL for both gives such a fragment shader the values it leaves out as well (`fledge_not_taken_0`), from the vertex or mesh shader in the same file that has all it takes. Then the registers are the same, and the compiler drops the unused ones in the code. If two vertex shaders of the file differ in what is before, or the vertex shader is in another file, nothing can be done here; `spec/shaders.md` now says to give both stages the same struct then. Shaders whose stages share one struct have the same text as before, so have all samples.

I compared the registers of random pairs of stages in the output of the real FXC: 331 of 2,000 did not fit on main, now none.

`tests/shaders/partvary.fdg` is a sample of it for Direct3D 11 and 12.

Cheers
