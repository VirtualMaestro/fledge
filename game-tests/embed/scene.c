#include <stdio.h>
#include <stdlib.h>
#include "fledge.h"
int main(int argc, char **argv) {
    static char src[1 << 20]; char *err = 0;
    FILE *f = fopen(argv[1], "rb"); src[fread(src, 1, sizeof src - 1, f)] = 0; fclose(f);
    fledge_context *c = fledge_context_new();
    if (fledge_context_jit(c, atoi(argv[2]))) { puts("no jit"); return 2; }
    fledge_allow(c, "all", 0);
    fledge_program *p = fledge_context_compile(c, src, &err);
    if (!p) { puts(err); return 3; }
    fledge_value v;
    if (fledge_call(p, "main", 0, 0, &v, &err)) { puts(err); return 4; }
    fledge_free(p);
    return 0;
}
