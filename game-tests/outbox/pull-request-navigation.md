# navigation: agents stop at corners of walls, crowds slow down, fine planets; and refreshes that keep memory

branch: fix-crowd-spread

Hi Alex,
I tested the rest of `packages/navigation` against models of my own: `mesh`, `corridor`, `ground`, `crowd`, `sphere` and the three `volume` modules. `ground` and the `volume` modules gave no wrong answer. The others had errors, and this fixes them. It doesn't touch the files of #102.

**mesh, corridor.** On 16,000 small random meshes 281 went wrong on main:

- An agent with margin 0 could stop at the corner of a wall for ever. The smallest case is a floor of 3 by 2 columns with one of them missing: from (0.5, 1.5) to (2.5, 1.5) it stays at (1, 1). `walk` looked for a portal with both ends included, so at a corner it took the first one, also when the line doesn't go on from there. Now a portal counts only between its ends, and at a corner or along a border `walk` looks through the rectangles around that point. `corridor.move` goes on from the rectangle that leads farthest along the way, when the agent stands in more than one.
- An agent that slid along a wall and came to stand on the line of a portal, but beside it, was sent through the wall. `pull` now goes along the wall to the near end of the portal first, and may turn back there. Before, it lost that turn, and the way and its cost were too short.
- With a margin above 0 an agent whose goal lies exactly on the line of a wall swung to and fro near the last corner and never arrived. The corner before such a goal stays on the wall now.
- `path` used links that land in a closed area. Walking into one was already refused.
- A corner that `margin` moves off a wall was only checked against the area of the rectangles, not whether one can walk between them. In rare cases the way went over a ledge.

After it 42,000 new meshes, with an agent walking on each and pushed about on some, have no error in ways and agents. In 35,000 of them the points lie exactly on borders and corners of columns. One thing is left there, as on main: a straight `walk` that runs exactly along the border of two columns can choose the side that is closed later on, although the other one is open. That was 4 of the 42,000, so I left it.

**crowd.** `spread` slowed down an agent that is pushed from behind: it divided by the square of the speed where it needs the speed. With a wish of 2 and a push of 1 forward it gave 1.33, now it is 2. 971 of 3,000 random cases were wrong, now 180,000 are right.

**sphere.** On fine spheres `cell_at(center(c))` gives another cell: 1 % of the cells at frequency 200, 16 % at 256, 99 % at 1024. The nearest center was found by products of rounded points, and near the maximum they are equal for many cells. It compares distances now. `walk` on an empty planet didn't arrive for 5 % of the pairs at frequency 16, for nearly all from 200 on. Now it goes by the middle of the arc in short parts, and only exactly opposite cells have no arc.

**Memory.** Some calls that a game makes again and again left their garbage behind. Peak memory with `fledge run`:

| program | main | here |
|---|---|---|
| `mesh.refresh`, one tile of 12 by 12 changes, 10,000 times | 430 MB | 26 MB |
| `sphere.refresh`, frequency 16, one cost changes, 2,000 times | 45 MB | 25 MB |
| `volume_regions.path`, empty space of 64³, 3,000 searches | 391 MB | 25 MB |
| `volume_regions.path`, 32³, one cell changes before each of 1,000 searches | 87 MB | 31 MB |

In `mesh` a helper filled a list it was given and now returns one. `sphere.refresh` keeps its grids and only adds new links, and makes them anew when the planet got another grid. `volume_regions` made every empty brick anew for each search. It keeps up to 4096 of them now and forgets only those next to a change. The rest of the last row is the known limit of 1.0 about a map in a field.

**One comment** in `ground`: the area -1 of a triangle says "nobody walks there". But a step of -1 that is not over `climb` on a floor is walked on, so a thin lava plane just over the floor is open. That is the rule for curbs and looks intended, so I only changed the comment. A box closes such a place.

`tests/rounds/refresh.fdg` guards the memory: 16 MB after 2,000 and after 8,000 rounds with `--release`, on main 717 MB and 2,987 MB. For that `rounds.sh` can put the files of a package beside a program.

There are new tests for each of the errors. They fail on main and pass in `run`, `--interpret` and `--release`.

Cheers
