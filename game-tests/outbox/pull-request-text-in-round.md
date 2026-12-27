# own: a round that only builds a text with += also frees it
branch: fix-text-in-round

Hi Alex,
this loop keeps every text that it builds:

```
struct Hud { line: str }

fn main() {
	let h = Hud { line: "" }
	var n: long = 0
	for i in 0..1000000 {
		var t = "score "
		t += str(i)
		h.line = t
		n += len(h.line)
	}
	print(n)
}
```

On main this takes 42 MB with `build --release` and 58 MB with `build`, and more with more rounds. With `var t = "score "+str(i)`, or with any other temporary array in the round, it is 2 MB.

Before `own.rs` makes a keep loop, `Walk::waste` asks whether a round makes something that it does not keep. For a statement that stores nothing older it only looks at the expressions, and `str(i)` counts as free there, because the number is written right into the text. But the text `t` itself takes memory when it grows. So the loop looked as if it had nothing to free.

The fix, in `wastes`:
- `t += x` on a text of the round counts as something that the round makes.
- `h.line += x` on an older text counts too, but only when the same loop also sets a text anew: `h.line = ""`, then `h.line += ..`. A loop that only lets one text grow stays as it is.

tests/memory/text_in_round.fdg has a field, an item of an array, and a field that begins anew: 81 MB with `build --release` and 97 MB with `build` before, 2 MB now. tests/ok/text_in_round.fdg checks the values in every mode.

Cheers
