# Shaders: a constant matrix whose columns are made of vectors is no internal error

branch: fix-const-matrix

Hi Alex,

a small one. This shader is right, but every target except MSL answers with FDG0000:

```
@fragment
fn go(@location(0) v: vec4) -> vec4 {
	return mat4(vec4(vec3(1.0, 0.0, 0.0), 0.0), vec4(0.0, 1.0, 0.0, 0.0), vec4(0.0), vec4(1.0))*vec4(1.0, 2.0, 3.0, 1.0)
}
```

`internal error: the WGSL written is wrong: Constructor expects 4 components, found 6`. The WGSL is right too. naga multiplies constants when it reads them, and it does not look into a column that has vectors inside. The same with a matrix on the right side, or matrix by matrix.

With a swizzle behind the column naga takes the numbers out, so `src/shader/emit.rs` writes `vec4<f32>(vec3<f32>(1.0, 0.0, 0.0), 0.0).xyzw` for a column that is constant and made of other vectors. Everything else has the same text as before.

`tests/shaders/constmat.fdg` has the forms, with the numbers of the CPU to compare.

Cheers
