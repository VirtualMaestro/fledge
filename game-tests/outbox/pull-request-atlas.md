# atlas: orders that fit are not refused, and least_page also counts without pow2

branch: fix-atlas

Hi Alex,

I checked the new `atlas` with random orders, pixel by pixel. No picture ever overlapped another one, left its page or came too near, so the packing itself is right. But some orders are refused or get larger pages than they need:

1. **`tight` refuses sprites that fit.** With `most_page: 100` and `pow2: 1` a height above 64 is rounded to 128, so the width of 100 is left out as well. Then the last way out puts the sprites on the page in the order they came, not large ones first, and that can fail. If a sprite only fits as a shape, the error is "does not fit into a 100 page". The same sprites in another order are fine.
2. **Very little to draw, or sparse shapes.** Widths above 1.6 times the root of the area are never tried, also when nothing else was tried. 30 x 20 pixels in a picture of 140 x 20 get a page of 128 x 128 with `least_page: 64`; 64 x 64 is enough.
3. **A picture without a visible pixel**, such as an empty frame of an animation, has no place as a shape. So one of them switches `tight` off for the whole order, or the order is refused.
4. **`least_page` does not count without `pow2`** when rectangles are placed: one sprite of 10 x 10 with `least_page: 64` gives a page of 12 x 12.

Now the largest side is always allowed, whatever its number is; the least width that can do is tried, and wider ones until something fits; an empty picture is placed at 0, 0; and `least_page` is the lower limit in both cases. There is a test for each.

32,000 random orders are right with the change. Compared with the old code on 8,000 of them, no page got larger except by `least_page`, 346 orders need less room, and 62 that were refused now fit.

One question, not changed here: with `extrude: 0` a sprite with rows still gets one repeated pixel around it, so a sprite as wide as the largest page is refused with `tight: 1` and fits with `tight: 0`. Is that intended?

Cheers
