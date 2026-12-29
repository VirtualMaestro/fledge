#include "lib.h"
#include <stdio.h>

static void *held; // a function value: a pointer to its code, then what it uses (spec/interop.md)
void host_hold(void *f) { held = f; }
static int32_t call(int32_t x) { return (*(int32_t (**)(void *, int32_t))held)(held, x); }

int main(void) {
    int bad = 0;
    for (int r = 0; r < 100; r++) {
        held_start(r);
        if (held_fill(7) != 7 || call(3) != r + 3) bad++;
    }
    printf("bad %d\n", bad);
    return 0;
}
