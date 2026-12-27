# memory: a function that only stores into its parameter frees what it replaces
branch: fix-item-setters

Hi Alex,
a function that sets one item of an array keeps every value it replaces, for as long as the loop that calls it runs:

```
struct Node { n: int, xs: [int] }
struct World { items: [Node] }

fn node(i: int) -> Node = Node { n: i, xs: range(i, i+30) }

fn set_item(w: World, i: int, x: Node) { w.items[i] = x }

fn main() {
	let w = World { items: [node(1), node(2)] }
	var s = 0
	for i in 0..100000 {
		for k in 0..4 {
			set_item(w, k%2, node(i))
			let b = [node(i), node(i+1)]
			s = (s+b[1].n)%1000
		}
	}
	print(s+w.items[0].n)
}
```

On main this takes about 190 MB in every mode, some 1.9 KB a round, while two nodes are alive. With the fix it is 2 MB with `build --release` and 17 MB with `run`.

It is worse than one `Node` a call: the loop then frees nothing per round, so `b` stays too. With `w.items[k%2] = node(i)` written in the loop, memory is flat.

`own::direct_setters` already makes such a call a store in the loop, but only for `w.item = v` and `m[k] = v`, and only when the object is a literal in the same function. After `let w = world()`, with a `w` that is a parameter, or for `set(game.map, ...)` and a module-level variable the memory grows with these two as well. The store written by hand is flat in all these cases, so the check for a local object only cost memory.

The fix makes `direct_setters` general:
- The body may be `w.item = v`, `w.items[i] = v`, `m[k] = v` or deeper, as `w.map.tiles[y*w.wide+x] = v`.
- The object may come from anywhere, and the call may also stand outside of a loop, as in a `frame(w)` that the loop calls.
- Each argument that is not a variable or a literal gets a `let` before the store. So the arguments still run in their order and before the place is found: in `set_item(w, w.at, renew(w))`, where `renew` replaces `w.items`, the store goes into the new array, as in the call.
- For `w.item = v` and `m[k] = v` on the parameter itself the value stays in the store, as before.
- An index out of range, or a deleted struct, is still reported at the line of the function, in its file.
- With contracts, `--hot`, trace, profile and coverage the call stays, as before.

Please take #36 first. This branch stands on it, so its two commits are in the list here until then. The last commit is the new one. Without #36 a loop with `s += len(map(src(2), z => w.a[0]))` and `set_list(w, [node(i)])` would run into the panic that #36 fixes, because of the new `let`. The same store written with a `let` by hand panics on main. #39 is better in before it as well: until then such a call in a loop on a deleted struct misses FDG1035 in a release build, as the store written by hand does.

Still open:
- `--interpret` doesn't use `direct_setters`.
- A function that does more than the store is the known limit in `spec/memory.md`.
- The memory is now that of the store written by hand, not less. So `set_list(w, map(src(2), z => node(i)))` with a stream `src` still grows, as `w.list = map(src(2), z => node(i))` does on main. In a few programs where such a store grows anyway it now keeps some more bytes, the same as by hand.
- A map in a field that is set inside a function which the loop calls still grows: `frame(w)` with `put(w, key, node(i))`, where `put` is `w.tags[key] = x`. With the `let` this is the same as `let x = node(i)` and `w.tags[key] = x` in `frame`, and the planner frees nothing for that on main either.

The change in `spec/memory.md` is next to a line of #15, so git may ask about the two; both should stay.

Tests: `tests/ok/item_by_function.fdg` checks the values, saved old values, the order of the arguments, and objects from a function, a parameter and a module-level variable. `tests/delete/setter.fdg` checks the line of the error. `tests/memory/item_setter.fdg` checks the memory: 613 MB on main, 2 MB now.

I also ran 270 random programs that are full of such functions, in all three modes and with ASan on the release C: no difference and no fault. All this was with a build of all my open PRs together, because main has the other bugs.

On Linux x64 I ran `delete`, `tests/ok` in all modes, `memory.sh --short` with ASan, `replaced`, `rounds`, `movefuzz`, `semantics`, `combos`, `emit_c`, `hot`, `threads`, `lsp`, `interp_lite`, `cap_text`, `spec`, `fmt` and `repo`: all passed. `growth.sh` skips itself on Linux, so I have no result for it.

Cheers
