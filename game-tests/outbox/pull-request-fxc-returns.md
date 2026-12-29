# Direct3D 11 and 9: FXC gets loops that end early wrong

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

With `--target hlsl50` it gives 0. FXC sees that the inner loop returns in one of its first rounds, unrolls it (warning X3557), and forgets that it returned: the function goes on after both loops. `/Od` and `/Gfp` do not help. `[loop]` helps in some cases only.

So with `--target hlsl50` a `return` that stands in two or more loops now sets a flag and does `break`, and the code after the loop looks at the flag. A `return` in only one loop stays as it was, FXC has it right. Shaders without such a `return` get the same text as before.

How often it happens: I made random functions with loops, `return`, `break` and `continue`, compiled them with the real FXC and ran its assembly. On main about 70 of 1,000 gave a wrong number, now none of 12,500. If the loops are such that they can always go round, it is about 10 of 1,000.

`tests/shaders/returns.fdg` has the shapes, it fails on main in the FXC job.

DXC is fine with all of them.

With `--target hlsl30` there is more. For shader model 3.0 FXC also makes one turn too few of some loops with a `break`, and sometimes it leaves a `continue` out:

```
for i in 0..8 {
	x -= min(s, one)
	if i==3 { break }        // x changes 3 times, not 4
	for j in 0..2 {}
}
```

There `break`, `continue` and each `return` in a loop are now flags in the text, and the rest of the turn stands under an `if`. A `bool` variable is written as a float 0 or 1, because FXC refuses some loops that set a bool (error X3548). The number of instructions is about the same, sometimes less, sometimes more. Shaders without these and without `bool` variables have the same text as before.

I tested this one with random fragment shaders in the same way, through ps_3_0. On main 43 of 400 with a `return` in loops were wrong, 12 of 400 with a `break`. Now none of 24,000.

`tests/shaders/oldloops.fdg` is for this part, it also runs on the real Direct3D 9 in the FXC job, and there is a line in spec/shaders.md.

Cheers
