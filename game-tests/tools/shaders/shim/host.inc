#undef uint3
#undef abs
#include <cstdio>
#include <cstdlib>
static void *rd(const char *p, size_t *n) { FILE *f = fopen(p, "rb"); fseek(f, 0, SEEK_END); *n = ftell(f); rewind(f); void *b = malloc(*n); if (fread(b, 1, *n, f) != *n) exit(2); fclose(f); return b; }
int main(int c, char **v) {
	size_t n[4]; void *b[4];
	for (int i = 0; i < 4; i++) b[i] = rd(v[2 + i], &n[i]);
	for (uint i = 0; i < (uint)atoi(v[1]); i++) { uint3 id = {i, 0, 0}; go(id, (int *)b[0], (float *)b[1], (int *)b[2], (float *)b[3]); }
	for (int i = 2; i < 4; i++) { FILE *f = fopen(v[2 + i], "wb"); fwrite(b[i], 1, n[i], f); fclose(f); }
}
