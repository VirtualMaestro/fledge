# linear: wrong data after a store into a struct that the value replaces, and a panic for `f(node, c ? 1 : 2)`
branch: fix-place-first

Hi Alex,
two bugs in `src/linear.rs`, both in main.

**1. A valid program makes the compiler panic**, with `run` and with `build`:

```
struct Tree { k: int, next: Tree? }

fn add(t: Tree, i: int) -> int = t.k+i

fn main() {
	let t = Tree { k: 1, next: none }
	print(add(t, t.k==0 ? 4 : 5))
}
```

```
panicked at src/linear.rs:549:25: no entry found for key
```

While `linear.rs` looks at the choice, `join` gives all values new numbers and `sweep` forgets the ones without a name. The argument before it still had its old number. The same happens with `??`, and in a literal: `Tree { next: t, k: c ? 1 : 2 }`.

**2. A store can write into freed memory.** This program prints `1 -5` with `build --release` on main. `run` and `run --interpret` print the right `1 2`:

```
struct Tree { k: int, next: Tree? }
struct World { tree: Tree, two: Tree }

fn tree(i: int) -> Tree = Tree { k: i, next: none }

fn turn(w: World) -> int {
	w.tree = tree(1)         // frees the old w.tree
	w.two = tree(2)          // gets its memory
	return -5
}

fn main() {
	let w = World { tree: tree(0), two: tree(0) }
	w.tree.k = turn(w)       // the store goes into the old w.tree
	print($"{w.tree.k} {w.two.k}")
}
```

`spec/values.md` says that the place is fixed before the value runs, and the backends do that. `src/linear.rs` took it that the value comes first and then the place, so it didn't see that `turn` frees a struct that the caller still writes to. In `run` the write goes into freed memory too, ASan shows it there, only nobody had taken that memory yet.

When the place itself holds a `Tree`, the order was also wrong in the result, in `run` and in release:

```
w.tree.next = turned(w)      // turned replaces w.tree and gives back a new Tree
w.all[w.n] = other(w)        // other changes w.n
```

The interpreter stores into the old `w.tree`, and at the old `w.n`, as the spec says. The compiled code took the new ones, because `put` moved the value in front of the whole store when it added the drop.

The fix:
- A value that waits while something else is looked at gets a name of its own (`pin`, `unpin`), so it is found again after a branch. `values` does that for the arguments of a call and the fields of a literal.
- The new `place_then` looks at the place first, then at the value, and then checks that the struct of the place may still be alive. If a drop in the value may have freed it, that drop is taken away, as for any other use after a drop.
- `put` keeps what the place is in, and its index, before it takes the value.
- As the place now comes first, `w.tree.next = cons(i, tree(i))` would have lost its drop: `call` said too little about a result that is not all new. It now says that no value with a known place of its own is that result or below it.

A drop is only lost when a program has such a store. `w.tree = tree(i)` in a loop is freed as before.

Tests in `tests/ok`: `linked_choice.fdg` (the panic), `place_first.fdg` (the order, also with a struct or an array that is replaced), `place_first_freed.fdg` (the freed memory is used again) and `place_first_named.fdg` (the old struct still has a name). The first three fail on main. They are separate files because the proof in `linear.rs` is one for the whole program.

I found both with random programs over lists and trees. Of 135 programs main panicked on 18. With the fix all 135 give what the interpreter gives, also under ASan.

On Linux x64 I ran `tests/ok` in all modes, `memory.sh --short` with ASan, `replaced`, `rounds`, `movefuzz`, `semantics`, `combos`, `emit_c`, `hot`, `threads`, `lsp`, `interp_lite`, `cap_text`, `spec`, `fmt` and `repo`: all passed. `growth.sh` skips itself on Linux, so I have no result for it. The drops in the programs of `tests/ok`, `tests/memory`, `examples` and `spec` that have linked structs are the same as on main, except in the new tests.

Cheers
