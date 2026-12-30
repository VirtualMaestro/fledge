# WebGL2: `count_ones`, `reverse_bits` and `count_trailing_zeros` do not compile, `count_leading_zeros` is wrong for large numbers

branch: fix-webgl-bits
base: main

Hi Alex,
GLSL ES 3.00 has no functions for bits, but naga does not mind. With `--target webgl2` or `glsl`, a vertex or fragment shader with

- `count_ones`, `reverse_bits` or `count_trailing_zeros` gets `bitCount`, `bitfieldReverse` or `findLSB`. The compiler says `ok`, and the browser refuses the text: "'bitCount' : no matching overloaded function found";
- `count_leading_zeros` gets `uint(31.0 - floor(log2(float(u) + 0.5)))`. That compiles, but a float has 24 bits, so the number is **wrong without any error** for some values from 2^24 on.

I drew it with WebGL2 in Chromium: 373 of 4096 values were not those of the CPU.

Now the compiler writes its own small functions into a 3.00 text that needs them (`fledge_bitCount` and so on). `count_leading_zeros` goes through `findMSB`, which is exact. A 3.10 text uses the functions of the language as before. MSL, WGSL, SPIR-V and HLSL do not change, and neither does the GLSL of the other samples, except for `count_leading_zeros` in `bits` and `funcs`.

The new sample `tests/shaders/bitfrag.fdg` draws with all of them. CPU and WebGL2 agree on all 4096 values. In `tests/shaders.sh` glslang checks its text, and it is drawn where there is a browser.

Cheers
