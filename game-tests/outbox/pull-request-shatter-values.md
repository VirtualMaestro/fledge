# geometry/mesh: shatter gives wrong values to points in the middle of a lid

branch: fix-shatter-values

Hi Alex,

since "breaking and cutting are up to twice as fast" (ab4be56e2) `shatter` mixes the values of a mesh at the end, and until then a point carries the number of its row. `_fan` closes a lid with a new point in the middle and takes the mean of the values around it. In `shatter` that was the mean of the row numbers, so the point got the value of some other point.

A cube with its places as values, broken in two at (0.2, 0.5, 0.5) and (0.9, 0.4, 0.5):

```
point   0.555 0.488 0.486
values  0.486 0.0   1.0      (another corner of the lid)
```

With texture coordinates the inside of each shard gets a wrong picture, though the shape is right. `cut` alone is not affected.

Now `_fan` makes rows too: the mean of n rows as halves of halves, so `_mix` stays shallow. A test in mesh.fdg breaks a box into 1, 2 and 12 shards and checks that a value that is a place stays the place; it fails without the change. My random bodies (cells, rings, balls, 400 of them) had wrong values in 53 of 59 shatters, now in none.

Cheers
