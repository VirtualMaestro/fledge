# A long `map` in a release build never frees what the helper threads made, and `delete` refuses it

branch: fix-parallel-map
base: main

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
| the one above, 5 rounds | 104 | 43–51 | 33 |
| 20 rounds | 418 | 46–57 | 33 |
| 80 rounds | 1,548 | 47–66 | 33 |
| 5,000 rounds | | 47 | |
| `map` to structs with a text and an array, 40 rounds | 723 | 78 | 71 |
| `t.rows = map(..)` in each round, 40 rounds | 577 | 141 | 134 |

`run`, `build` and `--interpret` were not affected, they use one thread here. How much is lost depends on how the threads share the work, so the peak of the same program changed from run to run. That is how I noticed it: a test of `packages/sampling` kept 7 MB a round, but only sometimes.

There is also a wrong result, from the same cause. `delete` does not know the arenas of the helpers, so a correct program stops, and only in a release build:

```
struct Node { key: int, tags: {str: int} }

fn main() {
	let nodes = map(range(0, 60000), i => Node { key: i, tags: {"a": i} })
	for i in 0..len(nodes) { delete nodes[i] } // FDG1035: this object belongs to another thread or task
}
```

**The fix.** A helper now works in an arena on loan, as `tn_work_on` does it for `parallel for`. When the loop has ended, the loan goes to the thread that waited for it, as a `TN_LOAN` record in the arena where the result is, so it goes when the result goes. For `any`, `sum` and the others whose items keep nothing, a helper releases what it made at the end of its parts. The compiler says which of the two it is (`TN_PAR_KEEPS`).

A loan now has a list of its chunks by address (`tn_lend`, `tn_lent_has`). Until now a lookup went through all records of a loan, and there is one record for each map. With loans from `map` a program that keeps texts of many rows with maps in them would have become quadratic. `parallel for` gets the same.

The loan of a helper starts with 512 bytes and then grows, because a `map` of a few slow calls is parallel too, and a program may keep the results of thousands of them. Each such `map` costs about 2 KB more than on main (800 kept maps of 12 small arrays: 3.8 MB, before 2.4 MB).

If a part fails, nothing changes: the caller runs the loop itself, and the loans stay as they are, because a helper may still write into the items.

**Tests.** `tests/ok/parallel_map.fdg` has the `delete`, the rows with maps, and long texts and large arrays in items. `tests/memory/parallel_map.fdg`: 660 MB before, about 55 MB now, with 1 to 16 threads. `tests/ok/parallel_small.fdg` is for a mistake that I made on the way: a small chunk that such a loan gave back was taken for a text of 40 KB. A spare chunk is asked for its room now, and with ASan the runtime checks it, because `TN_UNPOISON` hid it. Because memory is freed now that was never freed before, I also looked for reads of freed memory. I changed the emitted C so that every such loop runs on the helpers only, however short it is, and ran it under ASan and UBSan: 92 files of `tests/ok` (561 loops), the same with each test in a loop, and 320 random programs that store, replace, share and return such rows. All gave the output of the plain build. The new tests are clean under ThreadSanitizer too, and `tests/memory.sh` and `tests/threads.sh` pass.

Cheers
