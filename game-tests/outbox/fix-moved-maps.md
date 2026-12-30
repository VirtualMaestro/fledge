# A map that a loop replaces by a new one from a call leaks its old tables

branch: fix-moved-maps
base: main

Hi Alex,
A game loop that rebuilds a map each frame grows, although the old map is freed:

```
fn near(r: int) -> {str: int} {
	let m: {str: int} = {}
	for k in 0..40 { m[$"unit {r} {k}"] = k }
	return m
}

for i in 0..frames { w.near = near(i) }
```

`tn_made_v` moves the new map to the arena of the loop entry by entry, so its table starts with 4 places there and grows to 8, 16, 32. The tables that it outgrew on the way belong to nobody and stay. That is about 2 KB a frame for 40 entries, and nothing for a map with up to 4, which is why the cases of `tests/growth.py` are flat. Now the new table has room for all entries at once.

The second half is about keys of `u64`. `movable` said no to such a map, with the comment that unsigned keys are not in the shape. So the loop never freed one, nor anything that holds one. But the shape needs to know only whether a key is a text: the hash and the table are the same for `int` and `u64`. I took the condition out.

Release build, a map of 40 entries replaced in each round, bytes that stay per round (`fledge run` gives the same):

| what is replaced | before | after |
|---|---|---|
| `{str: int}` or `{int: int}` | 2,060 | 0 |
| `{u64: V}`, V a value struct | 5,770 | 0 |
| a map of 10 maps | 21,990 | 0 |
| a map of 40 enums that hold a map | 88,580 | 0 |

`tests/memory/moved_maps.fdg` has a peak of 263 MB before and 2 MB now.

`run --interpret` still keeps the replaced map, as spec/memory.md says for calls there.

**Tests.** `tests/ok/moved_maps.fdg` checks the entries, their order and further growth for maps of 0 to 200 entries, all kinds of keys (also 0 and the largest u64), and maps with gaps after `remove`. `tests/memory/moved_maps.fdg` is the loop above with three kinds of maps. Both are clean under ASan. Together with #194 I also ran 2,900 random programs that hold keys and values while the map is replaced, and none gave a wrong result.

Cheers
