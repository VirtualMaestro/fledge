// Native helpers of std/reflect.fdg: the bits of floats, and how deep decode goes.
#include <stdint.h>
#include <string.h>
// How deep decode goes: engines of WebAssembly give about 512 KB of stack, everything else has 8 MB.
#ifdef __wasm__
int32_t fdg_reflect_deepest(void) { return 500; }
#else
int32_t fdg_reflect_deepest(void) { return 10000; }
#endif
// every NaN gives the same bits (spec/numbers.md)
uint64_t fdg_reflect_f64_bits(double x) { uint64_t b; memcpy(&b, &x, 8); return x != x ? 0x7ff8000000000000ull : b; }
double fdg_reflect_f64_from(uint64_t b) { double x; memcpy(&x, &b, 8); return x; }
int64_t fdg_reflect_f32_bits(float x) { uint32_t b; memcpy(&b, &x, 4); return x != x ? 0x7fc00000u : b; }
float fdg_reflect_f32_from(int64_t b) { uint32_t u = (uint32_t)b; float x; memcpy(&x, &u, 4); return x; }
