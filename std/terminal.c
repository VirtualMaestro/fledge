// C side of the standard module `terminal` (std/terminal.fdg): size, raw mode and keys. POSIX, and the
// console of Windows 10 and later, which reads and writes the same escape sequences once asked to.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#ifdef _WIN32
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#include <io.h>
#ifndef ENABLE_VIRTUAL_TERMINAL_INPUT
#define ENABLE_VIRTUAL_TERMINAL_INPUT 0x0200
#endif
#ifndef ENABLE_VIRTUAL_TERMINAL_PROCESSING
#define ENABLE_VIRTUAL_TERMINAL_PROCESSING 0x0004
#endif
#else
#include <poll.h>
#include <sys/ioctl.h>
#include <termios.h>
#endif

_Bool fdg_terminal_isatty(int32_t fd) { return isatty(fd) == 1; }

// 0: no colours, 1: colours; -1 until set, then decided by NO_COLOR, FORCE_COLOR and whether stdout is a terminal
static int fdg_terminal_colors = -1;
_Bool fdg_terminal_color_on(void) {
    int on = __atomic_load_n(&fdg_terminal_colors, __ATOMIC_RELAXED);
    if (on < 0) {
        const char *no = getenv("NO_COLOR"), *force = getenv("FORCE_COLOR"), *term = getenv("TERM");
        if (no && *no) on = 0;
        else if (force && *force && strcmp(force, "0") != 0) on = 1;
        else on = isatty(1) && !(term && strcmp(term, "dumb") == 0);
#ifdef _WIN32
        DWORD m; // colours need escape sequences on
        HANDLE o = GetStdHandle(STD_OUTPUT_HANDLE);
        if (on && GetConsoleMode(o, &m)) SetConsoleMode(o, m | ENABLE_VIRTUAL_TERMINAL_PROCESSING);
#endif
        int unset = -1; // what another thread has set meanwhile stays
        if (!__atomic_compare_exchange_n(&fdg_terminal_colors, &unset, on, 0, __ATOMIC_RELAXED, __ATOMIC_RELAXED)) on = unset;
    }
    return on;
}
void fdg_terminal_set_color(_Bool on) { __atomic_store_n(&fdg_terminal_colors, on, __ATOMIC_RELAXED); }

// columns (which 0) or rows (which 1) of the terminal; COLUMNS / LINES, else 80 x 24
int32_t fdg_terminal_size(int32_t which) {
#ifdef _WIN32
    CONSOLE_SCREEN_BUFFER_INFO b;
    if (GetConsoleScreenBufferInfo(GetStdHandle(STD_OUTPUT_HANDLE), &b) || GetConsoleScreenBufferInfo(GetStdHandle(STD_ERROR_HANDLE), &b))
        return which ? b.srWindow.Bottom - b.srWindow.Top + 1 : b.srWindow.Right - b.srWindow.Left + 1;
#else
    struct winsize w;
    for (int fd = 1; fd >= 0; fd = fd == 1 ? 2 : fd == 2 ? 0 : -1) {
        if (ioctl(fd, TIOCGWINSZ, &w) == 0 && w.ws_col > 0 && w.ws_row > 0) return which ? w.ws_row : w.ws_col;
        if (fd == 0) break;
    }
#endif
    const char *e = getenv(which ? "LINES" : "COLUMNS");
    int v = e ? atoi(e) : 0;
    return v > 0 ? v : which ? 24 : 80;
}

// writes s without a line break, after what print wrote before, and flushes
void fdg_terminal_write(const char *s) {
    fputs(s, stdout);
    fflush(stdout);
}

