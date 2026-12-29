# gametree: no move once the game is over

branch: fix-game-over

Hi Alex,

in many games a finished state still has moves by its rules, as the free cells of a won tic-tac-toe board. When `sampled_move` gets such a state, it stops the program:

```
{"code":"FDG1001","message":"index 0 is out of range for length 0","file":"gametree.fdg","at":"249"}
```

The root gets no children, since `over` gives a score, and then `line[0]` is read. `best_move` gives one of the moves with the score of the game that is over. A game loop that asks for a move and looks at the result afterwards meets this at the end of each game.

Now both give `none`, as they do when there is no move, and the comments say so. The new test fails on main and passes in `run`, `--interpret` and `--release`.

I also compared the two on 392 random tic-tac-toe states: `sampled_move` with 3,000 games takes a move that is as good as the best one in 390 of them.

Cheers
