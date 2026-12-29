# Loops that call fn(T, ..) -> T, or store a value struct that a call made, free their rounds

branch: frame-results

Hi Alex,

two shapes that game code has everywhere made a loop free nothing.

The first is a function value that gets a state and gives the next one, in a function that calls itself. Every search through moves is like that, also `packages/gametree`:

```
struct Rules[S] {
	moves: fn(S) -> [int]
	play: fn(S, int) -> S
	value: fn(S) -> int
}
```

A type of function values counts as one that keeps nothing if its result is new (`Facts::with`), and that was read from the type: with `S` in the parameters, `play` could give back its argument. Now the functions themselves are asked: `links::Sum::new_result` of each one that the program makes a value of that type. One that gives back its argument makes the type loud, as before.

The second is a value struct that is not a literal, stored into an older array:

```
boxes[i] = box(x)      // or boxes[i] = boxes[j]
update(index, boxes)   // what this makes was not freed
```

`keeps_as_is` in `src/own.rs` did not know that a value struct is copied where it is stored.

Peak memory:

| program | main | here |
|---|---|---|
| `gametree.best_move`, 20,000 moves | 294 MB | 1.9 MB |
| `gametree.sampled_move`, 20,000 moves | 183 MB | 1.9 MB |
| `tests/rounds/game_tree.fdg`, 160,000 rounds | 941 MB | 1.9 MB |
| `tests/rounds/value_items.fdg`, 160,000 rounds | 306 MB | 1.9 MB |

TESTED

It is two small changes, but in the code that decides what is freed, and after your date for that. If you would rather have it in 1.1, let it lie.

Cheers
