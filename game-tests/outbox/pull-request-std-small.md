# std: zip.extract into "" wrote to the root of the disk, and three smaller fixes
branch: fix-std-small

Hi Alex,
I went through the changes in std/ of the last two days. The JSON writer, the proxy code, the new zip checks, regex counts and `terminal.strip` held up: about seven million random and built inputs against models in Python, also under ASan, found nothing. Around them I found these:

- `zip.extract("a.zip", "")` wrote the files into `/`, since it joins the folder and the name with `/`. Run as root it really does. Now `""` is the current folder. This one is older than the last changes.
- `reflect.decode` stopped the program with FDG1009 inside its own limit when a struct has many fields: a chain of 10 000 structs with 50 numbers each overflowed the stack in `run`, one with 90 numbers also in a release build. Each field is a variable of the decoder, so a wide struct now counts for more: with 16 fields half of the depth, with 32 a third. Those with fewer fields keep the 10 000.
- `image.get` and `image.set` did not check that `width` and `height` still fit the pixels. The page promises FDG1008, but they gave FDG1001.
- `terminal.key` made up names for the bytes 0 and 28 to 31, such as `ctrl+|`, or `ctrl+` and a control byte. They are "unknown" now, as the page says.

One line of the fs page is new: after `fs.rename` between two hard links of one file both names stay. That is what the system call does, and to remove one of them safely is harder than it looks (`a` and `./a` are the same name).

Each fix has a test: tests/zip_files.sh, tests/ok/reflect_test.fdg, tests/std_errors.sh and tests/terminal.sh.

Cheers
