# atlas

Places many pictures on a few large ones, the pages of a texture atlas, in [Fledge](https://github.com/chromealex/fledge)
alone. It works with sizes and shapes only; copying the pixels is up to the caller. The same input gives the same
pages on every machine.

```fdg
use atlas

fn main() {
	let square = atlas.Sprite { w: 30, h: 30, rotate: 0, first: 0, last: 0 }
	let sign = atlas.Sprite { w: 60, h: 20, rotate: 1, first: 0, last: 0 }
	match atlas.pack(atlas.Order { sprites: [square, sign, square], rows: [], names: [], groups: [], settings: atlas.plain() }) {
		ok(p) => {
			print($"{p.sizes[0]} x {p.sizes[1]}")
			for at in p.places { print($"page {at.page}: {at.x} {at.y}, turned: {at.turned}") }
		}
		err(e) => print(e)
	}
}
```

- `settings`: the largest and least side of a page, empty pixels between pictures (`padding`), pixels of the edge that are
  repeated around each (`extrude`), `align`, sides that are powers of two (`pow2`), and `tight`. `plain()` gives good ones
  to begin with.
- Rectangles are placed with MaxRects, best short side first, on the smallest page that holds them all. If one page of the
  largest size is not enough there are several, and sprites of one of the `groups` stay together where they fit.
- `tight`: a picture may lie in the empty corner of another one. For this `rows` has two numbers for each row of a sprite, the
  first column that is used and the one after the last; `first` and `last` say where those of the sprite are. A sprite
  without rows counts as a rectangle. Where shapes save nothing, the result is that of rectangles.
- `written` gives the pixels that a sprite writes to its page, with the repeated edge.

`geometry/outline` finds a polygon with few corners around the pixels of a picture, to draw it with fewer empty pixels.

Run `fledge test` on `atlas.fdg` to check the package. MIT license.
