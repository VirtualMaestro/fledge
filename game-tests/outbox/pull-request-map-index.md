# `cs[z].view[z]` is refused when `cs` comes from `map`

branch: fix-map-index

Hi Alex,

a small one:

```
struct Cam { zoom: float, view: mat4 }

let cs = map(range(0, 3), q => Cam { zoom: 1.0, view: mat4(1.5) })
print(cs[z].view[z].x)
```

gives `FDG0006 only arrays, maps and strings can be indexed, found mat4`. With `let cs: [Cam] = map(..)` it compiles.

`lower.rs` turns `[i]` of a vector or matrix into a call, and for that it has to know the type. It knew the result of `map` only when the items are vectors themselves. Now it also knows it when they are structs or arrays of them, when `map` gets a function by name, and for `filter`, `slice`, `copy`, `unique` and `array(n, value struct)`.

`tests/ok/lanes_in_items.fdg` has these forms. For the other 1,133 `.fdg` files of the repository `check` says the same as before.

The branch contains the commit of `fix-lane-writes` (#131): stores like `cs[z].view[i].y = x`, which compile now, need it.

Cheers
