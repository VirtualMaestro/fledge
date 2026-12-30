# A text that grows in a field keeps every old copy above 4 KB

branch: fix-long-texts
base: main

Hi Alex,

```
struct Out { text: str }

fn emit(o: Out, s: str) { o.text += s }

fn main() {
	let o = Out { text: "" }
	for i in 0..80000 { emit(o, "x") }
	print(len(o.text))
}
```

This text of 80 KB takes 3.1 GB, and with 200,000 rounds the system kills the program. Agents write code generators, logs and reports this way, so I think it is worth more than the note under "Limits" in spec/memory.md. The same happens with `o.parts[i] += s`, `m[k] += s`, and with `o.text = base+str(i)` once the text is longer than 4 KB. The plain loop `for i in 0..n { o.text += "x" }` is fine on main, but only until the program has a global variable, a callback, parallel code or an export.

Now a loop that frees what it replaces does so with texts of any length. A text over 4 KB that such a loop stores gets a block of its own and is freed at the start of the next round. `+=` on a text in a field, an item or an entry counts as storing a new text, in the loop and in a function that it calls.

Peak memory, `build --release`:

| program | main | here |
|---|---|---|
| `emit(o, "x")`, 80,000 times | 3,056 MB | 5 MB |
| `o.text += ..` in a loop, 30,000 times | 427 MB | 5 MB |
| `o.parts[i%2] += ..`, 30,000 times | 205 MB | 7 MB |
| `m["log"] += ..` in a function, 30,000 times | 433 MB | 5 MB |
| `o.text = base+str(i)`, 100 KB, 3,000 times | 288 MB | 2.5 MB |
| `tests/memory/field_append.fdg` with one global variable | 527 MB | 3 MB |

What stays: each `+=` there still copies the text, so the time grows with the square of the length. Functions that call themselves and `run --interpret` keep the old copies. spec/memory.md says so now.

It changes what the runtime frees, so take it after 1.0 if you prefer. It contains the commit of #NUMBER_OF_LOOP_ERRORS, because a loop that ends with an error would lose more memory without it; please take that one first.

Tests: `tests/memory/long_texts.fdg`, with sizes around 4 KB and 64 KB. About 1,000 random programs that keep, share, grow and replace texts of 1 byte to 200 KB gave the same in all modes, also under AddressSanitizer.

Cheers
