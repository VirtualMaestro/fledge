# runtime: an array that grows after it was made no longer leaves a block behind
branch: fix-array-blocks

Hi Alex,
a loop that frees the values it replaces still keeps about 60 bytes for each array that was made with items and grew later:

```
struct World { xs: [int], names: [str] }

fn main() {
	let w = World { xs: [], names: [] }
	var s: long = 0
	for i in 0..1000000 {
		let a = [i]
		push(a, i+1)
		w.xs = a
		w.names = ["a"]
		push(w.names, "b")
		s += len(w.xs)+len(w.names)
	}
	print(s)
}
```

On main this takes 81 MB, and more with more rounds. With the fix it is 2 MB, with `build` and with `build --release`.

`tn_arr_new_in` makes the header and the items as one block. When such an array grows, the items move and `tn_grow_in` gives the old items back, while the header stays where it is. When the array is replaced, the header goes back as a block of 16 bytes. These two blocks are never joined again, so the next `[i]` finds no block of its size and takes new memory. The same happened with `let a: [int] = []` and one `push`: header and items were made as two blocks, but when they lay side by side they were freed as one.

The fix, all in `runtime.c`:
- In a loop that frees, `tn_arr_new_in` makes two blocks, one for the header and one for the items.
- `tn_drop_v` gives header and items back as two blocks, also when they lie side by side. In wasm32 the header has 12 bytes, so there an array made as one block is still freed as one.
- `tn_drop_v` puts these blocks into the lists of free blocks at once, without a second pass through the list of pending ones. With that I saw no difference in speed for loops that only replace arrays.

tests/memory/pushed_array.fdg has six forms of this in one loop: 284 MB before, 2 MB now. tests/ok/pushed_array.fdg checks the values of arrays of many sizes that grow and are replaced, in every mode.

Cheers
