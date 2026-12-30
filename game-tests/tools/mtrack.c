#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <pthread.h>
// live malloc blocks by call stack (frame pointers), dumped at exit
#define N (1<<22)
#define D 9
typedef struct { void *p; size_t n; void *bt[D]; } rec;
static rec *T; static __thread int in; static pthread_mutex_t mu = PTHREAD_MUTEX_INITIALIZER;
static void *(*rm)(size_t); static void (*rf)(void*); static void *(*rr)(void*,size_t); static void *(*rc)(size_t,size_t);
static char boot[1<<16]; static size_t bo;
__attribute__((constructor)) static void ini(void){ if(rm) return; in=1; rm=dlsym(RTLD_NEXT,"malloc"); rf=dlsym(RTLD_NEXT,"free"); rr=dlsym(RTLD_NEXT,"realloc"); rc=dlsym(RTLD_NEXT,"calloc"); T=rc(N,sizeof*T); in=0; }
static void add(void *p,size_t n,void **fp){ if(!p||in||!T) return; pthread_mutex_lock(&mu); size_t h=((uintptr_t)p>>4)*11400714819323198485ull>>42; while(T[h].p&&T[h].p!=(void*)1) h=(h+1)&(N-1); T[h].p=p; T[h].n=n; memset(T[h].bt,0,sizeof T[h].bt);
  for(int i=0;i<D&&fp&&(uintptr_t)fp>0x7f0000000000ull&&!((uintptr_t)fp&7);i++){ T[h].bt[i]=fp[1]; void **q=fp[0]; if(q<=fp||(char*)q-(char*)fp>(1<<20)) break; fp=q; }
  pthread_mutex_unlock(&mu); }
static void del(void *p){ if(!p||in||!T) return; pthread_mutex_lock(&mu); size_t h=((uintptr_t)p>>4)*11400714819323198485ull>>42; while(T[h].p){ if(T[h].p==p){ T[h].p=(void*)1; break; } h=(h+1)&(N-1);} pthread_mutex_unlock(&mu); }
void *malloc(size_t n){ if(!rm){ if(in){ void*p=boot+bo; bo+=(n+15)&~15ul; return p;} ini(); } void*p=rm(n); add(p,n,__builtin_frame_address(0)); return p; }
void *calloc(size_t a,size_t b){ if(!rc){ void*p=boot+bo; bo+=(a*b+15)&~15ul; return p;} void*p=rc(a,b); add(p,a*b,__builtin_frame_address(0)); return p; }
void *realloc(void*o,size_t n){ if(!rr) ini(); del(o); void*p=rr(o,n); add(p,n,__builtin_frame_address(0)); return p; }
void free(void*p){ if((char*)p>=boot&&(char*)p<boot+sizeof boot) return; del(p); if(rf) rf(p); }
__attribute__((destructor)) static void fin(void){ in=1; FILE*f=fopen("live.txt","w"); for(size_t i=0;i<N;i++) if(T[i].p&&T[i].p!=(void*)1){ fprintf(f,"%zu",T[i].n); for(int k=0;k<D;k++) fprintf(f," %lx",(long)T[i].bt[k]); fputc('\n',f);} fclose(f); }
