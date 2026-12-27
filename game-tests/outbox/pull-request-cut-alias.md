# linear: a node that is cut out while a variable stands on it, its next node was freed too early
branch: fix-cut-alias

Hi Alex,
the random seed of CI on #42 found a wrong result that is older than all of these pull requests. A small program for it:

```
struct Node { id: int, left: Node? }
struct World { c: Node? }

fn list(i: int) -> Node = Node { id: i, left: Node { id: i+1, left: Node { id: i+2, left: none } } }

fn cut_second(w: World) {
	if let m = w.c {
		if let x = m.left { m.left = x.left }
	}
}

fn main() {
	let w = World { c: list(1) }
	if let h = w.c {
		if let n = h.left {
			cut_second(w)          // cuts n out of the list
			n.left = none          // frees the node 3, which is in the list
		}
	}
	if let h = w.c {
		if let n = h.left { print(n.id) }
	}
}
```

It has to print 3, and `run --interpret` does. On main `run` and `build` stop with FDG1035, "this object was deleted", though the program deletes nothing. `build --release` prints 3 here, but it reads the node after it was freed (ASan reports it), and in the larger program of CI the output is wrong.

What happens in linear.rs: in `cut_second` the node `x` loses its owner, but its `left` still leads into the list. The analysis notes that for `x` (`stale`). The drop of `x` is then taken back, as the caller still uses `n`, and that is right. But nothing says that `n` may be the same node, so `n.left` counts as the only owner of node 3, and the store frees it. The same happens in one function, when an inner loop cuts the node on which the outer loop stands. That was the program of CI, seed 5263015820 of tools/movefuzz.py.

The fix:
- When a field of a cut node becomes stale, it becomes stale for every value that may be the same node.
- The summary of a function says which fields of older values and of its parameters it leaves like that, and the call notes it for the values of the caller.
- The same holds for a second name that such a node gets later: from a function that gives back its argument, from `a ? b : c`, from `get` with a default, or when it is reached through such a field.
- A value with such a field may still go to a function that only reads.

The cost: a program that stores such a node, or gives it to a function that changes something, now has its type left out. That is rare. Of 1200 programs of tools/movefuzz.py 704 had a freed node type before and 698 have one now.

The tests are tests/ok/cut_alias.fdg (all four fail on main), cut_alias_back.fdg, and cut_alias_kept.fdg with programs for which the compiler now frees nothing. They are three files because one type that is left out would hide the other cases.

I also wrote a generator for programs that hold a node while it is cut under another name. On main 3 of 700 programs were wrong, with the fix none of 6000 with `run`, and none of 1000 more with `build --release` too.

Cheers
