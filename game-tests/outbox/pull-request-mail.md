# mail: names in addresses, long lines, zero bytes

branch: fix-mail

Hi Alex,

I sent messages with `mail` to a small SMTP server and read them with Python's `email`. The plain cases are fine (dots, line breaks in the subject, refused recipients). These are not:

1. An address with a name breaks the envelope. `to: ["Ann <ann@example.com>"]` sends

```
RCPT TO:<Ann <ann@example.com>>
```

   and the same happens to `MAIL FROM` and the Message-ID. The page doesn't say that names are not allowed, and the `From:` line looks right with one, so it is an easy mistake.

2. `to: ["a@example.com, b@example.com"]` gives one recipient, `<a@example.com, b@example.com>`.

3. A body with a zero byte is cut there without an error: `"a\0b"` arrives as `a` and `send` says ok.

4. A long line of the body, a long subject and a long list of recipients go out as one line of any length. RFC 5322 allows 998 bytes, and an encoded word (`=?UTF-8?B?..?=`) at most 75. Servers cut or refuse longer lines.

5. A name or a subject that isn't ASCII: the subject is encoded, the name goes out as raw bytes. A subject that looks like an encoded word (`=?utf-8?B?aGk=?=`) is shown decoded.

6. A `\r` alone in the body stays alone.

What this branch does:

- An address is `a@example.com` or `Name <a@example.com>`, with any characters in the name. The envelope and the Message-ID get only the address, the header gets the name, in quotes or encoded when it needs it.
- Anything else is refused: `write an address as a@example.com or Name <a@example.com>`.
- A zero byte is an error.
- Encoded words are cut at whole characters and put on lines of their own, each recipient is on its own line, and a body with a line of more than 998 bytes goes in base64. Other bodies are sent as before.
- `\r` alone becomes `\r\n`.

Two lines in `spec/modules/mail.md`. The test sends such messages in `tests/net.sh`, and `tests/net/mail_forms.py` reads them back with Python's `email`.

Cheers
