# Shaders: numbers from 2^31 on in constants and variables, on main refused or cut

branch: fix-shader-long
base: main

The part of this branch that you merged with #205 has faults of mine, and they are on main now. This repairs them. Three kinds:

1. **Refused**, and right before: a constant or variable from 2^31 on next to a u32.
```
const NONE = 4294967295
...
if ids[i]==NONE { ... }          // FDG0006
h = h%PRIME                      // const PRIME = 3000000019
let z = 3000000000
out[i] = us[i]^z
```
2. **Wrong constant**: with `fn size(big: bool) -> int` of the program, `out[i] = size(false)-1` becomes 4294967295 in WGSL, SPIR-V and HLSL. The compiler took any call with `true` or `false` for a conversion such as `u32(true)`.
3. **Cut without an error**: `xs[i]<LIMIT` with `const LIMIT = 9000000000`, and `float(9000000000)`, keep the low 32 bits in WGSL, SPIR-V and HLSL. The CPU has the whole number.

**Repair.** The number has its type from the start, whatever holds it: from 2^31 on it is a u32, beyond 32 bits a long. So everything made of it follows the rules that u32 and long have already, and the special cases for literals go away. This also takes forms that were always refused, such as `max(w, 3000000000)`, `uvec2(NONE, w)` and `out[i] = NONE`.

One rule to know: compared with an int, its value counts. `k<3000000000` compares longs, so WGSL refuses it. Before, the GPU said no for a negative `k` and the CPU yes. `min(k, 3000000000)` does the same now. `k*2654435761` is a u32, as in a hash. There is one sentence on this in spec/shaders.md.

**Tests.** `tests/shaders/large.fdg` and `far.fdg` run on the CPU and on Vulkan and give the same. The shaders of all other samples are the same as on main, but for one cast in `widens`. In 6,400 random expressions with such numbers the CPU and lavapipe agree. On main about 30 of 1,600 differ, and as many are refused.

Sorry for the extra round.

Cheers
