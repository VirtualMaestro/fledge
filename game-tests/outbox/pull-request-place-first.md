# linear: a store goes to its place before the old struct there is freed
branch: fix-place-first

Hi Alex,
this program prints `1 -5` with `build --release` on main. `run` and `run --interpret` print the right `1 2`:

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

For a field of type `T?` there was a second effect, a different result in `run` and in release:

```
w.tree.next = turned(w)      // turned replaces w.tree and gives back a new Tree
```

The interpreter stores into the old `w.tree`, as the spec says. The compiled code stored into the new one, because `put` moved the value in front of the whole store when it added the drop.

The fix is in `src/linear.rs`:
- The new `place_then` looks at the place first, then at the value, and then checks that the struct of the place may still be alive. If a drop in the value may have freed it, that drop is taken away, as for any other use after a drop.
- `put` keeps what the place is in (`let base = x`) before it takes the value.

A drop is only lost when a program has such a store. `w.tree = tree(i)` in a loop is freed as before.

Tests in `tests/ok`: `place_first.fdg` (the order, also with a struct or an array that is replaced), `place_first_freed.fdg` (the freed memory is used again) and `place_first_named.fdg` (the old struct still has a name). The first two fail on main. They are separate files because the proof in `linear.rs` is one for the whole program.

I found it with random programs, under ASan.

RUNLINE

Cheers
