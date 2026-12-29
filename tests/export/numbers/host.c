#include "lib.h"
#include <stdio.h>
#include <string.h>

static int errors;
static void count(void *ctx, const char *json) { (void)ctx; (void)json; errors++; }

int main(void) {
    int64_t sum = 0;
    int bad = 0;
    lib_on_error(count, NULL);
    for (int r = 0; r < 3000; r++) {
        const int n = r % 3 == 0 ? 100000 : r % 3 == 1 ? 10 : 5000, wrong = r % 5 == 0;
        int32_t c[2] = { 5, 6 };
        const fl_str t = numbers_text(r % 10);
        sum += numbers_total(n, wrong ? n : 0);
        if (wrong != (lib_error() != NULL)) bad++;
        if (t.len != 8 || memcmp(t.ptr, "number ", 7) || t.ptr[7] != '0' + r % 10) bad++;
        if (!numbers_changed((fl_arr_int){ c, 2 }, n) || c[0] != 5) bad++;
    }
    printf("sum %lld, errors %d, bad %d\n", (long long)sum, errors, bad);
    return 0;
}
