Small things, to be sent together later:

- `grid.watershed`: the comment says each cell takes the label of the seed with the lowest pass, then the fewest steps. Where a later
  cell is higher, the way with the fewest steps may belong to another seed than that of the neighbour: 3 x 2, heights 1 1 1 / 2 1 2,
  seeds at cell 2 (label 1) and 5 (label 2): cell 3 has pass 2 from both and 2 steps from label 2, 3 from label 1, but gets 1. The
  result is the better one, since the parts stay connected; the comment should say that a cell takes the label of a neighbour.
- `atlas`: with `pow2: 1` and a `least_page` that is no power of two, rectangles get sides such as 30, 60.
- `navigation/regions`: "a little dearer" holds for grids of one cost (3 to 5 % on average, 14 % at most). With costs from 1 to 9 it was
  29 % on average and 72 % at most, on patches of two costs 20 % and 62 %: a door is chosen without a look at the costs. One more door at
  the cheapest place to cross brought the averages down to 18 % and 12 %.

- FXC, ps_3_0: a loop in a loop where every round overwrites what the one before made (`for i in 0..3 { for j in 1..3 { x = u.m[j] } }`) can end with the value of a round before the last. 1 of 6,000 random shaders, no program has a reason to do that. Not repaired.

- Compile time: a function whose loop has 3,000 times `let a1 = array(2, i)`, `w.cur = Room { size: 1, tiles: a1 }` takes 47 s in `build` (0.6 s when the store does not qualify for `born`). `only_used` in src/own.rs walks the whole function for each variable. With 300 it is 0.5 s.
- `csv`: `csv.parse` takes a text with a zero byte, `csv.open` of the same file says `csv: zero byte in the file`. `spec/modules/csv.md` does
  not name the difference. Otherwise 800 rounds of random texts gave the same in both, and as Python.
- `json.read` and `json.parse` call `1e400` "not a number"; it is one, only too large for an f64.
- `fixed.parse32`: `spec/modules/fixed.md` says "the value nearest to a text", but digits after the 28th of the fraction do not count (a
  comment in the source says so), so a text just above a tie can go to the lower neighbour. It also takes `+1`, `1.` and `.5`.
- `regex`: a repeat of an assertion (`$?`, `^*`) is an error here and allowed in RE2 and Rust; the spec does not say so.
- `audio.read` of an 8-bit WAV gives `v/127.5-1` (miniaudio), so its silence (128) is 0.004 and not 0.
- Contracts: `set_lo(w.o.r, 54)` does not check the invariant of `w.o` (`set_lo(o.r, 54)` and `w.o.r.lo = 54` do). spec/contracts.md
  names "a complex receiver" as a limit, but a plain chain of fields does not look complex.
- `fledge fmt` does not indent a clause that is followed by a tab (`ensures<TAB>x>0`), though "tabs are blanks everywhere".

- u32: `u+k` of two u32 variables wraps (as on the GPU), `u+p.n` with a u32 field n gives a long that does not (SPEC.md: reading a
  u32 field gives a long). A function `fn f(u: u32, p: P) -> u32 { return u+p.n }` can so give 4500000000 on the CPU. Worth a sentence in
  spec/shaders.md, or a wrap at the return.

- A function of a program that is itself called `shader_assign_...`, `shader_set_...` or `shader_put_...` and takes a vector first is taken for one of the
  prelude: `fn shader_assign_all(v: vec3, w: vec3) -> f32` panics in clif.rs ("value") and gives C that does not compile. A module `shader.fdg` with
  `set_color` is fine. The prelude functions have an empty span, or the checker could refuse the names.
