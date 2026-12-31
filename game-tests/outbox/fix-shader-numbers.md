# Shaders: what is left of the numbers from 2^31 on

branch: fix-shader-numbers
base: main

Hi Alex,

what you took of #196 and #197 into #214 makes the forms work again that #205 broke. This is the rest: what still differs between CPU and GPU there, without an error. The case that matters is a hash of an int:

```
fn hash(x: int) -> u32 {
	var h = x*0x9E3779B9
	h ^= h>>15            // CPU: the shift of a negative long
	h *= 0x85EBCA6B
	return h
}
...
out[i] = u^(xs[i]*PRIME>>15)
```

Before #205 both were refused. Now they compile, and for a negative `x` the CPU gives other numbers than the GPU. A generator of such hashes finds hundreds of these on main, and none with this.

**The rule now.** In GPU code a number from 2^31 to 2^32 is a u32, also next to an int, and then the whole step is one of u32, on the CPU too. A larger number is a long. Where the value of the number counts, it is exact:
- compared with an int: `k<3000000000`;
- in ints and numbers that go into a long: `sums[i] = k*3000000000+1`;
- in a `let` of its own: `let far = PART*2` is a long;
- numbers alone: `NONE>5`, `PART*1000`, and constants made of others, `const TWICE = PART*2`.

If a u32 like that goes into a long after a step where the two would differ (`k*PRIME>>1`), it is an error that says what to write, and not a cut number.

`min(u, N)` with `const N = 64` works too: the constant is a u32 there, as the number is.

This also gives messages in place of internal errors: a range beyond 32 bits, an atomic with such a number, an array of longs.

There are two sentences on it in spec/shaders.md.

**Tests.** `tests/shaders/large.fdg` and `far.fdg` have these forms now, and CPU and Vulkan give the same. The shaders of all other samples stay as they are, but for `numbers`, where comparisons of two constants are `true` now.

Cheers
