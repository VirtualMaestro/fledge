# Shaders: `u+(k>>1)` with a negative `k` is a wrong number on the GPU, without any error

branch: fix-int-next-to-u32
base: main

Hi Alex,
an int next to a u32 in GPU code gives a wrong number in every target, Metal too:

```
out[0] = u+(k>>1)            // uint(k) >> 1: the sign of k is lost
out[1] = u-k/2               // uint(k) / 2u
out[2] = u+abs(k)            // u + uint(k): abs is gone
let s = Item { bits: k>>2 }  // uint(k) >> 2; on the CPU it stops: "-2 does not fit in u32"
```

With `k = -7` and `u = 0` the first one is 4294967292 on the CPU and 2147483644 on the GPU. `let m: u32 = k>>1`, `f(k>>1)` and `return k>>1` were right already.

The checker does an int expression that becomes a long in the long type, step by step, and a u32 of a shader is a long there. On the CPU that is fine, a long keeps the sign. In the shader these longs are written as `uint`, so the steps ran in a u32.

Now the whole int expression is done first and then becomes a u32: `u + uint(k >> 1)`. It is written like this only when a step depends on the sign (`>>`, `/`, `%`, `abs`, `min`, `max`, or `<<` by more than 31).

**On the CPU** the other half was missing. `k^u`, `k|u`, `k/u`, `k<u` and `k==u` used the negative `k` itself, the GPU uses its 32 bits. So `(k^u)>>1` and `(k|u)%10`, as in a hash, were different. The CPU takes the bits now, as `u32(k)` does. Two more of this kind: `v[i] = k` of a `uvec2` (`v.x = k` was right), and `for j in k..u`, which ran from -2 on the CPU and from 4294967294 on the GPU.

The WGSL, MSL and HLSL of all samples in `tests/shaders` and `examples` is the same as on main. The new sample `tests/shaders/signs.fdg` runs on the CPU and the GPU and must agree (160 values). I ran it on lavapipe.

I found it with random shaders that mix int and u32. My next pull request with more about integers in shaders contains this commit too, so they do not conflict.

Cheers
