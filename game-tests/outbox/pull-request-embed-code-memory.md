# embed: fledge_free gives back the machine code of a program
branch: fix-embed-code-memory

Hi Alex,
I tested Fledge as the script language of an engine now: a C program that calls scripts for a long time in 21 ways (texts, structs and arrays in place, calls back, errors, handles, coroutines, limits, reload, compile and free). In the bytecode interpreter, the tree interpreter and machine code all gave the same, and up to millions of calls keep no memory. One case grew.

With `fledge_context_jit` each `fledge_context_compile` keeps its code after `fledge_free`. Cranelift never frees finished code by itself, somebody has to call `free_memory`. `fledge_reload` does not take machine code, so an editor that compiles a script again after each save goes exactly this way.

Memory of the process after 800 times compile, one call, free:

| script | main | here |
|---|---|---|
| 100 lines | 28 MB | 18 MB |
| 1500 lines, 200 functions more | 126 MB | 27 MB |

That is about 12 KB and 120 KB for each time.

`Jit` in src/embed_jit.rs has a `Drop` now that frees the code. One case still needs the code after `fledge_free`: a server that the script started answers on its own thread. A program that gave a handler away keeps its code, as before.

What a host must not do, and the page says it now: free a program before its coroutines, or call a C function pointer that the script gave away after `fledge_free`. The first read freed memory before this change too.

The test in tests/embed_script.sh compiles and frees 440 programs and then asks a server whose program is gone. On main it fails with 22 MB more.

Cheers
