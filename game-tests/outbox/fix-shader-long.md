# Shaders: `1<<31`, `u32(-1)`, `-u` and an int in a `long` give an internal error, and SPIR-V converts large u32 values wrong

branch: fix-shader-long
base: main

Hi Alex,
`check` accepts these and MSL is right, but WGSL, SPIR-V, HLSL and GLSL fail with "internal error: the WGSL written is wrong":

- `let flag = 1<<31`, `let all: u32 = -1`, `us[0] = us[1] & -8`;
- a shift by a constant outside of 0..31, `k<<40`. The spec says that only the low 5 bits count, but WGSL refuses such a constant;
- `-u` of a `u32` or a `uvec`, which WGSL does not have;
- an int or a u32 where a long goes: `let x: long = k`, `f(k)`, `S { n: k }`, `sums[i] += k` (HLSL and SPIR-V). The compiler wrote `u32(k)` there. MSL had `long x = uint(k)`, which is **wrong without any error** for a negative `k`: -3 became 4294967293.

Now a constant that wraps is computed by the compiler, a constant shift takes the low bits, `-u` is `u32() - u`, and widening to a long gives a long.

**Wrong numbers in SPIR-V.** `long(u)` of a u32 from 2^31 on was negative, and `u64(k)` of a negative int was too large by the upper half (4294967289 for -7). This comes from naga: it picks the sign extension by the target type and not by the source. The conversion goes through the 64-bit type of the same sign now, `i64(u64(u))`.

**On the CPU** two things were different from the GPU. `x<<65` of a long gave 0, because a long is an i128 there and uses 7 bits of the amount. The same for a u32, which used 6 bits. And `-` of a `uvec2` stopped the program with "does not fit in u32".

**Infinity.** `1.0/0.0`, `sqrt(-1.0)` or `k/ZERO` with a constant have no value in WGSL, so they stay an error. But it is FDG0023 now and shows the line, not an internal error with the whole WGSL. MSL takes them as before.

The code written for all samples in `tests/shaders` is the same as on main, except for two conversions in `wide`.

**Tests.** Two new samples, `wraps` and `widens`, run on the CPU and the GPU and must agree (312 values). I ran them on lavapipe. Errors are in `tests/shaders.sh`.

Cheers
