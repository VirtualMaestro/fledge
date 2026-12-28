# What still makes a frame loop grow: three small programs

Hi Alex,
This is for after 1.0, nothing in it is new or wrong in its output. With the two pull requests of today five of my six game programs still grow, by 30 to 400 bytes a frame. I reduced the main reasons to these, so that they are written down in one place. Release build, bytes that stay per frame, on main and with both pull requests the same.

**1. A node that goes from list to list through functions: 31 bytes.** `take` gives `Node?` for a `Node` that it got out of a `Node?`, and `put` makes a new `Node?` again. Each is a box of 16 bytes, and the loop shares that type, so it never frees one. This is nearly all of the 400 bytes a frame in my bullet pool.

```
fn take(l: List) -> Node? {
	if let n = l.first {
		l.first = n.next
		n.next = none
		return n
	}
	return none
}
```

Your `rebox` takes the old box again for `l.first = n` in one function. The same for `return n` and for a parameter would help, or a `T?` of a struct that is just the pointer, with 0 for `none`. The second would remove the box everywhere, but it is a larger change.

**2. An object that is in two places for a moment: 64 bytes.** A finished quest goes into the queue as `Quest_done(q)`, and when the event is handled, `g.quests[q.id] = Quest { .. }` takes its place. By the rule about two places in spec/memory.md the loop then never frees a Quest, so each finished one stays with its title and its event. The garbage of the frame is freed. Nearly every game has this shape: an event, a target, a selection that names a unit. Here a count of the places would tell what the types can't.

**3. A cache that gives what it stores: 44 bytes.** `if has(s.plans, what) { return s.plans[what] }`, else make a plan, `s.plans[what] = p`, `return p`. The loop can't tell whether it got an old or a new plan. The plans themselves are few, but the program empties the cache now and then (`s.plans = {}`), and what it held stays. spec/memory.md has a known limit that is close to this.

Which of these would you like to have solved, and in which way? I can work on 1 once the freeze is over. The programs:

<details><summary>1. nodes.fdg</summary>

```
// nodes that go from list to list, through functions that take one and give it
struct Node { id: int, next: Node? }

struct List { first: Node?, count: int }

fn put(l: List, n: Node) {
	n.next = l.first
	l.first = n
	l.count += 1
}

fn take(l: List) -> Node? {
	if let n = l.first {
		l.first = n.next
		n.next = none
		l.count -= 1
		return n
	}
	return none
}

fn main() {
	let a = List { first: none, count: 0 }
	let b = List { first: none, count: 0 }
	for i in 0..5 { put(a, Node { id: i, next: none }) }
	var n: long = 0
	for i in 0..int(args()[0]) {
		let from = i/5%2==0 ? a : b
		let to = i/5%2==0 ? b : a
		if let x = take(from) {
			n += x.id
			put(to, x)
		}
	}
	print($"{n} {a.count} {b.count}")
}
```
</details>
<details><summary>2. events.fdg</summary>

```
// a finished quest is in an event for a moment, and then another one takes its place
enum Event { Found(int), Quest_done(Quest) }

struct Quest { id: int, left: int, title: str }

struct Queue { items: [Event?], head: int, size: int }

struct Game { events: Queue, quests: [Quest] }

fn put(q: Queue, x: Event) {
	if q.size==len(q.items) { take(q) }
	q.items[(q.head+q.size)%len(q.items)] = x
	q.size += 1
}

fn take(q: Queue) -> Event? {
	if q.size==0 { return none }
	let x = q.items[q.head]
	q.items[q.head] = none
	q.head = (q.head+1)%len(q.items)
	q.size -= 1
	return x
}

fn progress(g: Game, q: Quest) {
	q.left -= 1
	if q.left==0 { put(g.events, Quest_done(q)) }
}

fn main() {
	let g = Game { events: Queue { items: array(8, none), head: 0, size: 0 }, quests: map(range(0, 4), i => Quest { id: i, left: i+2, title: "quest "+str(i) }) }
	var n: long = 0
	for i in 0..int(args()[0]) {
		for q in g.quests { progress(g, q) }
		if let e = take(g.events) {
			match e {
				Found(k) => { n += k }
				Quest_done(q) => {
					n += len(q.title)
					g.quests[q.id] = Quest { id: q.id, left: 3, title: "quest "+str(i%100) }
				}
			}
		}
	}
	print(n)
}
```
</details>
<details><summary>3. cache.fdg</summary>

```
// a cache that gives what it stores, and is emptied now and then
struct Plan { what: str, steps: [str] }

struct Shop { plans: {str: Plan} }

fn plan(s: Shop, what: str) -> Plan {
	if has(s.plans, what) { return s.plans[what] }
	let p = Plan { what: what, steps: [] }
	for i in 0..3 { push(p.steps, what+" "+str(i)) }
	s.plans[what] = p
	return p
}

fn main() {
	let s = Shop { plans: {} }
	var n: long = 0
	for i in 0..int(args()[0]) {
		if i%50==0 { s.plans = {} }
		n += len(plan(s, "plan "+str(i%8)).steps)
	}
	print(n)
}
```
</details>

Cheers
