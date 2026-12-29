# A grid point on a face made distance.grid give none; an example that does not build

branch: fix-near-faces
base: claude/last-1229

Hi Alex,

two small repairs for #133, so this is on top of claude/last-1229.

**geometry/distance.** `grid` gives `none`, "the mesh is not closed", for a cube from 0 to 0.3 and a grid with the step 0.1. The third point is 0.30000000000000004, so it lies on the face but its distance is 5e-17 and not 0. Then the rays are unsure and the angles give a half, and this one point makes the whole grid `none`. `signed` does the same for such a point. It happens for 0.3, 0.6, 0.7, 1.2 and 2.4, with `near: 0.0`. Now `inside` says "outside" for a point that only rounding keeps off a triangle; its comment already says that on the surface either answer is right. The new test fails without the change.

**spec/export.md.** The example of an object in a memory of its own has `@export fn open()`. It does not build: clang reports "conflicting types for 'open'", because of fcntl.h. I gave it the C name `object_open`. Maybe the compiler should say this itself some day, for names that the headers of the runtime have.

I also tested the new parts of #133 from outside, and the rest was right:

- `cells.swept`, `motion`, `voxels`, `bricks`, `contacts`, `changes`, `neighbors`, `grid/nearest` against plain search with exact fractions, `distance` against every triangle, `circles` against ways around polygons: about 90,000 answers
- objects in memories of their own: 12 objects, 4 threads that pass them around, callbacks that work on another object, errors in the middle of an operation, against a model in C++, in release, debug and with ASan: about a million calls
- `delete` of structs, arrays and maps in a graph that changes: 560 programs against a model that knows what is dead

Cheers
