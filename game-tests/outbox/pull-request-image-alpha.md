# image: `paste` and `resize` darken the edges of transparent pictures

branch: fix-image-alpha

Hi Alex,

a sprite on a transparent sheet gets dark edges:

```
let sheet = image.new(4, 1, 0)
image.paste(sheet, image.new(2, 1, 0xFF000080), 0, 0)
// 0x80000080, should be 0xFF000080
```

`paste` computes the alpha of the result as "over" does, but mixes the colours as if `img` was opaque, so the black of the empty sheet gets into the red. For an opaque `img` it was right.

`resize` averages the colours of transparent pixels like all others. A red figure on nothing, scaled to half, gets a dark red border. The comment in `image.c` says "as Pillow's BILINEAR"; Pillow weighs the colours of RGBA pictures by their alpha.

Now both weigh a colour by how much it covers. Opaque pictures go the same way as before and give the same bytes. Colours stay where the result is fully transparent, and the same size still changes nothing.

I compared 1,200 random pictures with Pillow. On main 163 of them differ by more than 8 of 255 after `resize` (up to 185) and 183 after `paste`; here none. Reading and writing (PNG, BMP, TGA, GIF, PNM, all colour types) was right already.

One test had to change: "resized pictures keep their pixels" has checksums of a picture with random alpha. It uses the same picture without transparency now, with the checksums that main gives for it, so it still guards the vector code. "transparent parts do not darken" is new.

Cheers
