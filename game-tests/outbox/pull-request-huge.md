# bignum/huge: plus and minus round once, approx gives infinity from 1.8e308

branch: fix-huge

Hi Alex,

I compared `bignum` and `huge` with exact numbers in Python and found two things in `huge`:

1. **`approx` stops the program between 1.8e308 and 1e309.** The comment says "infinite above 1.8e308", but only an exponent above 308 was checked, so `f64("2e308")` was called:

   ```fdg
   if let x = huge.parse("2e308") { print(huge.approx(x)) }
   ```

   This gives `FDG1015`: `2e308` is out of range for f64. In a game with large numbers this would be a stop while drawing a bar.

2. **`plus` and `minus` can be off by one in the last digit.** The smaller number was rounded first and then the sum once more. So `1e18 - 9.5` gave `9.9999999999999999e17`, but 999999999999999990.5 rounds half away from zero to `9.99999999999999991e17`. It is rare with ordinary numbers and shows mostly with a carry or a loan in the first digit.

Now each result is rounded once. Both have tests that fail on the old code.

With the change 200,000 random questions are right (all functions of `huge`, and `plus`, `minus`, `times`, `divided` and `compare` of `bignum`; `root`, `power` and `log10` within a small error). Everything else was right before, too.

Cheers
