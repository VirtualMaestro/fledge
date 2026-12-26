# spec: what parallel for accepts as slots and what reads all fields

Hi Alex,
I went through `spec/concurrency.md` with about a hundred small programs. The language does what the page says, only three places in the text are off:

- "parallel for" says that a slot array must not be a parameter or have another name, but for arrays of numbers this works. The last part of the same page already describes it, so I added a short version where people will look first.
- The FDG0011 row says "a slot array that is not fresh", which has the same problem.
- "Items changed in place" says that `print(t)`, `copy(t)` and `==` read all fields. `print` and `copy` don't take a struct, and `==` only exists if you write it yourself, so I replaced them with `send(c, t)` and `copy(es)`.

I also wrote programs that try to change the same data from two threads, and ran everything the compiler accepted under ThreadSanitizer. No races found.

This only changes text. `tests/spec.sh` and `tests/repo.sh` pass.

Cheers
