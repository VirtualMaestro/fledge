# u.path[0].x = step(u) loses the store when step changes that value

branch: fix-store-in-value

Hi Alex,

spec/values.md says that the right side of a store may change things: `m[k] = e` looks for the key after `e` ran, `a[i] = e` checks the index after it, and `a[i] += e` keeps what was there before. For a field of a value struct or a part of a vector the modes did different things:

```
value struct Cell {
	hp: int
	kind: int
}

fn hit(w: World) -> int {
	w.cells["a"] = Cell { hp: 5, kind: 2 }   // or remove(w.cells, "a")
	return 1
}

w.cells["a"].hp = hit(w)
```

| | run | --interpret | --release |
|---|---|---|---|
| hit puts another value there | store lost | store lost | right |
| hit removes the key | store lost, no error | the same | writes to address 0 (FDG1033) |
| the same with `w.list[0].hp`, another value | right | store lost | right |
| the same with `w.list[0].hp`, item removed | written behind the end of the array, no error | store lost | written behind the end of the array, no error |

Vectors do the same: `u.path[0].x = step(u)`, `u.at.xy += turn(u)`.

And two of the interpreter alone:

- `w.time += tick(w)` with an f64 field that tick changes too: 1.25 instead of 0.75. The VM has one instruction that adds to the field and read the old value too late. The same for `xs[i] += f()` with [f64].
- `u.at+vec3(step(u))`: step changes u.at, and the sum already took the new one, because a vector is a pointer there.

Now all modes do what the spec says for `a[i] = e` and `m[k] = e`: the array or map and the index or key are read first, then the right side runs, then the place is found again. If the item or key is gone, that is FDG1001 or FDG1011. I added this to spec/values.md.

The second look costs one check of the index or one lookup, and only where the right side calls something that may change the program's data. A small pass at the end of `prepare` (`values::changes`) finds that out for each function, so `ps[i].x += drag(ps[i].x)*dt` and `u.at += u.speed*dt` stay as they were, in the VM too.

tests/ok/store_twice.fdg has nine tests, tests/store_gone.sh the errors in five modes. I found these with random programs whose operands write into what the other operands read; 1,500 of them now give the same in run, the VM, the tree interpreter and --release.

`m[i][j] = f(w)` and `m[i].y = f(w)` need the same second look, so I merged #131 (lanes of a matrix) in here: both change the same lines, and a merge by hand could lose it without an error. The last test in store_twice.fdg checks those. The commit of my pull request for vectors in the interpreter (#150) is in here as well.

With claude/last-1229 only one line of tests/parts is in conflict: `store_gone.sh` belongs to the part `language`.

Cheers
