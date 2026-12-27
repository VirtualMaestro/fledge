// peak PROGRAM ARGS...: peak memory of the program in KB and the last word it prints. A small launcher, as the peak of a child
// is never less than what the process that started it had (13 MB for Python)
#include <stdio.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>
int main(int n, char **a) {
    int p[2]; if (n < 2 || pipe(p)) return 1;
    pid_t c = vfork();
    if (!c) { dup2(p[1], 1); close(p[0]); close(p[1]); freopen("/dev/null", "w", stderr); alarm(60); execvp(a[1], a + 1); _exit(127); }
    close(p[1]); static char b[65536], last[4096]; size_t k = 0, r;
    while ((r = read(p[0], b + k, sizeof b - 1 - k)) > 0 && r != (size_t)-1) { k += r; if (k > 32768) { memmove(b, b + k - 4096, 4096); k = 4096; } }
    b[k] = 0; for (char *t = strtok(b, " \t\n"); t; t = strtok(0, " \t\n")) snprintf(last, sizeof last, "%s", t);
    int s; struct rusage u; wait4(c, &s, 0, &u);
    if (s) printf("fail %s\n", last); else printf("%ld %s\n", u.ru_maxrss, last);
}
