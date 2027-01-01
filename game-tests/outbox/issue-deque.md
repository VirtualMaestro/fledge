# collections: a `Deque` or `LRU` of structs, lists or texts grows for as long as the program runs

kind: issue

Hi Alex,

a queue of events that never holds more than 20 of them:

```
use collections

struct Event { at: int, name: str }

fn main() {
	let q = collections.deque[Event]()
	var n = 0
	for i in 0..int(args()[0]) {
		push_back(q, Event { at: i, name: $"event {i}" })
		if len(q)>20 {
			if let e = pop_front(q) { n = (n+len(e.name))%1000 }
		}
	}
	print(n)
}
```

Peak memory on Linux with `--release`:

| rounds | 500,000 | 2,000,000 |
|---|---|---|
| `Deque[Event]`, as above | 19 MB | 71 MB |
| `LRU[int, [int]]` of 20 entries, `put` each round | 15 MB | 49 MB |
| a queue of two lists, see below | 2 MB | 2 MB |

`fledge run` grows in the same way. It is not wrong by spec/memory.md, as the items have more than one place: `deque_grow` fills the new half of the ring with `x`, then copies items to their new place while the old one still holds them, and `deque_pop_front` leaves the item in its slot. From such code the compiler can't tell that the item which comes out has no other name, so the loop frees nothing. But nobody who uses the module can see that, and a queue of events is something that every game and every server has.

The queue of two lists is this one. Each item moves with `push(.., pop(..))`, so it has one place at any time, and the compiler of today already understands it:

```
struct Queue { front: [Event], back: [Event] }

fn take(q: Queue) -> Event? {
	if len(q.front)==0 {
		while len(q.back)>0 { push(q.front, pop(q.back)) }
	}
	if len(q.front)==0 { return none }
	return pop(q.front)
}
```

I see two ways:

1. Write `Deque` like that. Each item moves one time more, `get(d, i)` stays a plain index into one of two lists. Taking from both ends in turn needs care: when one list is empty, half of the other has to move, not all of it. `LRU` needs something else for its values, as they are replaced in the middle.
2. Keep the ring, and give std a way to say "this slot is empty now" or "this item moves", which the compiler trusts. That would serve `LRU` too, and it keeps the speed of the ring, but it is more work in own.rs and something new to get wrong.

Which one do you prefer? I can write the first with tests, if you want it. And if you would rather leave it as it is, a line in spec/modules/collections.md would help: a `Deque` of numbers is fine in a loop that runs for ever, one of structs is not.

Cheers
