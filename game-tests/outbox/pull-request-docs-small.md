# spec: a few lines that no longer fit, and the layout of the page simd

Hi Alex,
I went through the pages of `spec/` with small test programs. Most of them hold. These lines don't, and I think it's clear what they should say:

- `modules/json.md`, `tools.md` and `globals.md` still say that names beginning with `_` can't be read, are left out of snapshots or stay in their file. They work like all other names, as `contracts.md` and SPEC.md say.
- `modules/fixed.md` says that `lerp` rounds toward zero. Only its product does: with raw values a = 2147483649, b = -228 and t = 0.75 the exact result is 536870741.25 and `lerp` gives 536870742. I changed the text and not the code, because simulations may depend on the values.
- `modules/simd.md` has a tab in front of most of its lines, so the lists and the example show up as one block of code. No change of the text there.
- `debugging.md` and `contracts.md` show a runtime error with `"line":3`. It is `"at":"3"` now, as `tools.md` says; only the entries of `trace` have `line`.

spec, explain, fmt and repo pass on Linux x64.

Cheers
