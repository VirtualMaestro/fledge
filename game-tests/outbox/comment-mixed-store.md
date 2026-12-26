(comment on #16)

I set this one back to a draft for a while because I found a bug in my own change. It's fixed now, so it is ready to look at again.

With the first version of the branch this printed wrong items or read freed memory. main is fine:

```
fn wrap(x: Node) -> Box = Box { item: x, opt: x }

for i in 1..25 {
	push(w.a, wrap(node(i)).opt??w.a[0])
}
```

The change lets a loop keep `c ? a : b` when both are older values. `x ?? y` is a `match` too, with a name for the value in the option. The loop doesn't declare that name, so `old` took it for older data, but here the round has just made it. Now such a name counts as older only when the value that the `match` is on is older. An arm that makes its value in its body (`filter` of a stream) never does; I found no program where that went wrong, it is only to be safe.

Three new tests in `tests/ok/keep_mixed.fdg` cover it: a new option, an older option, and an item from a state (`Chase(x, _) => x`). The first one fails with the first version. The memory numbers in the description are the same as before.

I found it with random programs that mix functions, options, enums and maps over linked data.
