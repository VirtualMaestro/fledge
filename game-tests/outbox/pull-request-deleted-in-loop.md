# cgen: a loop with its index checks in front of it also sees a deleted struct
branch: fix-deleted-in-loop

Hi Alex,
`spec/delete.md` says that every use of a deleted struct stops with FDG1035, also in `--release`. A release build misses it in a simple loop over an array field:

```
struct World { xs: [int], n: int }

fn total(w: World) -> int {
	var s = 0
	for i in 0..3 { s += w.xs[i] }
	return s
}

fn main() {
	let w = World { xs: [1, 2, 3], n: 0 }
	let old = w
	delete w
	print(total(old))
}
```

`run`, `run --interpret` and `build` stop with FDG1035. `build --release` prints 6, and ASan shows a read of freed memory (use-after-poison). A store `w.xs[i] = 7` in such a loop is done as well, without an error.

`in_range` in `src/fast.rs` puts the index checks in front of the loop. For that it reads the array out of the field once, and that read did not go through `tn_live`. In the loop itself the array is then never read from the struct again.

Now it takes a deleted struct as one without an array there. So the loop with all its checks runs, and the first use stops the program at the right line. A loop without a round still gives no error. Only structs whose uses are checked get this test, and only once per loop. `Cgen::object` and `in_range` ask the same new function, `live_mark`.

Tests: `tests/delete/loop_field.fdg` and `loop_field_store.fdg`; both fail on main. I also compared 19 forms of loops (steps, offsets, two arrays, nested, `while`, `for x in`, `parallel for`, a delete inside the loop) in all modes: on main 7 of them differ in release, now none.

On Linux x64 I ran `delete`, `tests/ok` in all modes, `memory.sh --short` with ASan, `replaced`, `rounds`, `movefuzz`, `semantics`, `combos`, `emit_c`, `hot`, `threads`, `lsp`, `interp_lite`, `cap_text`, `spec`, `fmt` and `repo`: all passed.

Cheers
