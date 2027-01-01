# tests/memory.sh measures the programs of tests/memory four at a time

branch: fix-memory-test-time
base: main
kind: pr (draft)

Hi Alex,

tests/memory.sh takes a good part of its limit of 900 s in some jobs of the CI, and our open PRs add programs to tests/memory. Each of them alone fits, but all together could bring a slow job over it.

The last part of the script built each of these programs as a release again, which the ASan part had done before, and it built and measured them one after the other. Now it takes the release build that is there, and four programs go at a time, as in the ASan part (`MEMORY_JOBS`). On Linux the numbers are the same as before, also with 16 programs at a time.

When the shells that run the programs do not start or are killed, the script fails now. Before, the ASan part skipped programs in that case, and the script still passed.

What is checked and the bounds stay as they are.

Cheers
