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

Now a loop that frees what it replaces does so with texts of any length. A text over 4 KB that such a loop stores gets a block of its own and is freed at the start of the next round. `+=` on a text in a field, an item or an entry counts as storing a new text, in the loop and in a function that it calls. The same for long keys that `remove` takes out of a map, and for the old text of a variable (`last = base+str(i)`) in such a loop.

Peak memory, `build --release`:

| program | main | here |
|---|---|---|
| `emit(o, "x")`, 80,000 times | 3,056 MB | 5 MB |
| `o.text += ..` in a loop, 30,000 times | 427 MB | 5 MB |
| `o.parts[i%2] += ..`, 30,000 times | 205 MB | 7 MB |
| `m["log"] += ..` in a function, 30,000 times | 433 MB | 5 MB |
| `o.text = base+str(i)`, 100 KB, 3,000 times | 288 MB | 2.5 MB |
| `tests/memory/field_append.fdg` with one global variable | 527 MB | 3 MB |
| `tests/memory/long_texts_call.fdg`, first part: a function replaces texts of 20 KB in a loop, and is called 400 times | 941 MB | 4 MB |

What stays: when a function that is called in a loop replaces small structs with long texts in its own loop, the texts of a whole call can wait for the next round of the caller. A loop that keeps many texts of 4 to 64 KB and also replaces large arrays is slower than before, since each of these texts now has a record. And each `+=` there still copies the text, so the time grows with the square of the length. Functions that call themselves and `run --interpret` keep the old copies. spec/memory.md says so now.

For functions that are called in a loop: a text that the function's own loop made is freed at the next round of that loop. A text from before the call may still be held by the caller, so it waits for the caller's next round. The same record is used again for the next text, so its address does not tell the age of the text. So a loop with the leave of its caller has a number, and the table of long texts keeps it.

Tests: `tests/ok/long_text_variable.fdg` for long texts of variables that are stored, `tests/memory/long_texts.fdg`, with sizes around 4 KB and 64 KB, and `tests/memory/long_texts_call.fdg` for such functions. `tests/memory.sh --short` passes, with AddressSanitizer. About 1,000 random programs (400 of them after the last change of the code) that keep, share, grow and replace texts of 1 byte to 200 KB gave the same in all modes, also under AddressSanitizer.

Cheers
