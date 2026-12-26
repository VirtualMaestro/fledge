# tests: gaps in the tests of the memory plan
branch: tests-callee-uses

Hi Alex,
these are only tests, no change to the compiler.

I ran mutation testing on the part of `src/own.rs` that decides what may be freed (`dyn_ok`, `kdrops`, `fresh_fn`, `born_top`, `only_used`): change one condition at a time, and see whether a test notices (on main with my open fixes merged). 67 of the changes went unnoticed. Most of them only cost memory or change nothing, but 16 make programs wrong: 13 give wrong output, a crash or a read of wrong memory, and 3 make the compiler panic on a valid program. So a small slip in a later change there could get through.

The new files catch all 16:
- `keep_callee_uses.fdg`: a function stores a new value under a name, and the value also goes somewhere else.
- `keep_callee_kinds.fdg`: functions that store and take out numbers, `i128`, value structs, structs and maps.
- `keep_fn_older.fdg`: function values whose result is older data.

Two of the 16 (the `== 0` checks on the shape in `kdrops`) don't change the output. Only ASan sees them, so it takes `tests/memory.sh` to catch those.

All tests pass on main in `run`, `build --release` and `run --interpret`.

Cheers
