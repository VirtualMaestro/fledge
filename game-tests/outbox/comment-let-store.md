(comment on #6)

I set this one back to a draft for a while because I found a bug in my own change. It's fixed now, so it is ready to look at again.

This printed `node 1` for the wrong items, or read freed memory, with the first version of the branch. main is fine:

```
let x = pop(w.a)
let b: [Node] = []
push(b, x)
push(w.lists, b)
```

`x` was treated as born in the older memory although its `let` had no target there, so the `pop` freed it in the next round while `b` still held it. `aliases` now looks at `k.born` (the variables whose `let` really is made there) instead of `w.born`.

Two tests in `tests/ok/keep_named.fdg` cover it, one with `pop` and an array, one with `remove` and a struct. Both fail with the first version. I also wrote a generator for loop bodies that take values out, put them under names and store them. It found the bug in the old version. With the fix it only found one more bug, which main has too; that one gets its own pull request (fix-double-free).

One thing to know about the cost: a store of an older value under a name now makes its type shared for the whole function, just like the same store without a name does on main. So in a function with two loops, the first one may stop freeing what it replaces because of the second.