static int fdg_terminal_is_raw = 0, fdg_terminal_hooked = 0;
#ifdef _WIN32
static DWORD fdg_terminal_saved, fdg_terminal_saved_out;
static void fdg_terminal_restore(void) {
    if (fdg_terminal_is_raw) {
        SetConsoleMode(GetStdHandle(STD_INPUT_HANDLE), fdg_terminal_saved);
        SetConsoleMode(GetStdHandle(STD_OUTPUT_HANDLE), fdg_terminal_saved_out);
        fdg_terminal_is_raw = 0;
    }
}
_Bool fdg_terminal_raw(_Bool on) {
    HANDLE in = GetStdHandle(STD_INPUT_HANDLE), out = GetStdHandle(STD_OUTPUT_HANDLE);
    if (!on) { fdg_terminal_restore(); return 1; }
    if (fdg_terminal_is_raw) return 1;
    if (!GetConsoleMode(in, &fdg_terminal_saved)) return 0;
    if (!GetConsoleMode(out, &fdg_terminal_saved_out)) fdg_terminal_saved_out = 0;
    // keys as escape sequences, no line editing, no echo, Ctrl+C as a key
    DWORD m = (fdg_terminal_saved & ~(DWORD)(ENABLE_LINE_INPUT | ENABLE_ECHO_INPUT | ENABLE_PROCESSED_INPUT)) | ENABLE_VIRTUAL_TERMINAL_INPUT;
    if (!SetConsoleMode(in, m)) return 0;
    if (fdg_terminal_saved_out) SetConsoleMode(out, fdg_terminal_saved_out | ENABLE_VIRTUAL_TERMINAL_PROCESSING);
    fdg_terminal_is_raw = 1;
    if (!fdg_terminal_hooked) { atexit(fdg_terminal_restore); fdg_terminal_hooked = 1; }
    return 1;
}
#else
static struct termios fdg_terminal_saved;
static void fdg_terminal_restore(void) {
    if (fdg_terminal_is_raw) {
        tcsetattr(0, TCSAFLUSH, &fdg_terminal_saved);
        fdg_terminal_is_raw = 0;
    }
}
// raw mode of standard input: every key at once, no echo, no signals from Ctrl+C; undone at exit
_Bool fdg_terminal_raw(_Bool on) {
    if (!isatty(0)) return 0;
    if (!on) { fdg_terminal_restore(); return 1; }
    if (fdg_terminal_is_raw) return 1;
    if (tcgetattr(0, &fdg_terminal_saved) != 0) return 0;
    struct termios t = fdg_terminal_saved;
    t.c_iflag &= ~(tcflag_t)(BRKINT | ICRNL | INPCK | ISTRIP | IXON);
    t.c_lflag &= ~(tcflag_t)(ECHO | ICANON | IEXTEN | ISIG);
    t.c_cflag |= CS8;
    t.c_cc[VMIN] = 1;
    t.c_cc[VTIME] = 0;
    if (tcsetattr(0, TCSAFLUSH, &t) != 0) return 0;
    fdg_terminal_is_raw = 1;
    if (!fdg_terminal_hooked) { atexit(fdg_terminal_restore); fdg_terminal_hooked = 1; }
    return 1;
}
#endif

// One byte of standard input within ms milliseconds (ms < 0: wait); -1 at the end, -2 on timeout.
static unsigned char fdg_terminal_buf[256];
static int fdg_terminal_have = 0, fdg_terminal_at = 0;
static int fdg_terminal_byte(int ms) {
    if (fdg_terminal_at < fdg_terminal_have) return fdg_terminal_buf[fdg_terminal_at++];
#ifdef _WIN32
    HANDLE in = GetStdHandle(STD_INPUT_HANDLE);
    DWORD m;
    if (GetConsoleMode(in, &m)) { // a console: wait for input that has characters; other events are dropped
        DWORD start = GetTickCount();
        for (;;) {
            DWORD left = ms < 0 ? INFINITE : (DWORD)ms - (GetTickCount() - start);
            if (ms >= 0 && (int)left < 0) return -2;
            DWORD r = WaitForSingleObject(in, left);
            if (r == WAIT_TIMEOUT) return -2;
            if (r != WAIT_OBJECT_0) return -1;
            INPUT_RECORD e;
            DWORD k = 0;
            if (!PeekConsoleInputW(in, &e, 1, &k) || k == 0) continue;
            if (e.EventType == KEY_EVENT && e.Event.KeyEvent.bKeyDown && e.Event.KeyEvent.uChar.UnicodeChar) break;
            ReadConsoleInputW(in, &e, 1, &k);
        }
        // UTF-8 bytes of one character
        wchar_t w[2];
        DWORD k = 0;
        if (!ReadConsoleW(in, w, 1, &k, 0) || k == 0) return -1;
        int n = WideCharToMultiByte(CP_UTF8, 0, w, 1, (char *)fdg_terminal_buf, sizeof fdg_terminal_buf, 0, 0);
        if (n <= 0) return -1;
        fdg_terminal_have = n;
        fdg_terminal_at = 1;
        return fdg_terminal_buf[0];
    }
#else
    struct pollfd p = { 0, POLLIN, 0 };
    int r = poll(&p, 1, ms < 0 ? -1 : ms);
    if (r == 0) return -2;
    if (r < 0) return -1;
#endif
    ssize_t n = read(0, fdg_terminal_buf, sizeof fdg_terminal_buf);
    if (n <= 0) return -1;
    fdg_terminal_have = (int)n;
    fdg_terminal_at = 1;
    return fdg_terminal_buf[0];
}

