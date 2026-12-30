# Small things from testing: messages, docs and two limits

Hi Alex,

None of these is urgent, and each was checked on 92bc0452. Take what you like, the rest can wait for 1.1. I can send a pull request for any of them, just say which.

**Contracts**

- `fn set_lo(r: R, v: int) { r.lo = v }`: the call `set_lo(o.r, 54)` checks the invariant of `o`, but `set_lo(w.o.r, 54)` does not check the one of `w.o`. spec/contracts.md names "a complex receiver" as a limit. A plain chain of fields does not look complex, so either the check or an example in the docs would help.

**Messages and formatting**

- `json.parse("[1e400]")` says "`1e400` is not a number". It is one, only too large for an f64.
- `fledge fmt` leaves `ensures<TAB>x>0` as it is, though tabs are blanks elsewhere: the clause is neither indented nor its tab replaced.

**Docs**

- csv: `csv.parse` takes a text with a zero byte, `csv.open` of the same file gives "csv: zero byte in the file". The page does not name the difference.
- fixed: `parse32` "gives the value nearest to a text", but digits after the 28th of the fraction do not count, so a text just above a tie can go to the lower neighbour. It also takes `+1`, `1.` and `.5`.
- regex: a repeat of an assertion (`$?`, `^*`) is an error here, while RE2 and Rust allow it.
- audio: `audio.read` of an 8-bit WAV gives `v/127.5-1`, so its silence (128) is 0.004 and not 0.
- packages/grid: the comment of `watershed` promises the lowest pass, then the fewest steps. Heights `1 1 1 / 2 1 2` with seeds at cell 2 (label 1) and cell 5 (label 2): cell 3 has pass 2 from both, 2 steps from label 2 and 3 from label 1, but gets label 1. The result is fine, since the parts stay connected. The comment should say that a cell takes the label of a neighbour.
- packages/atlas: with `pow2` and a `least_page` that is no power of two, pages get sides such as 30 and 60.

**Limits**

- packages/navigation: a way of `regions` "may be a little dearer". With one cost that is 3 to 5 % on average. With random costs from 1 to 9 I measured 29 % on average and 72 % at most, because a door is chosen without a look at the costs. One more door at the cheapest place to cross brought the average down to 18 %.
- Linked structures: one `@export` anywhere in the program switches this off for all types (`plan` in src/linear.rs). A loop with `w.top = Node { id: i, next: w.top }` that stays at 16 MB takes 142 MB after 4 million rounds, although no exported function leads to a `Node`. The list of reasons in spec/memory.md does not name exports. Perhaps only the types that an exported function takes or gives need to be left out, as for globals?
- Compile time: a function with 1,000 pairs such as `let a7 = array(2, i)`, `w.cur = Room { size: 1, tiles: a7 }` in a loop takes 3.4 s in `build`, with 2,000 pairs 27 s. `only_used` in src/own.rs walks the whole function again for each variable. Only generated code will meet this.

Thanks
