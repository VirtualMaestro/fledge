# Writes through an index into a vector or matrix: lost on the CPU, refused by FXC

branch: fix-lane-writes

Hi Alex,

I went through all the ways to write a part of a matrix with an index that is not a literal. Four things were wrong.

**A lane of a column, on the CPU.**

```
var m = mat4(1.0)
m[i].y = 7.0
m[i].yz = vec2(3.0, 4.0)
m[i][j] = 5.0
```

`fledge run` stopped with "entered unreachable code: not a place". `run --interpret` and `build --release` compiled it, and the write was lost: it went into a copy of the column. The same in arrays and structs of matrices (`bones[2][i].y = x`). `m[1].y = 7.0` was right. Such a write is now a call of `shader_put_lane_matN(m, column, lane, value)`, beside `shader_put_matN`.

**A whole column in a function that writes to an array.** `m[i] = vec2(xs[0])` stopped `run` and `build` with "1 stores of `go` were compiled without the arena that src/own.rs planned for them".

**Direct3D 11.** FXC has no write to `v[i]` or `m[i]`: error X3500, and X3511 when it is in a loop. So every shader with one failed to compile with `--target hlsl50`. Now each lane that can be meant takes the value or keeps its own.

**Direct3D 9.** `m[i][j]`, read or written, was "internal error: a place without a type" with `--target hlsl30`.

Tests: `tests/ok/matrix_lanes.fdg` for the CPU, `tests/shaders/lanes.fdg` for the GPU, `tests/shaders/oldlanes.fdg` for shader model 3.0. Besides those I made a table of 114 such writes (vectors of int, u32 and float, mat2 to mat4, in variables, arrays and loops, with `=`, `+=` and `*=`), and compared CPU and GPU: Metal, SPIR-V, GLSL, WGSL and HLSL through DXC and FXC all agree.

Cheers
