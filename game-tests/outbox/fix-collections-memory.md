# collections: what a hash table outgrows is freed in a long loop

branch: fix-collections-memory
base: main

Hi Alex,

a `Set[str]`, `Counter` or `LRU` that lives for the whole game grows with every `add`, `put` and `remove`, also when it never has more than 20 keys. About 20 to 30 bytes for each operation, and the same again for each text that the loop makes.

The reason is one line in `rehash`: `let vs = t.keys_only ? ovs : map(..)`. For the compiler this may be the old array or a new one, and such a value keeps the loop from freeing anything (spec/memory.md says so for `c ? a : b`). Now a set gets an empty array there, as it has no values anyway.

This needs "A list that a function read or filled before the loop stores it is freed when it is replaced" (branch fix-made-by-calls), so the branch stands on that one and has its commits too. New are only the line in std/collections/internal/core.fdg and tests/memory/hash_tables.fdg.

Peak memory of tests/memory/hash_tables.fdg (2,500,000 rounds), Linux:

| | before | after |
|---|---|---|
| `fledge run` | 243 MB | 20 MB |
| `build --release` | 132 MB | 2 MB |

It has a price that you should know. A loop that adds text keys to a set frees in each round now, as a loop does that fills a `{str: bool}`. Each key is copied into the table and copied again when the table grows. So filling one very large set of texts takes about twice as long and needs about twice the memory at its peak, close to what the built-in map takes today, and filling very many small sets of texts takes several times as long. Sets of numbers change little in release builds. I think a server or a game that runs for hours needs this more, but it is your call.

I ran all of collections against a model in Python too, 1,500 random programs of up to 400 operations in all three modes, and there is no difference.

A `Deque` or an `LRU` of structs still grows, I write about that in an issue of its own.

Cheers
