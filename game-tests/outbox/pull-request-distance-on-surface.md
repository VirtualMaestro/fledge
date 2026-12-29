# geometry/distance: grid says "not closed" when a grid point lies on a slanted face

branch: fix-distance-on-surface

Hi Alex,

`grid` and `signed` of geometry/distance return none for a closed mesh when a point lies on a face that is not square to an axis. An octahedron and an even grid are enough:

```
let p = [0.3, 0.0, 0.0, -0.3, 0.0, 0.0, 0.0, 0.3, 0.0, 0.0, -0.3, 0.0, 0.0, 0.0, 0.3, 0.0, 0.0, -0.3]
let s = distance.surface(p, [0, 2, 4, 2, 1, 4, 1, 3, 4, 3, 0, 4, 2, 0, 5, 1, 2, 5, 3, 1, 5, 0, 3, 5])?
distance.grid(s, distance.Grid { x: -0.3, y: -0.3, z: -0.3, step: 0.03, nx: 21, ny: 21, nz: 21, near: 0.0, most: 1000000000 })   // none
```

With sizes 0.3, 0.7 and 2.1 and 8 to 20 steps it was always none. One such point is enough for the whole grid.

The reason: on a slanted face the distance is some 1e-17 and not 0, so `signed` asks `inside`. All three rays come too near to the point itself, and `_surrounded` sees the faces under a part of the full angle, such as a half, which it takes for an open mesh. The page says that on the surface the answer is either.

Now `inside` looks how near the surface is before it says none, and answers false within rounding of it. That costs something only where it was none before. There is a test in distance.fdg with three octahedra. I compared the module with plain loops over all triangles on 400 random bodies: distances and sides are right everywhere, this was the only difference.

Cheers
