# Standard modules: a few more small things

Hi Alex,

I went through the pages of random, process, html, cli, terminal, reflect, prop, lint, streams and jobs in the same way: tested what they say, and compared with other programs where there is something to compare with. Most of it does exactly what the page says. What was clearly wrong has its own pull request. These are the questions left:

1. **`json.write` and bytes that aren't UTF-8.** `json.write("a"+chr(255))` writes the byte as it is. `json.read` takes it back, but other programs refuse the text, because JSON has to be UTF-8. Runtime errors in `src/runtime.c` put `U+FFFD` there ("JSON must stay valid UTF-8"). Should `json.write` do the same, or should the page say that text has to be UTF-8?
2. **`terminal.strip`** takes away colours and cursor codes (`ESC [ ...`), but not titles and links (`ESC ] 0;title BEL`, `ESC ] 8;;url ESC \`), which `ls --hyperlink` and compilers print. The page says "s without escape codes".
3. **`terminal.key` and Alt.** Alt+a arrives as `ESC a` and gives "escape", and the `a` is lost. The same happens when somebody presses Escape and types on quickly. Would "alt+a" be right, or "escape" and then "a"? Keys that the module doesn't know give "unknown", which isn't on the page. F1 to F4 are among them on terminals that send `ESC [ 11 ~` (PuTTY, rxvt).
4. **`process`.** The page says that output "ends at the first zero byte, if any", but it comes complete: `process.run("printf", ["a\\0b"])` gives 3 bytes. I think the code is right and the sentence is old. `process.set_env("X", "a"+chr(0)+"b")` sets `a` and says ok, while `run` refuses an argument with a zero byte.
5. **A stream inside `map`.** `map(texts, t => count(csv.reader(t), r => len(r)>0))` gives FDG0006 with "`?` cannot return from an inline function". There is no `?` in the program; it is the one that the loop over the stream makes. The message could say that this stream may end with an error, and that a function of its own helps.
6. **`reflect.decode`** ends the program with FDG1009 on data that nests a recursive type deep enough (8 MB of `Many([Many([...` in my test), although it returns `T!`. A limit on the depth would make it an error value. Is that worth it for you?
7. **`regex` and `{2}` with nothing before it.** `a|{2}` and `(?:{2}y)` take it as text, `^{2}` and `*` are errors. RE2 refuses all of them.

Tested on Linux x64 with 3a66fcb.

Thanks
