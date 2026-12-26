// Runs a program and writes its peak memory in KB (bytes on macOS) to the file PEAK. Usage: PEAK=FILE peak PROGRAM ARGS ..
// ru_maxrss keeps the size of the process before exec: started from Python, no program shows less than Python's 13 MB.
#include <stdio.h>
#include <stdlib.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>

int main(int n, char **v) {
    int s = 0;
    struct rusage r;
    pid_t p = fork();
    if (!p) execv(v[1], v + 1), _exit(127);
    wait4(p, &s, 0, &r);
    FILE *f = fopen(getenv("PEAK"), "w");
    fprintf(f, "%ld", r.ru_maxrss), fclose(f);
    return WIFEXITED(s) ? WEXITSTATUS(s) : 128 + WTERMSIG(s);
}
