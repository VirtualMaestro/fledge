# websocket: text must be UTF-8, 1009 for a message that is too large

branch: fix-websocket-frames

Hi Alex,

I tested the websocket server with frames written by hand. Fragments, masks, pings, opcodes, reserved bits and byte by byte input are all right. Four small differences from RFC 6455 are left:

1. A text message with bytes that aren't UTF-8 is taken. It should close the connection with 1007 (section 8.1).
2. `websocket.send` sends such text as well. This is the one that matters in practice: a browser drops the connection when it gets it, and the program sees only "closed" and no reason. `websocket.send(ws, m)` for a binary message `m` is an easy way to get there.
3. A message over 16 MB closes with 1002 (protocol error). 1009 is the code for "too big", and `receive` said "protocol error" too, which doesn't help to find the reason.
4. The code of a close frame is sent back unchecked, also 1005 or 1006, which must not be in a frame, and a close with one byte is answered as if it had no code. Both are 1002 now.

`send` now fails with `the text is not UTF-8; send_bytes sends any bytes`, and `receive` fails with `the text is not UTF-8` or `the message is larger than 16 MB`. The check reads eight ASCII bytes at a time. Characters split between two fragments are fine, because the whole message is checked.

One thing I left alone: a program can't tell whether a message came as text or as binary. If you want that, I can add it.

Tests: `tests/net/ws_frames.py` with the server that the Node test uses, and one more in `websocket_test.fdg`.

Cheers
