# trim(csv) changes csv when the program reads len(csv) later

branch: fix-last-text
base: main

Hi Alex,

```
fn main() {
	var csv = ""
	for i in 0..2000 { csv += "  ab  " }
	let t = trim(csv)
	print(len(t))    // 11996
	print(len(csv))  // run and --release: 11996, --interpret: 12000
}
```

`last_texts` in `src/joins.rs` lets `trim`, `upper`, `lower` and `replace` work in the buffer of the text when that call is its last use. But `len(csv)` was allowed everywhere, also after the call and in the same expression: `len(csv)-len(trim(csv))` gives 0. And in a loop a call was taken as the last one, though the next round reads the text again.

Now a length that may come after the call keeps the text as it is, and so does a call in a loop, in a `while` condition or in an inline function. The usual case, a text that is built, measured and then trimmed once, still works in its own buffer.

Test: `tests/ok/last_text.fdg`. On main two of its four tests fail in `run` and `--release`.

Cheers
