#include <dlfcn.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdatomic.h>
#include "FXFGVendor.h"

// The build helper binds this development executor to FX 1.10.1's existing DXMT implementation.
static const void *const *table;
static pthread_once_t once = PTHREAD_ONCE_INIT;
static _Atomic uint32_t verifiedABI;

uint32_t fxfg_vendor_verified_abi(void) {
    return atomic_load_explicit(&verifiedABI, memory_order_acquire);
}

uint32_t fxfg_vendor_verified_slots(void) {
    return fxfg_vendor_verified_abi() == 1 ? 147u : 0u;
}

static void openVendor(void) {
    const char *path = getenv("PROTON_FX_FXFG_VENDOR");
    if (!path || path[0] != '/') return;
    void *handle = dlopen(path, RTLD_NOW | RTLD_LOCAL | RTLD_FIRST);
    if (!handle) {
        fprintf(stderr, "FXFG vendor load failed: %s\n", dlerror());
        return;
    }
    uint32_t (*abi)(void) = dlsym(handle, "wmtr_host_abi_version");
    const void *dispatch = dlsym(handle, "wmtr_impl_funcs");
    const void *end = dlsym(handle, "wmtr_impl_wow64_funcs");
    if (abi && abi() == 1 && dispatch && end &&
        (uintptr_t)end == (uintptr_t)dispatch + 147 * sizeof(void *)) {
        table = dispatch;
        atomic_store_explicit(&verifiedABI, 1, memory_order_release);
        fprintf(stderr, "FXFG loaded FX 1.10.1 DXMT dispatch table (ABI 1, 147 slots)\n");
    } else {
        fprintf(stderr, "FXFG vendor dispatch ABI mismatch\n");
        dlclose(handle);
    }
}

__attribute__((visibility("hidden")))
const void *const *fxfg_vendor_table(void) {
    pthread_once(&once, openVendor);
    return table;
}
