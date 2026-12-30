# The time of unicode.nfc grows with the square of the length of a run of combining marks

branch: fix-nfc-order
base: main

Hi Alex,
a small one in `std/unicode.c`. NFC has to put combining marks in the order of their class, and `un_nfc_part` does it with an insertion sort over the whole part. For real text that is right, a letter has two or three marks. But a text from outside can have a run of any length:

```
use unicode

fn main() {
	let n = int(args()[0])
	let s = "x"+join(array(n, unicode.char(0x315)+unicode.char(0x300)), "")
	print(len(unicode.nfc(s)))
}
```

Four times the length takes about sixteen times as long, and a text of 1.3 MB already keeps the program busy for about a minute. So a server or a game that normalizes a name or a chat message without a limit on its length can be stopped by one message.

**Fix.** Each run of marks is sorted on its own. Up to 32 marks it is the same insertion sort as before. A longer run is sorted by counting, there are at most 256 classes, so the time grows in line with the length. The order of marks of one class stays, as the standard asks.

**Tests.** `tests/ok/std_unicode.fdg` has runs of 3 to 300,000 marks now. I also compared the C function with the old one and with `unicodedata` of Python on 20,000 random texts with runs of 0 to 600 marks, under ASan and UBSan: no difference.

I looked for the same problem in csv, json, config, html, url, encoding, zip, regex, `sort` and the other functions of unicode, with about 230 kinds of long and awkward input, and this was the only one. It can wait for 1.1 if you do not want to touch it now.

Cheers
