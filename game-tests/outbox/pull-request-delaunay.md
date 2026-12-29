# geometry/plane: delaunay without gaps and overlaps

branch: fix-delaunay

Hi Alex,

I checked `geometry` and `geometry/plane` with exact fractions. `delaunay` gives wrong triangles for quite ordinary points:

| Points | Wrong on main | Here |
|---|---|---|
| 100 random ones, 100 sets | 27 with gaps | 0 |
| 30 random ones, 100 sets | 6 with gaps | 0 |
| grids of 2 x 2 to 10 x 10 in random order, 81 sets | 5 with overlaps, 1 with a gap | 0 |
| 3 to 59 points on a circle, 57 sets | 53 with overlaps | 0 |

The smallest one: `0,0  50,0.1  100,0  50,80` gives two triangles and leaves out `0 2 1`.

There are two reasons:

- **Gaps.** The large triangle around everything is only 32 times as large as the points. Where the rim is a little flat, its corners are inside of the circles, so the triangle at the rim is dropped. The comment mentions points nearly on one line, but it already happens with random points.
- **Overlaps.** For points on one circle, and each cell of a grid is one, rounding decides for each triangle on its own whether it goes. The hole that is left can have a shape that the new point does not see in full.

Now the points are added from left to right, so each one is outside of the triangles so far and is joined with the rim that it sees. Then edges are turned until the circles are empty. Which way three points turn is decided without rounding, so the result has no gap and no overlap, whatever the circle test says. One limit stays, and the comment says so: for points on one line up to rounding, a circle may hold another point.

It is also faster for many points, since not every triangle is looked at for every point. The order of the result is the same as before. Where several answers are right, as in a grid, it may choose another one.

40,000 random cases of all functions are right with the change, about a quarter of them for `delaunay`. The others (`convex_hull`, `triangulate`, `locate`, `segments_meet`, both `simplify`, `clip` and `voronoi`) were right before as well.

Cheers
