# own: a literal under a name in a function may not hold a value from elsewhere

Hi Alex,

This one is a use after free in quite ordinary code, so I'd look at it before my other pull requests:

```
struct Item { n: int, name: str }
struct Box { item: Item, k: int }
struct P { last: Box, cur: Item }

fn note(p: P, k: int) {
	let b = Box { item: p.cur, k: k }
	p.last = b
}

fn put(p: P, i: int) { p.cur = Item { n: i, name: "item "+str(i) } }
```

If a loop calls `note(p, i)` now and then and `put(p, i)` each round, `p.last.item` soon points to freed memory. `fledge run` and release builds stop with FDG1033, or, with `push(p.log, b)` instead, go on and give wrong numbers. `run --interpret` is right. With `p.last = Box { item: p.cur, k: k }` in one line everything is right too.

**Why.** `born_top` in `src/own.rs` takes every struct or array literal, so `b` is made in the arena of the calling loop and the function stays in `pkeep`. But it never looks at what is in the literal. Two things go wrong:

- `p.cur` now has two places and the caller doesn't know that. `dcalls` lets `put` free the item that it replaces.
- The value in the literal may be younger than the arena. If `p` is made in the round and only its `log` is older than the loop, the item is gone with the round.

**The fix.** The literal has to be `strict`, or new as a whole (`new_value`), as for every other value that such a function stores. If it isn't, the function is treated like one that stores `p.cur` directly: the loop frees nothing, which is safe.

It only makes the set of these functions smaller. `tests/memory/callee.fdg` stays flat at 2 MB.

Tests: `tests/ok/keep_callee_let.fdg` has five cases, and four of them fail without the change, under `run` and as release builds. The last one, about a younger value that the function gets, needs ASan to show it (`tests/memory.sh`). This program prints 4016000 as a release build, where 2015890 is right (`P` is `{ log: [Box], cur: Item }` here):

```
fn main() {
	let log: [Box] = []
	var s = 0
	for i in 0..2000 {
		let p = P { log: log, cur: Item { n: i, name: "item "+str(i) } }
		let t = "junk "+str(i)
		note(p, len(t))              // let b = Box { item: p.cur, k: k }, then push(p.log, b)
	}
	for b in log { s += b.item.n+len(b.item.name) }
	print(s)
}
```

On Linux x64 I ran `PART=ok tests/run.sh`, `tests/memory.sh --short`, and the replaced, rounds, movefuzz, semantics, spec, fmt, lsp, repo, hot, emit_c, combos, threads and interp_lite scripts, all green. Not the rest of the suite, and nothing on macOS or Windows. #6 and the next one touch the same file, and all of them merge cleanly in any order.

Cheers
