# fledge bind: overloads, text results, x64 types

branch: fix-bind-overloads

Hi Alex,

I bound random names of Windows.Win32.winmd with `fledge bind`, checked the Fledge file and compiled the C file, and compared the sizes and offsets of the structs with the headers of mingw. Four things came out:

1. **Methods with the same name.** COM interfaces have overloads, and later versions of an interface often declare a method of the base again. `fledge bind d2d.fdg --winmd PATH ID2D1DeviceContext` wrote `ID2D1DeviceContext_CreateBitmap` twice, so the file didn't compile ("function is already defined"). The same for `IDWriteFactory2`, `IDWriteTextLayout`, `IDWriteFontFace3`, `IDCompositionVisual` and others, so Direct2D and DirectWrite couldn't be used through their newer interfaces. Now the second one is `ID2D1DeviceContext_CreateBitmap2`, the third gets a 3, in the order of the vtable (windows-rs numbers overloads the same way inside one interface). A name stays the same in every interface that inherits the method.

2. **Structs that differ per processor.** `CONTEXT` came out as the ARM one, inside too: 968 bytes with `X0`..`X30`, instead of 1232 bytes with `Rip`. A struct with a union in it refers to that union, and there the first definition in the file was taken, whatever its processor. Now the one for x64 is looked for first everywhere, for DLL functions too.

3. **A function that returns a text**, such as `StrPBrkW`, has the result `str`, but the wrapper returned the pointer: "the returned value must be str, found ptr". It returns a copy of the text now, and "" for null.

4. **An array whose count is a `size_t`**, as in `IModelMethod.Call`: "argument 3 must be u64, found long".

The names in point 1 are the part to look at: if you'd like another scheme than a number at the end, it is one function, `method_names` in `src/bind.rs`. I added a line on it to the table in `spec/bind.md`.

The tests are in `tests/com.sh`, in the part that runs when the metadata is there. The bindings in the repository don't change. I only checked that the results compile and that the layouts agree; I have no Windows here to call Direct2D for real.

Cheers