static _Thread_local char fdg_terminal_name[24];
static const char *fdg_terminal_tilde(int n) {
    static const char *const names[] = { [1] = "home", [2] = "insert", [3] = "delete", [4] = "end", [5] = "pageup", [6] = "pagedown",
        [7] = "home", [8] = "end", [11] = "f1", [12] = "f2", [13] = "f3", [14] = "f4", [15] = "f5", [17] = "f6", [18] = "f7", [19] = "f8",
        [20] = "f9", [21] = "f10", [23] = "f11", [24] = "f12" };
    return n < (int)(sizeof names / sizeof *names) && names[n] ? names[n] : "unknown";
}
// The key of the sign that ends ESC O or ESC [.
static const char *fdg_terminal_letter(int c) {
    switch (c) {
    case 'A': return "up";
    case 'B': return "down";
    case 'C': return "right";
    case 'D': return "left";
    case 'H': return "home";
    case 'F': return "end";
    case 'P': return "f1";
    case 'Q': return "f2";
    case 'R': return "f3";
    case 'S': return "f4";
    case 'Z': return "shift+tab";
    }
    return "unknown";
}
// The key that starts with the byte c, which is no ESC, after what `o`, a place in fdg_terminal_name, holds before it.
static const char *fdg_terminal_plain(int c, char *o) {
    const char *name = c == 13 || c == 10 ? "enter" : c == 9 ? "tab" : c == 127 || c == 8 ? "backspace" : c == 32 ? "space" : 0;
    if (name) strcpy(o, name);
    else if (c == 0 || c > 26 && c < 32) strcpy(fdg_terminal_name, "unknown"); // Ctrl with a sign, not a letter
    else if (c < 32) {
        memcpy(o, "ctrl+", 5);
        o[5] = (char)('a' + c - 1);
        o[6] = 0;
    } else { // one UTF-8 character
        int len = c >= 0xF0 ? 4 : c >= 0xE0 ? 3 : c >= 0xC0 ? 2 : 1, k = 1;
        o[0] = (char)c;
        for (; k < len; k++) {
            int d = fdg_terminal_byte(30);
            if (d < 0) break;
            o[k] = (char)d;
        }
        o[k] = 0;
    }
    return fdg_terminal_name;
}
// the next key as a name: "a", "A", "é", "enter", "up", "ctrl+c", "alt+a", ...; "" when none came within ms; "eof" at the
// end of input. A terminal sends Alt and a key as ESC and the key at once; an ESC with nothing behind it is Escape.
const char *fdg_terminal_key(int32_t ms) {
    int c = fdg_terminal_byte(ms);
    if (c == -2) return "";
    if (c == -1) return "eof";
    if (c != 27) return fdg_terminal_plain(c, fdg_terminal_name);
    int d = fdg_terminal_byte(30);
    if (d < 0) return "escape";
    if (d == 27) { // the next key starts there
        fdg_terminal_at--;
        return "escape";
    }
    memcpy(fdg_terminal_name, "alt+", 4);
    if (d != 'O' && d != '[') return fdg_terminal_plain(d, fdg_terminal_name + 4);
    int e = fdg_terminal_byte(30);
    if (e < 0) return fdg_terminal_plain(d, fdg_terminal_name + 4);
    if (d == 'O') return fdg_terminal_letter(e);
    if (e == '[') { // F1 to F5 of the Linux console
        static const char *const keys[] = { "f1", "f2", "f3", "f4", "f5" };
        e = fdg_terminal_byte(30);
        return e >= 'A' && e <= 'E' ? keys[e - 'A'] : "unknown";
    }
    int n = 0; // the first number; those after it say which of Shift, Alt and Ctrl is held
    for (; e >= '0' && e <= '9'; e = fdg_terminal_byte(30)) n = n < 100 ? n * 10 + (e - '0') : n;
    while (e >= 0 && e < 64) e = fdg_terminal_byte(30);
    return e == '~' ? fdg_terminal_tilde(n) : fdg_terminal_letter(e);
}

