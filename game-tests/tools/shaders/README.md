# Shaders: CPU against GPU

Each tool makes shaders, runs them on the CPU with `fledge run` and on a target, and compares.

| Tool | What |
|---|---|
| `shader_fuzz.py COMPILER SEED N` | random compute shaders. `MATRIX=1`: a table of small ones, every function, operator and write by index with every type. `TARGETS=spirv,hlsl,hlsl50,glsl,wgsl,msl`, `NAGA=path` for wgsl |
| `shader_layout.py COMPILER SEED N` | random structs in uniform and storage buffers, each field read and written. `WIDE=1` adds long and u64 |
| `flowfuzz.py COMPILER SEED N` | random loops with return, break and continue through the real FXC; `asmrun.py` runs its assembly |
| `natstore.py COMPILER SEED N` | structs in buffers, written field by field in any order, through the real FXC |
| `flowstore.py COMPILER SEED N` | the same with branches, loops, functions and two buffers; the CPU run says what is right |
| `storefuzz.py SEED N` | the same as HLSL alone, without Fledge; `VAR=` tries ways round the bug of FXC |
| `gpu_pack.py` | runs what `PACK=DIR` wrote, on another machine: Metal, DXC with WARP, FXC with Direct3D 11 |

SPIR-V, GLSL and HLSL run on lavapipe with `tests/shaders/host/vkrun.c` (built as `vkrun` and `vkrun2` beside the tools).
`msl` runs as C++ with the types of `shim/metal_stdlib`. FXC is Microsoft's `d3dcompiler_47.dll` under wine: `dis.cpp`
is built with mingw, and `dis.sh` has the paths of the machine it was used on.
