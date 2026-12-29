# A new map of value structs stored in a loop freed nothing

branch: fix-map-of-values

Hi Alex,

I know that memory changes for 1.0 are closed, so take this for 1.0 or for 1.1 as you see fit. It is small, and the growth is easy to run into:

```
for i in 0..n {
	w.at = {1: Pos { x: f64(i), y: 0.5 }}
}
```

If `Pos` is a value struct (also one that the compiler made one), a vector or a `u128`, the loop keeps every map, about 230 bytes a round for this one. In a loop of a game nothing else of the round is freed then either. The same map filled with `m[1] = ..` is fine, and so is a literal with ints, texts or arrays.

The reason: `movable` in `own.rs` refuses such maps, because "boxes of map values are not in the shape". They are by now: `Shape` writes the size of the box as the fourth number of a map, and `tn_drop_in` uses it. Only `tn_made_v` did not. So it copies the box now, and `movable` allows these maps. Maps with `u64` keys stay as they were.

`tests/rounds/map_new_values.fdg`, a world with five such maps, release build, peak memory:

| | 200,000 rounds | 800,000 rounds |
|---|---|---|
| main | 228 MB | 906 MB |
| here | 16 MB | 16 MB |

`tests/ok/keep_map_values.fdg` has the kinds of values: value structs, options of them, enums with them, `u128` and `i128`, in fields, arrays, maps and structs. I also ran 330 random programs with such maps, other names for them, functions, branches and `delete`, the release build under ASan against `--interpret`: no difference and no report. `tests/memory.sh` and `tests/rounds.sh` pass. It merges with claude/last-1229 and gives the same there.

Cheers
