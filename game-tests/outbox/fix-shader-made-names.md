branch: fix-shader-made-names
base: main
kind: pr (draft)

# A variable named i_in next to a built-in i gives an internal error

Hi Alex,

```
@vertex
fn vs(@builtin(vertex_index) i: int, @location(0) q: float) -> VOut {
	let i_in = q*2.0
	..
}
```

passes `check`, and then every target but Metal says "internal error: the WGSL written is wrong: redefinition of `i_in`". For Metal the code is written without an error, but the same name stands twice in it too.

For `i: int` the shader needs the `u32` of the GPU first, and the compiler calls that one `i_in`. There are a few more such names: `vs_in` for the struct of the inputs in Metal (a helper function may well be called that), and `i_lid`, `ms_prim`, `ms_out` and `ms_mesh` in mesh shaders. Now each of them gets a `_` at its end as long as the program has that name in the same place. The code of all other shaders in tests, examples and packages stays the same, I compared it for six targets.

While I was there: `@builtin(subgroup_invocation_id)` in a `@compute(8, 8)` shader was an internal error as well, since naga only takes it in a workgroup of one dimension. It is FDG0023 now, with what to write instead. Metal takes both as before. I added a sentence on it to spec/shaders.md.

Cheers
