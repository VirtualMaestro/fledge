// tests/export.sh: small calls, which free what they made at once, errors among them, and what a call gave stays valid
// during the next one.
#include "geo.h"
#include <stdio.h>
#include <string.h>

int main(void) {
    double xs[3] = { 1, 2, 3 }, sum = 0;
    int errors = 0;
    for (int i = 0; i < 100000; i++) {
        xs[0] = i;
        sum += sum_f64((fl_arr_f64){ xs, 3 }) + add(i, 1);
        if (i % 1000 == 0) {
            item((fl_arr_int){ (int32_t[]){ 7 }, 1 }, 5);
            errors += geo_error() != 0;
        }
    }
    fl_str again = greet(fl_cstr("Bob"));
    fl_arr_int es = evens(100);
    printf("%.0f, %d errors, %.*s, %d\n", sum, errors, (int)again.len, again.ptr, es.ptr[99]);
    printf("%lld\n", (long long)churn(1000, 1));
    es = evens(100);
    fill(es, 3);
    printf("%d\n", es.ptr[99]);
    return 0;
}
