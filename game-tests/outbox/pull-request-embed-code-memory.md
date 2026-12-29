# embed: fledge_free gives back the machine code of a program
branch: fix-embed-code-memory

Hi Alex,
I tested Fledge as the script language of an engine now: a C program that calls scripts for a long time in 21 ways (texts, structs and arrays in place, calls back, errors, handles, coroutines, limits, reload, compile and free), and one that does it from seven threads. The bytecode interpreter, the tree interpreter and machine code all gave the same, and up to millions of calls keep no memory. One case grew, and three more turned up around it.

**1. The code of a program is never freed.** With `fledge_context_jit` each `fledge_context_compile` keeps its code after `fledge_free`. Cranelift does not free finished code by itself, somebody has to call `free_memory`. `fledge_reload` does not take machine code, so an editor that compiles a script again after each save goes exactly this way.

Memory of the process after 800 times compile, one call, free:

| script | main | here |
|---|---|---|
| 100 lines | 28 MB | 18 MB |
| 1500 lines, 200 functions more | 126 MB | 27 MB |

That is about 12 KB and 120 KB for each time.

**2. A server that outlives its program.** A script can start `http.start` in machine code, and its threads go on after `fledge_free`. On main the code was still there by luck of the leak, but the flag that loops check and the host functions were freed. A handler with a `for` then answered 500 "stopped by the host", and one that called a host function read freed memory. Now a program that gave a handler to a server stays in memory as a whole. Only such a program, all others are freed.

**3. An int overflow in such a handler ended the host with SIGILL.** The trap handler knew only the table of the program that runs a call at that moment, and only a call counted as somebody who catches. Now the table of a program that started a server stays known, and the request gets its 500 as in a compiled program.

**4. Objective-C selectors of a program that is gone (macOS, iOS).** std/objc.c keeps the selector of a literal by its address and did not look at the name, as literals were never freed. `fledge_free` frees them, on main already in the interpreter, with this change also in machine code. The next program can have another name at the same address and then sends the wrong message: `uppercaseString` where the script says `lowercaseString`. The name is compared now. In `fdg_objc_sel` next to it `memcmp` could read past the end of a shorter name, that is a `strncmp` now.

What a host must not do, and the page says it now: free a program before its coroutines, or use a C function pointer, a block or an Objective-C class of the script after `fledge_free`. The first read freed memory before this change too.

The test in tests/embed_script.sh compiles and frees 440 programs, then asks a server whose program is gone, with a loop, a host function and an overflow in its handler. On main the program ends with SIGILL, and it has grown by 22 MB before.

tests/objc/embed.c compiles 40 programs one after the other that send two selectors in turn, in the interpreter and in machine code.

Cheers
