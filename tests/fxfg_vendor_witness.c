#include "../fxfg/FXFGVendor.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern const void *const *fxfg_vendor_table(void);
static const void *slots[148];
static uint32_t mockedABI;
static unsigned opens;
static unsigned mockedSlots;
static uint32_t version(void) { return mockedABI; }

void *fxfg_test_dlopen(const char *path, int mode) {
    (void)mode;
    assert(path && !strcmp(path, "/signed/vendor/witness.dylib"));
    ++opens;
    return (void *)slots;
}

void *fxfg_test_dlsym(void *handle, const char *symbol) {
    assert(handle == slots);
    if (!strcmp(symbol, "wmtr_host_abi_version")) return (void *)&version;
    if (!strcmp(symbol, "wmtr_impl_funcs")) return (void *)slots;
    if (!strcmp(symbol, "wmtr_impl_wow64_funcs")) return (void *)(slots + mockedSlots);
    return NULL;
}

int fxfg_test_dlclose(void *handle) {
    assert(handle == slots);
    return 0;
}

int main(int argc, char **argv) {
    assert(argc == 3);
    mockedABI = (uint32_t)atoi(argv[1]);
    mockedSlots = (unsigned)atoi(argv[2]);
    assert(mockedSlots <= 147);
    const int verified = mockedABI == 1 && mockedSlots == 147;
    assert(setenv("PROTON_FX_FXFG_VENDOR", "/signed/vendor/witness.dylib", 1) == 0);
    assert(fxfg_vendor_verified_abi() == 0);
    assert(fxfg_vendor_verified_slots() == 0);
    assert(opens == 0);
    assert(!!fxfg_vendor_table() == verified);
    assert(opens == 1);
    assert(fxfg_vendor_verified_abi() == (verified ? 1u : 0u));
    assert(fxfg_vendor_verified_slots() == (verified ? 147u : 0u));
    puts("FXFG vendor ABI witness passed");
}
