# A vector in the program changes the sums over a [u32]

branch: fix-u32-range
base: main

Hi Alex,

```
fn main() {
	let xs: [u32] = [4000000000]
	for x in xs { print(x*2) }  // 8000000000
}
```

Add `let v = vec2(1.0)` anywhere in this program and it prints 3705032704. The lowering of the shader types then takes `x` for a u32 of GPU code, also in `map(xs, x => x*2)`, while `xs[0]*2` and fields stay longs.

It goes wrong the other way too: a u32 on the CPU should be a long below 2^32 (spec/shaders.md), but

```
struct P { n: u32 }

fn add(u: u32, p: P) -> u32 { return u+p.n }
```

gives 4500000000 for 500000000 and 4000000000. The same `add` gives 205032704 as soon as a shader calls it. A `var u: u32` could hold 8500000000, or -5 from an int, and then `u/2` differs from the GPU. `u32(p.n+1)` was refused.

Now what goes into a variable, a parameter or a result of type u32 is kept below 2^32, and the items of a loop over a `[u32]` are longs in arithmetic, as they are without vectors. `u32(x)` takes any long in CPU code. The shader output for all targets stays the same.

One thing stays as it is: `c ? a : b` of two u32 variables is a plain long on the CPU, so `(c ? a : b)*b` does not wrap. GPU code refuses the ternary, so there is no difference between the two.

Test: `tests/ok/u32_range.fdg`; both of its tests fail on main. I also added a vec2 to each file of `tests/ok` and to 1,000 random programs with numbers of all sizes: the output stays the same (on main 10 of 150 such programs change).

Cheers
