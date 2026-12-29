# Direct3D 11: FXC loses a return from a loop in a loop

branch: fix-fxc-returns

Hi Alex,

this one is a bug of FXC, but the shader gives wrong numbers without any message, so I think Fledge should step around it:

```
fn first(k: int) -> int {
	for a in 1..3 {
		for b in 2..5 {
			if b>3 {
				return a*10+b+k
			}
		}
	}
	return 0
}
```

With `--target hlsl50` it gives 0. FXC sees that the inner loop returns in one of its first rounds, unrolls it (warning X3557), and forgets that it returned: the function goes on after both loops. `/Od` and `/Gfp` do not help. `[loop]` helps in some cases only. With `--target hlsl30` it is wrong too.

For these two targets a `return` that stands in two or more loops now sets a flag and does `break`, and the code after the loop looks at the flag. A `return` in only one loop stays as it was, FXC has it right. Shaders without such a `return` get the same text as before.

How often it happens: I made random functions with loops, `return`, `break` and `continue`, compiled them with the real FXC and ran its assembly. On main about 70 of 1,000 gave a wrong number, now none of 12,500. If the loops are such that they can always go round, it is about 10 of 1,000.

`tests/shaders/returns.fdg` has the shapes, it fails on main in the FXC job.

DXC is fine with all of them.

Cheers
