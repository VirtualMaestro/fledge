# spec: a few questions about built-ins that the text doesn't answer

Hi Alex,
I went through SPEC.md, turned its statements into small programs and compared the results in all three modes. The ones I tried (41 of them) hold. But there are a few things I could only find out by trying:

| Question | What Fledge does now |
|---|---|
| Which bytes do `trim` and `int(" 5 ")` treat as whitespace? | 9, 10, 13 and 32, but not 0, 11 or 12 |
| What do `find(s, "")`, `contains(s, "")` and `starts_with(s, "")` give? | 0, true, true, while `split` and `replace` stop with FDG1012 |
| Which of the equal items does `unique` keep? | the first one, order stays: `b a b c a` gives `b a c` |
| Does `replace` look again at what it just wrote? | no: `replace("aaaaa", "aa", "ba")` gives `babaa` |
| What do `any`, `all`, `sum` and `count` give for an empty array? | false, true, 0, 0 |
| What is `range(5, 1)`? | an empty array (`spec/values.md` says it for `for`, but not for `range`) |

One more is about loops. `spec/values.md` says what happens when the body of `for x in xs` pushes or pops, but not when it removes an earlier item. Then the next item is skipped: with `1 2 3 4 5` and `remove(xs, 0)` at 2, the loop visits `1 2 4 5`.

Is the current behaviour what you want to promise in each case? If yes, I can send a PR with the text in `spec/strings.md` and `spec/values.md` (SPEC.md stays the same size) and a test in `tests/semantics`.

Tested on 3a66fcb, Linux x64.

Thanks