// The text of terminal.progress: "[====      ]  40%", the bar `width` cells wide.
const char *fdg_terminal_progress(int64_t done, int64_t total, int32_t width) {
    static _Thread_local char *buf;
    static _Thread_local size_t cap;
    double part = 0;
    if (total > 0) {
        part = (double)done / (double)total;
        part = part < 0 ? 0 : part > 1 ? 1 : part;
    }
    int full = (int)(part * width), w = width > 0 ? width : 0;
    if ((size_t)w + 16 > cap) {
        char *b = realloc(buf, (size_t)w + 16);
        if (!b) return "";
        buf = b; cap = (size_t)w + 16;
    }
    buf[0] = '[';
    for (int i = 0; i < w; i++) buf[1 + i] = i < full ? '=' : ' ';
    char *o = buf + 1 + w;
    int pct = (int)(part * 100.0);
    *o++ = ']'; *o++ = ' ';
    *o++ = pct >= 100 ? '0' + pct / 100 : ' ';
    *o++ = pct >= 10 ? '0' + pct / 10 % 10 : ' ';
    *o++ = '0' + pct % 10;
    *o++ = '%'; *o = 0;
    return buf;
}

// The length of the escape code at s (s[0] is ESC, n bytes are left), or 0 when none starts there. One that is cut off
// goes to the end of the text, as a terminal takes it.
static int64_t fdg_terminal_code(const char *s, int64_t n) {
    if (n < 2) return 0;
    int64_t i = 2;
    switch (s[1]) {
    case '[': // colours, cursor: up to a letter or sign from @ to ~
        while (i < n && ((unsigned char)s[i] < 64 || (unsigned char)s[i] > 126)) i++;
        return i < n ? i + 1 : n;
    case ']': case 'P': case '_': case '^': case 'X': // titles, links and other texts: up to BEL or ESC \.
        for (; i < n; i++) {
            if (s[i] == 7) return i + 1;
            if (s[i] == 27) return i + 1 < n && s[i + 1] != '\\' ? i : i + 2 < n ? i + 2 : n; // another ESC ends it too
        }
        return n;
    case '(': case ')': case '*': case '+': case '#': case '%': case ' ': // character sets and the like, with one sign more
        return n > 2 ? 3 : 2;
    case '7': case '8': case '=': case '>': case 'c': case 'D': case 'E': case 'H': case 'M': case '\\':
        return 2;
    }
    return 0;
}
// Whether s[0..n) has escape codes.
_Bool fdg_terminal_codes(const char *s, int64_t n) {
    const char *e = s + n;
    for (const char *p = s; (p = memchr(p, 27, (size_t)(e - p))); p++) if (fdg_terminal_code(p, e - p)) return 1;
    return 0;
}

// s[0..n) without escape codes, for terminal.strip.
char *tn_module_room(int64_t n);
void tn_module_room_end(char *p, int64_t k);
const char *fdg_terminal_strip(const char *s, int64_t n) {
    char *to = tn_module_room(n), *o = to;
    for (int64_t i = 0; i < n;) {
        int64_t k = s[i] == 27 ? fdg_terminal_code(s + i, n - i) : 0;
        if (k) i += k; else *o++ = s[i++];
    }
    tn_module_room_end(to, o - to);
    return to;
}
