# A library leaks, and a debug one crashes, after a runtime error inside a loop

branch: fix-loop-errors
base: main

Hi Alex,

```
struct Out { nums: [int], parts: [str] }

@export
fn step(size, bad: int) -> int {
	let o = Out { nums: [], parts: ["", ""] }
	for i in 0..3 {
		o.nums = array(size, i)
		o.parts[i%2+bad] = "x"
	}
	return len(o.nums)
}
```

A host that calls `step(200000, 1)` gets FDG1001 each time, which is right. But the arrays that the loop kept are never freed. Tasks of `spawn` that end with an error do the same. And in a debug library (`--lib static` without `--release`) the next call after such an error can crash the host in `tn_lib_retire`.

The reason: while such a loop runs, the records of large data in the arena below it hang on the `tn_side` in the frame of the loop, and so does its list of freed blocks. A runtime error jumps over that frame, and `tn_sides_back` does not give them back. Now `tn_raise_placed` notes them before the jump, and `tn_sides_back` puts them back as `tn_side_drop` does for a `return`. The crash was a record without an owner, which `tn_drop` skips and `tn_lib_retire` did not.

Peak memory of the host, release library, every call ends with the error:

| calls | size | main | here |
|---|---|---|---|
| 1,000 | 200,000 | 800 MB | 4 MB |
| 4,000 | 200,000 | 3,195 MB | 4 MB |
| 4,000 | 5,000 | 199 MB | 2 MB |
| 4,000, small texts only | 100 | 43 MB | 2 MB |

A stack overflow (FDG1009) still jumps from the signal handler without this, so there the old behaviour stays.

Test: a new part of `tests/memory.sh`, with a release library and a debug one under AddressSanitizer. On main the first grows by 550 MB and the second crashes.

Cheers
