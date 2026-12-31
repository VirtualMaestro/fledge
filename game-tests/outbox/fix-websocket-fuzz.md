# tests/fuzz.sh can fail on Windows because the ports are used up

branch: fix-websocket-fuzz
base: main

Hi Alex,

`tests/fuzz.sh` failed two times in one evening on windows-x64-graphics, with "FAIL websocket fuzz job 1:" and nothing after it, and passed when it ran again.

The fuzzer opens a TCP connection for each input, because Windows has no socketpair. Windows keeps the port of about every second one for two minutes after its end, and it has 16,384 of them. On a Windows runner of GitHub all of them are gone after some 31,000 inputs, 11 to 15 seconds. In the 5 seconds of `fuzz.sh` I counted 16,700 inputs. So a faster machine, or one where something else used ports just before, gets there too. Then `connect` fails, and the fuzzer called `abort()` without a word.

I can not prove that the two failures were this one, as the log says nothing. So the change does two things:

- When no port is left, the fuzzer ends there with the inputs that it did: "fuzz websocket: 30646 inputs (no port left)". If there is none for the first input, it is a failure as before.
- All its messages begin with "FAIL " now, because `run.sh` shows only such lines, and a failed connection or write gives the number of the error. If it was something else, the next log will say more.

Linux and macOS do the same as before.

Cheers
