# rename, query uses: short struct literals, generic structs, enums, invariants, extern fn

Hi Alex,

I renamed every function, type, field and variant of the programs in `tests/ok`, one at a time, and compared what each program printed before and after. `fledge rename` checks its result, so most mistakes end in a refusal. One doesn't:

```
struct Size { w: int, h: int }

fn box(w: int, h: int, height: int) -> Size {
	return Size { w, h }
}

fn main() {
	print(box(1, 2, 3).h)
}
```

`fledge rename Size.h height --write` answers `"ok":true`. The literal becomes `Size { w, height }`, which takes the parameter `height`, and the program prints 3 instead of 2. Without such a parameter the rename is refused with "unknown name". Now it becomes `Size { w, height: h }`, and for a renamed constant or variable the other way round, `P { x, old: new }`.

What else I found and fixed:

- **Generic structs.** For `struct Pair[A] { a: A, b: int }`, `fledge query uses Pair.a` gave an empty list and `ok`, so rename changed only the definition and failed. The copies of a generic struct have other names inside the compiler, and the query didn't find them.
- **Enums.** `enum Color { Red, Green }` could not be renamed once `Red` was used without `Color.`, which is nearly always. The message spoke of "an operator or an interface". A place that doesn't write the name now stays as it is. For functions, where an operator does depend on the name, rename still refuses.
- **Invariants.** A struct with an `invariant` and its fields could not be renamed, for the same reason.
- **Interfaces.** `Circle(c) =>` in a `match` on an interface was not a use of the struct `Circle`.
- **Constants.** `const START = Color.Red` was not a use of `Red`.
- **extern fn.** After a rename of `extern fn labs(n: long) -> long` the program looked for a C function of the new name. Now ` = "labs"` is added.

One thing I left as it is: renaming a field or a variant also changes the JSON keys and the texts that the program prints. I added a sentence about that to `spec/agents.md`. Would you like rename to say so in its answer, for example when the type is read by `json.read`?

Still not found are fields used only in a generic function that nothing calls. Such a rename is refused, as before.

After the change, about 2600 definitions in `tests/ok` can be renamed, and the programs behave the same, except for names that are printed or are keys. `tests/agents.py` has a new part with all the cases above. The agents, lsp, spec, fmt and repo scripts pass on Linux x64. Nothing ran on macOS or Windows.

Cheers
