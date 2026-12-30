# `m["unit "+str(i)] = n` keeps the text of the key each time, also when the map has the key already

branch: fix-made-keys
base: main

Hi Alex,
The smallest program I have that grows:

```
let cool: {str: int} = {}
for i in 0..rounds { cool[$"unit {i%40}"] = i }
```

The map has 40 entries, but each round keeps the text of its key. When something else in the loop makes garbage too, the loop becomes a keep loop and all is freed. When the key is the only thing, `wastes` in own.rs says no on purpose (`x.ty != Ty::Str`), because the store may need it. So a tight loop with a table of cooldowns, hits or last positions grows by 10 to 30 bytes for each store.

I first counted the key as waste. That works, but a loop that fills a map with new keys then copies each of them and needs about a fifth more memory. So I took another way: `tn_mark` before the key, and when the map has the key already, `tn_release` after the store (`tn_map_put_made` in runtime.c). A new key stays where it is, without a copy or a second look into the table. The same for `cool[key] += 1`, where the key must be there.

This is done only when nothing else can hold what the statement made (`made_key` in values.rs): the key calls nothing that changes something, the value is a number, or a text, array, map or struct that was there before, or a value struct of numbers, and the program has no `delete`. It is in clif.rs, cgen.rs and interp.rs.

Release build, bytes that stay per store. `fledge run` keeps up to 21 before and nothing now:

| store | before | after |
|---|---|---|
| `m[str(i%40)] = i` | 9.5 | 0 |
| `m[$"some text {i%40}"] = i` | 16.8 | 0 |
| `m[str(i%40)] += 1` | 9.5 | 0 |
| `m[upper(name)] = i` | 29.2 | 0 |
| `m[$"k{i%20}"] = vec3(1.0)` | 7.8 | 0 |

`tests/memory/made_keys.fdg` has a peak of 394 MB before and 2 MB now. A map that only gets new keys needs the same memory as before.

**Tests.** `tests/ok/made_keys.fdg` and `tests/memory/made_keys.fdg`, also under ASan. A few thousand random programs that store under made keys and hold keys, texts and maps gave the same as with `--interpret`, also together with #194.

I added a paragraph to spec/memory.md. With a `value struct` or a `vec3` as the value, `--interpret` still keeps the key, compiled code does not.

Cheers
