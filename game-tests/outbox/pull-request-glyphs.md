# glyphs: parts at the wrong size, no kerning in many fonts

branch: fix-glyphs

Hi Alex,
I compared `packages/glyphs` with FreeType and HarfBuzz on the 267 fonts of my test machine. Glyphs of characters, widths and plain outlines agree. Three things didn't:

- **Glyphs made of scaled parts** came out too small and in the wrong place. The scale was applied twice: a part at half size was drawn at a quarter, and its move was halved too. You see it in FreeSans, FreeSerif and FreeMono, in accents, small letters and the like. stb_truetype has the same formula, so it probably came from there. Now the matrix is used once, and the move is scaled only if the font asks for it (flag 0x800).
- **Kerning was 0** in many fonts, Inter among them. 51 of the 111 fonts here that have kerning keep some or all of its tables behind an extension with 32-bit offsets (lookup type 9), which `kern` skipped. It also stopped at the first list that knows the left glyph, even when that list says 0 and a second one has the value (Jura, Tektur). Now all 2,300 pairs I tried agree with HarfBuzz.
- In a `cmap` of format 4 a glyph from the list has to be moved by `idDelta`. That was left out. None of my fonts needs it, so this one is only from the specification.

Pictures differ from FreeType by up to 0.35 of a pixel at curves. That is the flatness that `raster` asks for, so I left it.

I also damaged 2,500 font files in random places. None of them stopped the program, as the page promises.

The new tests build small tables by hand and fail on main.

Cheers
