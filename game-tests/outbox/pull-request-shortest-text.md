# `str(x)` of some powers of two is not the shortest text

branch: fix-shortest-text

Hi Alex,

a small one. `print(1.0/16777216.0)` gives `5.9604644775390625e-08`. `spec/numbers.md` promises the shortest text that reads back, and that is `5.960464477539063e-08`, as Python and JavaScript write it.

The gap below a power of two is half of the gap above. The nearest text of 16 digits lies a little below here and reads back as the number before, so `tn_shortest` went on to 17 digits. The next text of 16 digits, a little above, reads back fine. Now it tries that one too, only for powers of two.

It was 46 of the 2,098 powers of two for f64 and 3 for f32, and `json.write` of them. All other numbers go the same way as before.

I found it with 400,000 random questions against numpy (text to number and back for f64 and f32, conversions from and to all integer types, arithmetic, comparisons). Nothing else differed, in any mode. The same for 22,000 integer expressions against exact arithmetic with overflow, `checked`, `unchecked` and the widening to 64 and 128 bits.

Thanks
