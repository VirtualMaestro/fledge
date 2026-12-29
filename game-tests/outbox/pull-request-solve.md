# linear: wrong answers of solve for large values, and a stop in normalize

branch: fix-solve-limit

Hi Alex,
`solve` and `least_squares` can give a wrong answer that looks right:

```
solve(1000*x + 100000*y = 0, y = 100000)      x = -2147483.648 instead of -10000000
least_squares of 64 values of 1000000000      268435456 instead of 1000000000
```

Both sum up products in 128 bits and then make a `Q32` of the sum, which stops at 2^31. Only then they divide, and the quotient is back below `LIMIT`, so the check behind it sees nothing. Now the sum is divided before it becomes a `Q32`. The answer is right where it fits, and `none` where it doesn't.

Two more functions gave a value that had stopped at the end of the range: `residual` and the value of `largest_eigen`. They give `none` now, as the first lines of the module promise.

`linear.normalize` stopped with a division by zero for a `Vec4` whose four parts are all -2^-32, the smallest negative number. It shifted them so far that the sum of the squares wrapped to 0.

I checked the whole package with 200,000 questions: `solve`, `inverse`, `determinant`, `lu`, `qr`, `cholesky` and vectors against exact fractions, rotations, `place`, curves, `integrate` and `root` against doubles. Nothing else was wrong. On main about 1 % of the calls of `solve` with values of very different sizes were.

The new tests fail on main.

Cheers
