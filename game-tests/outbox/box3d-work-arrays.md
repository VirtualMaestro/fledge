branch: box3d-work-arrays
base: claude/box3d-package

# box3d: a long game keeps far less memory

Hi Alex,

I let your box3d package play long games. The physics is right everywhere, but the world grows with each step: a flat scene with 20 bodies keeps about 150 KB per step, and 40 bodies on a mesh or a height field more than 400 KB. At 60 steps a second the second one takes 1.5 GB in a minute.

What stays are the work arrays of the C code. There they lie on the stack (`int stack[B3_TREE_STACK_SIZE]`), here each call makes a new one, and `world_step` stores into the world, so nothing of the step can be freed. Half of a flat scene was the `array(512, new_index_pair())` of `collide_cross_pairs` alone.

Now the world keeps these arrays and uses them again:

- `BroadPhase.work`: everything that finding the pairs of a step needs
- `DynamicTree.work`: the stacks of the queries, casts and rebuilds. While a query runs, its tree is marked as busy, so a query that is started in the callback makes its own arrays as before
- `TaskContext.clip` and `TaskContext.continuous`: clip polygons, the triangles near a shape, and the context of the continuous step

Peak memory after 4,000 steps, `build --release`:

| program | before | here |
|---|---|---|
| 20 bodies on a box, pushed, added, removed, asked with rays | 592 MB | 30 MB |
| 40 bodies on a mesh, the same | 1,674 MB | 297 MB |
| 40 bodies on a height field, the same | 1,766 MB | 319 MB |
| 20 bodies in free fall | 626 MB | 13 MB |
| 20 boxes that get pushed | 484 MB | 12 MB |
| a step and a ray, 20 boxes at rest | 31 MB | 11 MB |

Every result is the same: the numbers in the tests of `box3d.fdg`, 360 games with going back in time and 123 random scenes, with and without joints, on all three grounds. There is a new test for a query in the callback of a query.

What still grows is small objects, mostly on meshes: the two `Simplex` of `shape_distance`, the caches of the triangles, `Manifold` and `LocalManifold`. Some of them would go away if `Simplex` had four value structs in place of an array. I left that out, because it touches many more lines. This does not need #160; with it the rest gets smaller too.

`TreeView` and `CompoundData` have a new field `work`, and `collide_hulls` and `collide_triangle_and_hull` take one more argument. Nothing in the README changes.

Cheers
