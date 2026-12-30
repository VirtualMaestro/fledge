# Shaders: `1<<31`, `u32(-1)`, `-u` and an int in a `long` give an internal error, and SPIR-V converts large u32 values wrong

branch: fix-shader-long
base: main

Hi Alex,
`check` accepts these and MSL is right, but WGSL, SPIR-V, HLSL and GLSL fail with "internal error: the WGSL written is wrong":

- `let flag = 1<<31`, `let all: u32 = -1`, `us[0] = us[1] & -8`;
- a shift by a constant outside of 0..31, `k<<40`. The spec says that only the low 5 bits count, but WGSL refuses such a constant;
- `-u` of a `u32` or a `uvec`, which WGSL does not have;
- an int or a u32 where a long goes: `let x: long = k`, `f(k)`, `S { n: k }`, `sums[i] += k` (HLSL and SPIR-V). The compiler wrote `u32(k)` there. MSL had `long x = uint(k)`, which is **wrong without any error** for a negative `k`: -3 became 4294967293;
- `S { a: k, b: 1 }.a`: a struct that no variable, parameter or buffer holds was never declared, in any target, so MSL too;
- `q >>= 3` of a `u64` (HLSL and SPIR-V);
- `u32(long(7))`, `float(long(7))` and `uvec2(long(7), u)` with a constant: naga converts no literal of 64 bits;
- `select` of two longs or `u64`s was an unknown function.

Now a constant that wraps is computed by the compiler, a constant shift takes the low bits, `-u` is `u32() - u`, and widening to a long gives a long.

**Wrong numbers in SPIR-V.** `long(u)` of a u32 from 2^31 on was negative, and `u64(k)` of a negative int was too large by the upper half (4294967289 for -7). This comes from naga: it picks the sign extension by the target type and not by the source. The conversion goes through the 64-bit type of the same sign now, `i64(u64(u))`.

**Constants without 32 bits.** `(abs(1)<<31)>>1` was 1073741824 on the GPU and -1073741824 on the CPU and in Metal. To WGSL `abs(1)` is a number without a type, and naga computes those in 64 bits. The same for `min`, `max`, `clamp`, `sign` and `select` of constants. The compiler computes them itself now when they wrap.

**On the CPU** two things were different from the GPU. `x<<65` of a long gave 0, because a long is an i128 there and uses 7 bits of the amount. The same for a u32, which used 6 bits. And `-` of a `uvec2` stopped the program with "does not fit in u32".

Then I compared random compute shaders on the CPU and on lavapipe, and a few more came out:

- `k<<u` with an int `k` and a `u` of 2^31 or more stopped with "does not fit in int";
- `-x` of the smallest long stopped with "does not fit in long";
- in `let a: long = (k<<33)*(k<<33)` only the end was cut to 64 bits, or the program stopped. Each step wraps now;
- `let a: long = k<<n` with an `n` of 64 or more stopped, or gave 0 inside a longer expression. It takes the low 6 bits now.

**Numbers without a type.** A few of these were wrong without any error in MSL:

- `k<9000000000` with an int `k` became `uint(k) < 9000000000u`, and `max(9000000000+k, q)` with a long `q` became `9000000000L + uint(k)`. In GPU code a number that does not fit into 32 bits is a long now, and the int next to it becomes one with its sign;
- `-100>>u` with a u32 amount became `-100u >> u`, so the sign was lost. It is the shift of an int now, as `k>>u` is;
- `-100/u` divided -100 on the CPU and 4294967196 on the GPU. It has the bits of a u32 in both now;
- `q>>u` of a long with a u32 amount had the type u32: `(q>>u)+q` and `long(q<<u)` did not compile;
- `max(q, (-4611686018427387904)<<49)`: the CPU did not wrap the constant;
- `uvec2(u, -1)` stopped the CPU with "does not fit in u32", and `uvec2(u, ~40)` was an internal error;
- `abs` of the smallest long stopped the CPU. It gives itself now, as spec/numbers.md says.

`1<<u` with a u32 amount stays a u32, as it is on main, so `mask&(1<<u)` needs no conversion.

**Shifts by a variable.** SPIR-V and GLSL leave the result open when the amount is as large as the type or larger, and naga writes the amount as it is. SPEC.md promises the low bits, so these two targets get `n & 31` (or 63) now, unless the code says it already (`x<<(n&15)`). WGSL, HLSL and MSL define it themselves and stay as they were.

**Infinity.** `1.0/0.0`, `sqrt(-1.0)` or `k/ZERO` with a constant have no value in WGSL, so they stay an error. But it is FDG0023 now and shows the line, not an internal error with the whole WGSL. MSL takes them as before.

The branch contains the commit of my pull request "`u+(k>>1)` with a negative `k`", so the order in which you take them does not matter.

The WGSL, MSL and HLSL written for all samples in `tests/shaders` and `examples` is the same as on main, except for two conversions in `wide`. In GLSL two samples got the mask of a shift.

**Tests.** Three new samples, `wraps`, `widens` and `numbers`, run on the CPU and the GPU and must agree (624 values). I ran them on lavapipe. Errors are in `tests/shaders.sh`. Then 20,000 new random shaders, with large and negative numbers and with int next to u32: no difference between the CPU (`run`, `--interpret`) and lavapipe but for `v.yx = v`, which #192 repairs.

Cheers
