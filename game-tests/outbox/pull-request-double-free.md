# own: a value with a second place in the round is not freed when that place changes
branch: fix-double-free

Hi Alex,
this one gives wrong output without any error, in `run` and in `build --release`. `run --interpret` is right:

```
struct Node { n: int  name: str }
struct Box { item: Node  k: int }

fn wrap(x: Node, k: int) -> Box = Box { item: x, k: k }

for i in 1..5000 {
	let c = wrap(w.cur, i)
	c.item = node(i+7)       // frees the old w.cur
	w.cur = node(i)          // frees it again
	w.old = node(i+9)        // now shares memory with w.cur
}
```

If `w.cur` isn't replaced in that round, it is even worse: it points to freed memory.

The box is new, but it holds older data, so `links.rs` puts both into one class and the store into `c.item` is planned as a store into older data. That's fine for keeping the new value. `frees` then also takes the old value of `c.item` for one that has no other place, which only holds when the box itself is older.

It happens in other shapes too: a second name for a literal (`let b = Box { item: w.cur, k: i }`, `let c = b`), arrays and maps of the round, a value from `pop` or `remove` that goes into such a box, `pop` out of an array of the round, and a function that the loop lets free (`kdrops`).

The fix has two parts, both in `src/own.rs`. A store or a `pop` still frees when the struct, array or map it changes was surely there before the loop: `Origins` follows the variable back through `let`, `=`, `for x in` and patterns. When that doesn't settle it, `Seconds` answers another question: does anything the loop runs put a value that may already have a place into data of these types? If not, freeing is fine. So `for e in filter(w.ents, ..) { e.path = [..] }` still frees as before, also with `push(w.ents, Ent { .. })` in the same loop.

Tests, all in `tests/ok`:
- `replaced_once.fdg`: 13 tests, 11 fail on main.
- `replaced_places.fdg`, `replaced_pops.fdg` and `replaced_same_texts.fdg`: the same for builtins, closures, interfaces, generics, maps, `lock` and texts. 96 tests, 68 fail on main.

What it costs:
- I compared the C of all programs in `tests` and `examples` that build on their own with `build --release`. Only `tests/ok/keep_map_choice.fdg` changed: one loop there no longer frees what it replaces.
- 67 small game-like loops (find an entity, filter, sort, collect and change) have the same peak memory as before. The one shape I know that loses its frees is a loop over `filter(..)`, a slice or a collected list that also makes a value from parts of an existing one (`Ent { .., path: w.player.path }`).
- Compile time is about the same: a chain of 3000 functions takes 829 ms, 855 ms on main.

I found it with random programs whose loops take values out, name them and store them again.

On Linux x64 I ran `PART=ok tests/run.sh` plus the memory, replaced, rounds, movefuzz, semantics, spec, fmt, lsp, repo, hot, emit_c, combos, threads and interp_lite scripts, all green. It also merges cleanly with #6, #15, #16, #18 and #22, and 250 random programs with 60 functions each are right with all of them together. I haven't run the rest of the suite, or anything on macOS and Windows.

Cheers
