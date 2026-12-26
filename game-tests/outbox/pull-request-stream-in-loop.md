# own: `map` or `count` of a stream in an expression also uses the values that it names
branch: fix-stream-in-loop

Hi Alex,
this valid program makes the compiler panic, with `run` and with `build --release`. `run --interpret` prints 20:

```
struct Src { at: int, end: int }

fn next(s: Src) -> int? {
	if s.at>=s.end { return none }
	s.at += 1
	return s.at
}

fn main() {
	let nums: [[int]] = []
	var n = 0
	for i in 0..5 {
		let s = Src { at: 0, end: 3 }
		let k = [i, i+1]
		n += len(map(s, x => k))
		push(nums, k)
	}
	print(n+len(nums))
}
```

```
panicked at src/own.rs:1428:13:
src/own.rs: something stores into v4 of `main` that only_used does not know
```

`map`, `filter`, `count` and the others over a stream become a match with a loop in the body of its arm. When that match isn't the whole value of the statement, `only_used` doesn't look into the body, so it misses that `k` is used there. `cleans_but_stores` does see it, and the assert fires.

Now `only_used` and the two counters of uses in `own.rs` look into these bodies too. The two counters were the same function, so I made one out of them.

There is a second way to the same panic, where the function gives older data and doesn't use `k` at all:

```
n += len(map(s, x => all[x-1]))     // `all` is older than the loop
push(nums, k)
```

Here `map` puts older data into its result, so its `push` counts as a store into older data, and that store is in no site. `plan` already skips such a loop, but only after `born` has run. I moved that check in front of `born`. The loop frees nothing, as before.

`tests/ok/keep_stream_uses.fdg` has 8 tests: the value in the items, in new arrays, changed by a call, in the stored value itself, taken out with `pop`, the same in a function, and older data in the items. 5 of them panic on main.

On Linux x64 I ran `PART=ok tests/run.sh` plus the memory, replaced, rounds, movefuzz, semantics, spec, fmt, lsp, repo, hot, emit_c, combos, threads and interp_lite scripts, all green. It merges cleanly with #6, #15, #16, #18, #22 and #34. I haven't run the rest of the suite, or anything on macOS and Windows.

Cheers
