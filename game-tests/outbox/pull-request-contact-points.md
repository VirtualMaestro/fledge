# geometry/convex: contacts always have their points

branch: fix-contact-points

Hi Alex,

I compared `geometry/convex` with the hull of all differences of two bodies (boxes, cylinders, clouds of points, at any angle and resting on each other). No answer was wrong: `relation`, `distance`, `triangles_meet`, and the depth and normal of `contact` are all right. But `contact` often says less than it could. For 6,000 pairs, of which 2,218 touch:

| `contact` | main | here |
|---|---|---|
| together, with points | 1,479 | 2,218 |
| together, `points: false` | 580 | 0 |
| `Unknown` | 159 | 0 |

Without the points a physics step does not know where to push. For two boxes at any angle it is about one contact in four. And two boxes with the same center can be `Unknown` although they are deep in each other.

There were four reasons:

- A flat side is made of several triangles with the same distance. The first one was taken, although the point is often over another one. Now the one it is over is taken.
- When the 26 directions gave no start, the second search forgot which points of the two bodies its corners came from. It keeps them now.
- The start had to hold the origin strictly inside. For bodies with one center, or that only touch, it lies on a face, an edge or a corner. That is allowed now, and what is missing is filled up to four corners.
- A new corner in one plane with a face could make a triangle without an area, and that ended the search. Such faces are replaced as well now.

If the bodies only touch, the answer is now `Together` with a depth of 0, a normal and the points.

24,000 pairs: no wrong answer, 2 are still `Unknown`. The time is about the same (within a few percent for boxes in a release build). There is a new test, and each of its three parts fails on the old code.

Cheers
