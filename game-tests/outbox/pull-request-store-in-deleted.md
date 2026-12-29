# foe.hp -= hit(foe) writes into foe after hit deleted it

branch: fix-store-in-deleted

Hi Alex,

spec/delete.md says that every use of a deleted struct stops with FDG1035, also setting a field. One way is open, and it is a common one in games:

```
fn hit(f: Foe) -> int {
	if f.hp<9 { delete f }
	return 3
}

foe.hp -= hit(foe)
```

The struct is checked before the right side runs, and the field is written after it. So nothing stops, in run, --interpret and --release, and if a new Foe was made in between, it may be the one that loses 3 hp. ASan sees the write into freed memory.

Now the struct is checked again before the write, in all backends, but only for types that the program deletes and only where the right side calls something that may change the program's data. The same holds for a part of a vector or a value struct in it (`foe.at.x = f(foe)`, `foe.at += f(foe)`).

tests/store_gone.sh has eight more cases in five modes, and one sentence is new in spec/delete.md.

This stands on top of my pull request for stores into value structs (fix-store-in-value), which has the code that looks a second time, so its commits are in here too.

Cheers
