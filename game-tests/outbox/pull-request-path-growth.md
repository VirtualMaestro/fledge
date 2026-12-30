# navigation.path leaves its way in memory

branch: fix-path-growth
base: main

Hi Alex,

a small one in `packages/navigation`. Each call of `navigation.path` and `path_within` leaves the way that it found in memory, also when the program drops it. It is 8 bytes for each cell of the way, so 500 bytes for a call on a small map. A game with many units makes thousands of these calls each second.

```
use navigation

fn main() {
	let g: [u8] = array(4096, 1)
	var sum = 0
	if let n = navigation.grid(64, 64, g) {
		for i in 0..200000 {
			if let p = navigation.path(n, 0, 4095-i%50) { sum += len(p.cells) }
		}
	}
	print(sum)
}
```

| program | main | here |
|---|---|---|
| above, release build | 113 MB | 13 MB |

The reason: `_go_on` stores the way into the `Walk`, which also holds the grid of the caller. So for the compiler the way is a part of older data and must stay. `free_path` and `jump_path` don't do that and are fine.

Now `_go_on` only says that the goal is reached. `path_within` makes the way itself, and `go_on` puts it into `path` of the `Walk` as before. The results are the same: I checked them against Dijkstra on random grids.

Cheers
