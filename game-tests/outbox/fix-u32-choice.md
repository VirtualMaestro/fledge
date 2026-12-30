branch: fix-u32-choice
base: claude/next-1229 (main once #175 is merged)

# A choice, max, min and abs of u32 items are longs too

Hi Alex,

This is a small one on top of #175. Two of my pull requests do not fit together there: #154 gives `c ? a : b` the type of its sides, and #171 reads the items of a `[u32]` as longs. With a vector somewhere in the program, a choice of such items is a u32 again and wraps, without an error:

```
fn main() {
	let v = vec2(1.0)
	let xs: [u32] = [4000000000]
	for x in xs {
		print(x*2, (x>4 ? x : x)*2, max(x, 1)*2, v.x)
	}
}
```

| | `x*2` | `(x>4 ? x : x)*2` | `max(x, 1)*2` |
|---|---|---|---|
| main | 8000000000 | 8000000000 | 3705032704 |
| #175 | 8000000000 | 3705032704 | 3705032704 |
| here | 8000000000 | 8000000000 | 8000000000 |

Without `v` all three have always been 8000000000. `max`, `min` and `abs` were wrong before too, so I took them along.

Now a choice, a `match` and `max`, `min`, `abs` count as an item as soon as one of their values is an item. Where a u32 is wanted they still go in, as in `uvec2(x>4 ? x : x, 1)`. Variables of type u32 wrap as before, and a function `max` of your own is left alone. GPU code does not change.

The new test in tests/ok/u32_range.fdg fails on #175.

Cheers
