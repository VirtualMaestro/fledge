# own: a store into a value that the function gives away, from a loop of the function

Hi Alex,

This one is easy to hit, so I'd look at it before the others:

```
struct Item { n: int, name: str }
struct Shop { items: [Item] }

fn add(s: Shop, k: int) {
	let b: [Item] = []
	for i in 0..4 {
		let nm = "item "+str(k+i)
		push(b, Item { n: k+i, name: nm })
	}
	s.items = b
}

fn main() {
	let s = Shop { items: [] }
	add(s, 10)
	for t in s.items { print($"{t.n} {t.name}") }
}
```

`fledge run` and a release build print `13 item 13` four times. `--interpret` prints item 10 to item 13. With ASan it is a use-after-poison, and when the call stands in a loop of the caller, with data of the round as the argument, it can stop with FDG1033.

`add` makes b in the arena of its caller, and so does everything that is stored into b. When the caller has no arena to give, `ks` is null, and null means the current arena. At the top of `add` that is fine. Inside the loop the current arena is that of the round, so the items and their texts are freed with the round, while b itself lives on.

`Walk::target` gave `Target::Outer` for these stores even inside a keep loop of the function. Now they get `Target::OuterOr`, as stores into deeper places such as `push(b.all, x)` already do: the arena of the caller, or the one below the loop.

The new test `tests/ok/keep_callee_loop.fdg` has five cases, and three of them fail without the change. I also wrote a small generator of functions that fill arrays and structs in loops and then store them. Of its first 41 programs 10 gave a wrong result or stopped under `run` before the change, and none do now.

On Linux x64 tests/ok, memory --short, replaced, rounds, movefuzz, semantics, spec, fmt, repo, hot, emit_c, combos, threads, interp_lite and lsp pass. Nothing ran on macOS or Windows. The branch is separate from #6, #15, #16 and #18, which change the same file, and it merges with them without conflicts.

Cheers
