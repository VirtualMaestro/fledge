# graphs: max_flow and min_cost_flow are not cut at 1,000,000,000

branch: fix-max-flow

Hi Alex,

`max_flow` promises the largest flow, but it never gives more than 1,000,000,000, which is the limit of one pipe. Two pipes of that size next to each other give 1,000,000,000 as well, and `stopped` is false, so nothing tells you that there is more:

```fdg
let c: long = 1000000000
let a = [graphs.Pipe { from: 0, to: 1, capacity: c, cost: 0 }, graphs.Pipe { from: 0, to: 1, capacity: c, cost: 0 }]
if let f = graphs.max_flow(2, a, 0, 1) { print(str(f.flow)+" "+str(f.stopped)) }   // 1000000000 false
```

`min_cost_flow` does the same. Now both go up to what a million pipes can take, and `flow` takes a `most` of that size. The limit of one pipe is the same as before. The test has a case for both.

I also checked the rest of `graphs` with 38,000 random graphs: the ways, components, cuts and forests against simple solutions, and each flow with a proof that there is no larger or cheaper one. Everything else was right. `spatial/kd` is right, too: 108,000 questions against looking at every point.

Cheers
