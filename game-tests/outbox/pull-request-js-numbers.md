# wasm32-browser: u64 above 2^63, small types and texts with a zero byte keep their values

Hi Alex,

I ran the semantics tests and my game programs through both wasm targets, and all of them gave the same output as `fledge run`. At the border to JavaScript some values came out wrong though:

```
link "u64.js"                                  // export const show = x => console.log(x), n = () => 300
extern fn show(x: u64) = "show"
extern fn n() -> u8 = "n"

fn main() {
	show(18446744073709551615)                   // -1
	print(n())                                   // 300, from a u8
}
```

What I found and changed:

- **u64.** wasm gives an i64 with a sign, and the glue passed it on like that. So everything from 2^63 up was negative, in arguments, callbacks and results of `@export fn`. The JS module of a library (`--lib shared`) had the same: `lib.top()` gave `-1n`.
- **long.** 9223372036854775807 went out as a number, which rounds up to 2^63, and came back as -9223372036854775808. The same number now comes back as the largest long. It is still exact only below 2^53, as the table says.
- **u8, i8, u16, i16 results** are cut to their bits, as in C.
- **One JavaScript function with two signatures.** `extern fn ints(a: [int]) = "show"` and `extern fn floats(a: [f64]) = "show"` both passed the check, because they are the same to C. But the glue keeps one conversion for each name, so `[0.5, 1.5]` arrived as `Int32Array [0, 1071644672]`. Now it is FDG0006 with a hint to export the function under a second name. If you'd rather have it work, the import could get a name for each signature. I took the small change.
- **Texts from a library** ended at their first zero byte. `echo("a\0b")` gave `"a"`.

The docs get four facts I had to find out by trying: wasi-sdk has to be 26 or later (25 doesn't know the exceptions flag), wasmtime 47 or later (37 with `-W exceptions`), one signature for each JavaScript function, and a typed array gets empty when JavaScript calls Fledge code that grows the memory during the call.

Tests are in `tests/js.sh` with `tests/js/interop.*`, and in the web part of `tests/mobile_lib.sh`. On Linux x64 I ran these two (with the triangles in Chromium), all of `tests/wasm.sh` and the ffi, spec, fmt and repo scripts, all green. Android and iOS were skipped here, and nothing ran on macOS or Windows.

Cheers
