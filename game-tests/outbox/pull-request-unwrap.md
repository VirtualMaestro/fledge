# unwrap: triangles of one chart could lie on each other

branch: fix-unwrap

Hi Alex,
`packages/unwrap` promises sheets without overlap. I checked that on random meshes (balls, hills, rings, boxes, loose triangles, some of them rough or with doubled points), pixel by pixel. Charts never touch each other, the gap is always there, no triangle is turned over and none gets lost.

But inside one chart two different places of a mesh could get the same pixels: 24 of 3,600 random cases. A small one has three triangles at one edge:

```
points  (-2, -1, -2) (-3, 0, 2) (2, -2, 2) (2, -1, -2) (0, 0, 1)
corners 4 1 3  0 3 1  1 3 2
```

Two of them lie on the same side of the edge, the smaller one inside the other. The check after flattening only looks for lines of the border that cross, and here none do. The same happens when the triangles around a point go around more than once, because edges with a common point are left out.

When no lines cross, one triangle can only lie on another if it does so next to the border as well. So the check now takes a point just inside each border edge and asks whether another triangle holds it. Such a chart is then cut into pieces, as others that fold, and the pieces are checked in the same way when they grow. The same triangle twice stays allowed, it does no harm.

With this the 3,600 cases have no overlap. The result changed in 6 of 600 other cases and is byte for byte the same in the rest. A ball of 20,000 and hills of 45,000 triangles give the same result as before and take about the same time.

The new test fails on main and passes in `run`, `--interpret` and `--release`.

Cheers
