# own: two values under names in a function that stores them, whichever stands first

Hi Alex,

Another use after free in ordinary code, a different cause from #15:

```
struct Item { n: int, name: str }
struct Box { item: Item, k: int }
struct Shop { log: [Box] }

fn add(s: Shop, k: int) {
	let t = Item { n: k, name: "item "+str(k) }
	let b = Box { item: Item { n: 0, name: "" }, k: k }
	b.item = t
	push(s.log, b)
}

fn main() {
	let s = Shop { log: [] }
	for i in 0..4 { add(s, i) }
	for b in s.log { print($"{b.k} {b.item.n} {b.item.name}") }
}
```

`fledge run` and release builds print `item 3` four times. `run --interpret` prints item 0 to item 3. With the two `let` lines swapped everything is right.

**Why.** `dyn_ok` accepts `b.item = t`, because `born_top` accepts both `t` and `b`. But `born_outer` looks at the lets once, from top to bottom. When it comes to `t`, it doesn't know yet that `b` goes to the caller, so `t` stays in the function's own arena, and `s.log` keeps a pointer into it.

**The fix.** `born_outer` repeats its pass until it finds nothing new, so the order doesn't matter, also with three values inside each other.

Tests: `tests/ok/keep_callee_lets.fdg` has nine cases. Six fail without the change under `run`, and all pass with it in the three modes.

On Linux x64 I ran `PART=ok tests/run.sh`, `tests/memory.sh --short`, and the replaced, rounds, movefuzz, semantics, spec, fmt, repo, hot, emit_c, combos, threads, interp_lite and lsp scripts, all green. Not the rest of the suite, and nothing on macOS or Windows. It is independent of #15 and merges with it in any order.

Cheers
