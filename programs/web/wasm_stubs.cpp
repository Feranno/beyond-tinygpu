// WebAssembly has no CPU affinity; Verilator only uses these to pin threads.
#include <pthread.h>
#include <sched.h>
extern "C" {
int pthread_getaffinity_np(pthread_t, size_t, struct cpu_set_t*) { return 0; }
int pthread_setaffinity_np(pthread_t, size_t, const struct cpu_set_t*) { return 0; }
int sched_getcpu(void) { return 0; }
}
