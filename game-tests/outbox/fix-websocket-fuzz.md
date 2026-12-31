# tests/fuzz.sh fails on Windows when the machine is fast

branch: fix-websocket-fuzz
base: main

Hi Alex,

`tests/fuzz.sh` failed two times in one evening on windows-x64-graphics, with "FAIL websocket fuzz job 1:" and nothing after it, and passed when it ran again. It is the test and not std/websocket.c.

The fuzzer opens a TCP connection for each input, because Windows has no socketpair. Windows keeps the port of an ended connection for two minutes, and it has 16,384 of them. In 5 seconds a fast runner tries about as many inputs: I measured 16,704. When no port is left, `connect` fails, and the fuzzer called `abort()` without a word.

Now it ends there, with the number of inputs that it did, and any other failure to make a connection says what it is. Linux and macOS do the same as before.

I ran both versions for 20 seconds on a Windows runner: the old one stops, the new one gives "fuzz websocket: 30646 inputs".

Cheers
