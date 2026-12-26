# spec: six questions about built-ins that the text does not answer

Commit `3a66fcb`, Linux x64. `run`, `--interpret` and release give the same answer to each of them, so only the text is
missing. Program:
[spec_gaps.fdg](https://github.com/VirtualMaestro/fledge/blob/846dc9f9512b6c709d2d8231fcd9c988bb4177b9/game-tests/findings/spec_gaps.fdg). Looked for in SPEC.md and in the numbers, strings, values, errors, functions
and codes pages.

SPEC.md says "what is not described here does not exist", so an agent has to guess here or try it out.

| Question | What Fledge does | Proposed text |
|---|---|---|
| Which bytes do `trim` and `int(" 5 ")` take as whitespace? | bytes 9, 10, 13 and 32; not `\0`, 11 or 12 | whitespace is space, tab, `\n` and `\r` |
| What do `find(s, "")`, `contains(s, "")` and `starts_with(s, "")` give? | 0, true, true (`split` and `replace` stop with FDG1012) | an empty text is found at 0 |
| Which of two equal items does `unique` keep? | the first; the order stays: `b a b c a` gives `b a c` | keeps the first of each, in their order |
| Does `replace` look again at what it wrote? | no: `replace("aaaaa", "aa", "ba")` is `babaa` | from left to right, without looking at what it put in |
| What do `any`, `all`, `sum` and `count` give for an empty array? | false, true, 0, 0 | add it to the row of each |
| What is `range(5, 1)`? | an empty array; spec/values.md says it for `for`, not for `range` | empty when b is not greater than a |

Is what Fledge does today what you want to promise for each of them? If so, I can send a pull request with the text and the test.

SPEC.md must not grow (AGENTS.md), so these could go into spec/strings.md (a new section on built-ins of text) and spec/values.md, with a
program in tests/semantics that holds them.

## One more, less clear

`for x in xs` "looks at the length before each round" (spec/values.md). For `remove(xs, 0)` in the body this means that the
next item is passed over: `1 2 3 4 5` with a `remove(a, 0)` at 2 visits `1 2 4 5`. The text speaks only of `push` and `pop`.
A sentence such as "the loop goes by index: after `remove` of an earlier item the next one is passed over" would say it, or a
lint warning for `remove` and `insert` on the array of the loop.

## What was checked and is as written

41 other statements of SPEC.md about numbers, text, arrays, maps and errors hold in all three modes
([spec_probe.py](https://github.com/VirtualMaestro/fledge/blob/846dc9f9512b6c709d2d8231fcd9c988bb4177b9/game-tests/findings/spec_probe.py)). `tests/spec.sh` checks that the code blocks of the spec compile and that each error code has
an example; what the sentences and tables say is not checked there.
