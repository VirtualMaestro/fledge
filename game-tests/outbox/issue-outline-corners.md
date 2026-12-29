# geometry/outline: more corners than asked

Hi Alex,

`around` says "at most `corners` corners", but it can give more:

```fdg
use geometry/outline

fn main() {
	// #####
	// ####.
	let seen: [u8] = [1, 1, 1, 1, 1, 1, 1, 1, 1, 0]
	let p = outline.around(seen, 5, 2, 4, 0.0, 4)
	print(len(p)/2)   // 5
}
```

The number is right before the edges are moved out by one step of the grid. After that the polygon is cut at the edge of the picture again and rounded, and both can make a new corner.

In 3,801 random pictures that got a polygon, 425 had more corners than asked, 369 of them with `corners` of 4 (up to 8 corners), the others with 5 or 6. From 8 on I saw none. Everything else was right: the polygons are convex and in the picture, and wherever `units` is a power of two, so that the numbers are exact, every pixel is inside.

I tried to leave out one more edge until the final polygon has few enough corners. That keeps the promise, but in 419 of the 425 cases the larger polygon saves too little, so there is none at all. So I did not make a pull request. What do you prefer?

1. The comment says that there can be a few more, and the caller must be ready for it.
2. The number is a promise, and such a picture gets no polygon.

Cheers
