# Work arrays that stay in their function lie on the stack

branch: stack-arrays
base: main

Hi Alex,

I ran your Box3D package for a long time (bodies come and go, impulses, rays), and its memory grows by about 350 KB per frame: 1.4 GB after 4000 frames with 60 bodies, and it never comes back. The results are right, the world hash is the same in all modes.

The reason is not the package. `collide_cross_pairs`, `query_tree_view`, `build_face_a_contact` and others make a work array in each call, as the C code does on its stack:

```
let stack: [int] = array(512, 0)
```

One callback of the type `fn(int, u64) -> bool` keeps something, so all calls of that type may keep something, and no region on the way can be freed. With 50,000 calls per 1000 frames these 4 KB add up. Any game that is written like this has the same problem.

With this change such an array lies on the stack of its function. The compiler does it when nothing leads to the array after the function returns, or after the round of the loop that made it. `src/links.rs` knew almost all of that already. The number of items must be written there (`array(512, 0)` or `[1, 2, 3]`), and the items are numbers, bools or value structs. Other functions may read and change the items. A push, a store of the array itself, a closure, C code or parallel code leave it in a region as before. The limits are 16 KB per array and 32 KB per function, and a function that calls itself, also through others or through function values, has none, so deep recursion goes as deep as before. In release builds the C compiler could still make a function with such an array a part of a recursive caller, so a function that a recursive one reaches is marked `noinline`. A recursion that goes through C code (a callback that C keeps and calls later) is not seen; it gives the same results but goes less deep. spec/memory.md says so.

| program | main | here |
|---|---|---|
| tests/memory/stack_arrays.fdg, 1.5 million queries | 2989 MB | 2 MB |
| Box3D, 60 bodies that come and go, 4000 frames | 1386 MB | 347 MB |
| Box3D, 50 falling bodies, 3000 frames | 1072 MB | 505 MB |

Peak memory, `--release`. The Box3D numbers are with your branch joined.

- Compile time stays as on main, also for a generated program of 16,000 functions that call each other in circles.
- It works in `run`, `build` and `build --release`. The interpreters and `--hot` keep the arrays in a region: under `--hot` a new version of a called function could store the array.
- The guard below the stack of a thread is 1 MB now (address space only), also in `std/jobs.c`, `std/http.c` and `std/websocket.c`. With one page a function with large arrays could step over it and write into other memory instead of FDG1009.
- Tests: `tests/ok/stack_arrays.fdg` has the arrays that may lie there and all kinds that may not (returned, stored, captured, swapped in a loop, pushed into by a callee, deep recursion through a function value), `tests/faults.sh` has a deep recursion above functions with such arrays, and `tests/memory/stack_arrays.fdg` checks the memory. I also ran some hundred random programs that pass arrays around, with the interpreter as the judge and with ASan.

What still grows in Box3D after this (about 90 KB per frame) is the stack of `query_tree_view`, because its callbacks may lead to another query, arrays whose length is not written there (`array(point_capacity, ..)`) and small structs that a function makes and gives back, like `new_simplex()`. In the package they could be reused from frame to frame.

Cheers
