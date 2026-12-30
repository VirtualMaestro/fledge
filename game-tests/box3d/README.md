# Scenes for the package box3d

Copy these files into a copy of `packages/box3d` and build them there.

| File | What |
|---|---|
| `scene.fdg STEPS BODIES SEED GROUND JOINTS` | bodies come and go, impulses, rays; ground 0 box, 1 mesh, 2 height field; `joints` or `no`. Prints the hash of the world: it must be the same in `run`, `run --interpret`, `build --release` with gcc and clang |
| `still.fdg STEPS N WHAT` | which part of a frame grows in memory: `step`, `far`, `ball`, `add`, `jump`, `ray`, `nostep`, `events` |
| `rollback.fdg STEPS BODIES SEED GROUND JOINTS [rec]` | a game that goes back in time, saves, loads and plays its recording: every way must lead to the same world |
| `log.fdg` | a scene that prints each call, and where each body is after each step |
| `replay.c LOG` | does the same calls in the C library (revision 5d6364d7, `-ffp-contract=off`) and compares every position bit for bit |

Found: wheel joints between bodies far from each other lead to positions that are not numbers. The C library does the same at the same
step, so this is no fault of Fledge.
