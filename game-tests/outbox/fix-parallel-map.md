# A long `map` in a release build never frees what the helper threads made

branch: fix-parallel-map
base: claude/next-1229

Hi Alex,
`build --release` runs a long pure `map` on several threads. Each thread takes memory from its own arena, but nobody ever released the arenas of the helpers. So everything that they made for the items stayed until the program ended:

```
fn round(n: int) -> int {
	let rows = map(range(0, n), i => [i, i+1])
	var sum = 0
	for r in rows { sum = (sum+r[0]+r[1])%1000003 }
	return sum
}

fn main() {
	var sum = 0
	for _ in 0..int(args()[0]) { sum = (sum+round(1000000))%1000003 }
	print(sum)
}
```

Peak memory in MB, Linux, 4 threads:

| program | before | here | `FLEDGE_THREADS=1` |
|---|---|---|---|
| the one above, 5 rounds | 108 | 35 | 33 |
| 20 rounds | 340 | 41 | 33 |
| 80 rounds | 1,094 | 41 | 33 |
| `map` to structs with a text and an array, 40 rounds | 723 | 78 | 71 |
| `t.rows = map(..)` in each round, 40 rounds | 577 | 141 | 134 |

`run`, `build` and `--interpret` were not affected, they use one thread here. How much is lost depends on how the threads share the work, so the peak of the same program changed from run to run. That is how I noticed it: a test of `packages/sampling` kept 7 MB a round, but only sometimes.

**The fix.** A helper now works in an arena on loan, as `tn_work_on` does it for `parallel for`. When the loop has ended, the loan goes to the thread that waited for it, as a `TN_LOAN` record in the arena where the result is, so it goes when the result goes. For `any`, `sum` and the others whose items keep nothing, a helper releases what it made at the end of its parts. The compiler says which of the two it is (`TN_PAR_KEEPS`).

If a part fails, nothing changes: the caller runs the loop itself, and the loans stay as they are, because a helper may still write into the items.

**Tests.** `tests/memory/parallel_map.fdg`: 540 MB before, 45 MB now, with 1 to 16 threads. Because memory is freed now that was never freed before, I also looked for reads of freed memory. I changed the emitted C so that every such loop runs on the helpers only, however short it is, and ran it under ASan and UBSan: 91 files of `tests/ok` (555 loops), the same with each test in a loop, and 220 random programs that store, replace, share and return such rows (2,322 loops). All gave the output of the plain build. The new test is clean under ThreadSanitizer too, and `tests/memory.sh` and `tests/threads.sh` pass.

Cheers
