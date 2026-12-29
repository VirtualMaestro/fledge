# unicode.from_utf16 lost the end of some texts
branch: fix-from-utf16

Hi Alex,
`unicode.from_utf16` from last night cuts some texts short: the UTF-16 bytes of "한국어" (big-endian) give "한국".

The module has a `len` of its own that counts code points, so `len(data)/2` inside std/unicode.fdg is not the number of bytes by 2. Mostly the two agree, as bytes that are no UTF-8 count one each. But C5 B4 is one Korean syllable in UTF-16 and also a valid letter of two bytes in UTF-8, and each such pair makes the count one too small. Korean in big-endian has many of them.

It takes `core.bytes(data)` now, as `chars` next to it does, and the test has that word.

I compared it with Python on 10,000 random texts, both byte orders, with halves of surrogate pairs and odd ends: before, about 1 in 7 differed, now none. `url.decode_loose` and `random.mix` from the same commit gave the same as Python on 5,000 each from the start. I also looked at the other std modules that have a function with the name of a built-in, and found no second case.

Cheers
