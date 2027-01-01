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

For `i: int` the shader needs the `u32` of the GPU first, and the compiler calls that one `i_in`. There are more such names: `vs_in` for the struct of the inputs in Metal, `i_lid`, `ms_prim`, `ms_out` and `ms_mesh` in mesh shaders, and numbered ones such as `i_end1` for the end of a loop. Two cases were worse than an error. A buffer `b_in` of an entry `e` next to a built-in `e_b` gave WGSL that is valid but reads the invocation id in place of the buffer. And `let i_end1 = ..` before `for i in 0..10 { s += i_end1 }` adds 10 each time in Metal.

Now each of them gets `_own` at its end, or the next number, when the program has that name in the same place. The code of all other shaders in tests, examples and packages stays the same, I compared it for six targets.

While I was there: `@builtin(subgroup_invocation_id)` in a `@compute(8, 8)` shader was an internal error as well, since naga takes it only in a workgroup of one dimension. It is FDG0023 now, with what to write instead. Metal takes both as before. I added a sentence on it to spec/shaders.md.

Cheers
