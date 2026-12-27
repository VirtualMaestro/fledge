# linear: `w.at = w.two` at the end of a function frees a node that is still in use
branch: fix-two-owners

Hi Alex,
this valid program gives wrong data on main. It is the usual "remember the selected node":

```
struct Node { k: int, next: Node? }
struct World { at: Node, two: Node }

fn node(i: int) -> Node = Node { k: i, next: none }

fn select(w: World) { w.at = w.two }

fn main() {
	let w = World { at: node(1), two: node(3) }
	select(w)
	select(w)
	let x = node(77)
	print($"{w.at.k} {w.two.k} {x.k}")
}
```

| | output |
|---|---|
| `run --interpret` | `3 3 77` |
| `run` | stops with `this object was deleted` (FDG1035), though nothing deletes it |
| `build --release` | `77 77 77` |

After the first `select` the node is in two places, so `src/linear.rs` must not free nodes of this type at all. It has a check for that (`commit`, "a value has two owners here"), but two ways lead around it:

1. `commit` runs before calls, branches, loops and `return`, and not where a function just ends. So `select` passed, and its second call freed "the old value" of `w.at`, which `w.two` still holds.
2. `sweep` runs after each statement and forgets the values that have no name any more. It also forgot values with two owners, so a later `commit` could not see them. That happens when the place has no name, as in `w.all[w.sel] = w.named[1]`.

The fix: `func` calls `commit` at the end of the body too, and `sweep` keeps a value that has two owners. Programs in which each node has one owner are freed as before. `swap` (`let t = w.a`, `w.a = w.b`, `w.b = t`) is one of them, there is a test for it.

`tests/ok/two_owners.fdg` has 5 tests, 4 of them fail on main.

I found it with random programs over lists and trees, compared with the interpreter and run under ASan.

On Linux x64 I ran `tests/ok` in all modes, `memory.sh --short` with ASan, `replaced`, `rounds`, `movefuzz`, `semantics`, `combos`, `emit_c`, `hot`, `threads`, `lsp`, `interp_lite`, `cap_text`, `spec`, `fmt` and `repo`: all passed. `growth.sh` skips itself on Linux, so I have no result for it. The drops in the programs of `tests/ok`, `tests/memory`, `examples` and `spec` that have linked structs are the same as on main.

Cheers
