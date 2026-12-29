#include "lib.h"
#include <stdio.h>
#include <string.h>

static int errors;
static void count(void *ctx, const char *json) { (void)ctx; (void)json; errors++; }
#define N(p, n) (fl_arr_int){ p, n }

int main(void) {
    int bad = 0;
    lib_on_error(count, NULL);
    fl_arr_int last = { 0, 0 };
    int32_t want[7] = { 0 };
    for (int r = 0; r < 20000; r++) {
        int32_t a[3] = { r, 2, 3 }, c[4] = { 1, 1, 1, 1 };
        double b[2] = { 1, 2 };
        Pair d[1] = { { 1, 2 } };
        const int na = r % 4, nc = r % 5, grow = r % 7 == 0 ? 3000 : 0, none = r % 11 == 0;
        const fl_arr_int got = arrays_mix(N(na ? a : NULL, na), fl_cstr(r % 2 ? "ab" : ""), (fl_arr_f64){ r % 3 ? b : NULL, r % 3 ? 2 : 0 }, N(c, nc), (fl_arr_Pair){ none ? NULL : d, 1 }, grow);
        if (last.ptr && memcmp(last.ptr, want, sizeof want)) bad++; /* the result before is still there */
        const int32_t now[7] = { na, r % 2 ? 2 : 0, r % 3 ? 2 : 0, nc + grow, 1, (r % 4 > 0 ? r + 1 : 0) + (na > 1 ? 2 : 0) + (na > 2 ? 3 : 0), nc + (grow ? 2999 * 1500 : 0) };
        if (got.len != 7 || memcmp(got.ptr, now, sizeof now)) bad++;
        last = got;
        memcpy(want, now, sizeof want);
        if (r % 9 == 0) {
            const Pair p = arrays_pair(N(a, 3), r % 2 ? 1 : 5);
            if (r % 2 ? p.x != 1.5 || p.y != 2 || lib_error() : p.x != 0 || p.y != 0 || !lib_error()) bad++;
            last.ptr = NULL;
        }
    }
    int32_t v[2] = { 40, 2 };
    fl_arr_int e = N(v, 2), z = N(NULL, 0);
    if (arrays_many(e, z, e, e, z, e, e, z, e, e, z, e, e, z, e, e, z, e, e, z, e, e, z, e, e, z, e, e, z, e, e, z, e, e, z, e, e, z, e, e, z, e, e, z, e, e, z, e, e, z, e, e, z, e, e, z, e, e, z, e, e, z, e, e, z, e, e, z, e, e) != 134) bad++;
    if (lib_error()) bad++;
    /* a length without memory gives zeros, a negative one is an error */
    (void)arrays_mix(N(v, -1), fl_cstr(""), (fl_arr_f64){ NULL, 0 }, z, (fl_arr_Pair){ NULL, 0 }, 0);
    if (!lib_error()) bad++;
    printf("errors %d, bad %d, filled %d\n", errors, bad, arrays_filled(300));
    return 0;
}
