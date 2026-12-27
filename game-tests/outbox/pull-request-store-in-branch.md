# own: a value that a branch of the round makes and stores is made in its place
branch: fix-store-in-branch

Hi Alex,
a loop that builds a list anew only in some rounds frees nothing at all:

```
struct Unit { n: int, path: [int] }
struct Game { units: [Unit], tick: int }

fn main() {
	let g = Game { units: [], tick: 0 }
	for i in 0..300000 {
		if i%10==0 {
			let units: [Unit] = []
			for k in 0..5 { push(units, Unit { n: k, path: [i, k] }) }
			g.units = units
		}
		let near = [i, i+1, i+2]
		let far = [near, [i]]
		g.tick += len(near)+len(far)
	}
	print(str(len(g.units))+" "+str(g.tick))
}
```

On main this takes 38 MB in both native modes, and more with more rounds. Without the `if`, with the same list made in every round, it is 2 MB.

`Walk::born` makes a variable like `units` directly in the older arena, but only when its `let` and the store stand in the body of the loop itself. In a branch the variable counts as a young array, so the whole loop is left as it was.

What the planner needs is that the `let` comes first and the store later in the same list of statements. That holds just as well in a branch of an `if` or `match`. So `born` now looks for the block that the `let` stands in (`block_of`) and asks for the order there. Loops in the round and parallel parts are not searched, and every other condition stays: one store, no other name, only the uses of `only_used`.

A `let` in front of the `if` with the store inside of it is left as it was: the round that skips the branch would leave its array behind.

One sentence in spec/memory.md says "in the same block" now instead of "in the same loop body". tests/memory/store_in_branch.fdg has the branches of an `if`, `else if` and `else`. tests/ok/store_in_branch.fdg checks the values, also in arms of a `match`, with `continue` and `break` before the store, and with a value that two places get.

Cheers
