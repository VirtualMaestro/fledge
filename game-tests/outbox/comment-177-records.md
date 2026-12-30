# comment on 177

I found a leftover in this one and repaired it, main is merged in too. When the loop that replaces the long texts is in a function, and the function is called in a loop, the texts were freed, but the small records of them (24 bytes each) were not used again: the loop of the caller had them and the loop of the function did not look there. So the memory still grew a little with every round. Now the function takes them from the list of its caller, as it does with small blocks.

Peak memory in MB, Linux, a function that replaces 20 texts of about 4.6 KB per call:

| calls | before | now |
|---|---|---|
| 5,000 | 6.0 | 2.1 |
| 50,000 | 33.6 | 2.1 |
| 200,000 | 128.7 | 2.1 |

`tests/memory_c/texts.c` counts the records after such a loop, without the repair there are 4,000 for 4 texts.

One warning about #185, which changes the same places in `runtime.c`: please do not resolve that conflict by text alone. Both mark a record as `TN_GONE`, and the sweep of #185 would then hand out records that this one keeps for the next text. When one of the two is in main I merge it into the other. I have that merge ready and it runs under ASan here.
