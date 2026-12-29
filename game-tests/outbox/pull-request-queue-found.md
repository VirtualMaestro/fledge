# navigation/queue: a way that the GPU found before a door closed is given to everybody after it

branch: fix-queue-found

Hi Alex,

`take` and `found` of navigation/queue are for searches that take some ticks somewhere else. If the grid changes in between, `found` still keeps the old way, and all who ask for the same later get it as a known one:

```
let q = queue.queue(g, queue.settings())       // 5 by 3 cells, all open
queue.ask(q, 5, 9, 0, 0)
let b = queue.take(q, 0, 8)
let way = navigation.path(g, 5, 9)             // the GPU works
g.cost[7] = 0
queue.changed(q, [7], false)                   // a door closes
queue.found(q, b.search[0], way, 1, 2)
queue.ask(q, 5, 9, 0, 3)
queue.run(q, 3)                                // 5 6 7 8 9, kept: through the door
```

With `Keep.Exact` each answer should be what a new search gives, and searches of the queue itself start again after a change, so only this way in was open.

Now `take` writes into the question how often the grid had changed, and `found` keeps the way only if that is still so. The answer has a new field `old`, so the caller can ask again or let the agent begin to walk; a queue that asks by itself again did not seem right, as only you know whether the GPU is still busy. If you would rather have another way to say it, please change it as you like. There is a test in queue.fdg and half a line in the README.

Cheers
