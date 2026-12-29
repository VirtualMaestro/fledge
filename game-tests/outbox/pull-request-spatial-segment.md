# spatial/cells: a segment or a radius as long as the whole range

branch: fix-spatial-segment

Hi Alex,

Two questions of `spatial/cells` give a wrong answer at the limit of the coordinates, where a difference or a sum is 2^63 and no longer fits a `long`:

- `segment` from -`LIMIT` to `LIMIT`: a box at the far end comes first instead of last, and boxes can be missing.
- `within` with a coordinate of `LIMIT` and a radius of `LIMIT`: the list is empty.

```fdg
use spatial
use spatial/cells

fn main() {
	let l = spatial.LIMIT
	if let c = cells.cells(l) {
		cells.put(c, 1, spatial.box(0, 0, 0, 3, 3, 3))
		cells.put(c, 2, spatial.box(l, 0, 0, l, 3, 3))
		let a = spatial.Point { x: -l, y: 1, z: 1 }
		let b = spatial.Point { x: l, y: 1, z: 1 }
		for id in cells.segment(c, a, b) { print(id) }   // 2, 1; it should be 1, 2
		print(len(cells.within(c, b, l)))                // 0; it should be 2
	}
}
```

One step inside the limit all is right. `_Part` now has both numbers as `u64`, and the box around a point is made without the sum. The test "limits" has both cases and fails without the change.

I found it with random worlds (put, erase, refit, boxes, points, rays) for `cells`, `moving`, `rtree`, `bvh` and `sweep` against a plain search with exact numbers. With the change 32,000 worlds with 3.5 million answers are all right. The other four indexes had no wrong answer before it either.

Cheers
