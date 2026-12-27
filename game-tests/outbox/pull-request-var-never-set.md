# own: a `var` that is never set again is planned like a `let`
branch: fix-var-never-set

Hi Alex,
in this loop one word decides whether memory grows:

```
struct Game { units: [int], tick: int }

fn main() {
	let g = Game { units: [], tick: 0 }
	for i in 0..300000 {
		var units: [int] = []
		for k in 0..5 { push(units, i+k) }
		g.units = units
		let near = [i, i+1, i+2]
		let far = [near, [i]]
		g.tick += len(near)+len(far)
	}
	print(str(len(g.units))+" "+str(g.tick))
}
```

On main this takes 48 MB with `build` and with `build --release`, and more with more rounds. With `let units` it is 2 MB. The program never sets `units` again, so the two mean the same. `fledge check` does not say that a `let` would do, and spec/memory.md does not name the difference.

The planner in own.rs follows only a `let` to its value: as another name of older data, and as a value that can be made where the store keeps it. A `var` was left out because an assignment may give it another value.

The fix looks for that assignment. `set_later` collects the variables that a function sets after they are declared, and a `var` that is not among them goes the way of a `let`. A `var` that is set anywhere in the function, also in a branch or an inner loop, is treated as before. Numbers and structs that are copied are left out, as they change in place.

One line in spec/memory.md says so now. tests/memory/var_never_set.fdg takes 107 MB on main and 5 MB with the fix; the rest is the case of #41, and with both it is 2 MB. tests/ok/var_never_set.fdg checks a `var` that is set in a branch, in a loop and in a `match`, and two names for the same older value, in every mode.

It meets #6 in one line of own.rs, where `Walk` is made: both add a field there, and both should stay.

Cheers
