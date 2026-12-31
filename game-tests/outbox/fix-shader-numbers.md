# Shaders: what is left of the numbers from 2^31 on

branch: fix-shader-numbers
base: main

Hi Alex,

what you took of #196 and #197 into #214 makes the forms work again that #205 broke. This is the rest: what still differs between CPU and GPU there, without an error. The case that matters is a hash of an int:

```
fn hash(x: int) -> u32 {
	var h = x*0x9E3779B9
	h ^= h>>15            // CPU: the shift of a long, with all its bits
	h *= 0x85EBCA6B
	return h
}
...
out[i] = u^(xs[i]*PRIME>>15)
```

Before #205 the first was refused, and the second stopped with an error on the CPU. Now both run, and the CPU gives other numbers than the GPU: `hash(7)` and `hash(-7)` are both different. A generator of such hashes finds hundreds of these on main, and none with this.

**The rule now.** In GPU code a number from 2^31 to 2^32 is a u32, also next to an int, and then the whole step is one of u32, on the CPU too. A larger number is a long. Where the value of the number counts, it is exact:
- alone, compared with an int: `k<3000000000`;
- in ints and numbers that go into a long: `sums[i] = k*3000000000+1`;
- in a `let` of its own: `let far = PART*2` is a long. With an int in it, `let h = BASIS*PRIME^k`, it is a u32, as the step of a hash that it nearly always is; for the exact value write `let h: long = PART*2+k`;
- a sum with a number beyond 32 bits in `float(..)`, `int(..)` or next to an int in a comparison: `float(k+PART*2)`;
- numbers alone: `NONE>5`, `PART*1000`, and constants made of others, `const TWICE = PART*2`.

If a u32 like that goes into a long after a step where the two would differ (`k*PRIME>>1`), it is an error that says what to write, and not a cut number.

A constant that is computed is a number like any other now: with `const N = 8*8` a `min(u, N)` works, and so does it with `const N = 64`, which was refused before. The other side of it: next to a real u32 it is a u32. `u-N` that goes into a long wraps below 0, as `u-64` always did, and on main it gave a negative number when N was `8*8`. An int part without such a constant stays one of ints, also next to a long: with `const C = 3*5`, `q+C-(k<<30)` is `(q+C)-(k<<30)` and shifts an int, as `q+15-(k<<30)` does on main; `q+(C-(k<<30))` is exact. The same for a constant that is only the amount of a shift, `q+(k<<S)`. A sum of ints and constants that goes into a long is exact, with every operator in it: `sums[i] = (k<<30)|C`.

This also gives messages in place of internal errors: a range beyond 32 bits, an atomic with such a number, an array of longs.

There are two sentences on it in spec/shaders.md.

**Tests.** `tests/shaders/large.fdg` and `far.fdg` have these forms now, and CPU and Vulkan give the same. The shaders of all other samples stay as they are, but for `numbers`, where comparisons and a shift of constants are written as their values now, and `widens`, where the text differs and the values do not.

Cheers
