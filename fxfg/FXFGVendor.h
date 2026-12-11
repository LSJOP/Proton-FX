#ifndef FXFGVendor_h
#define FXFGVendor_h

#include <stdint.h>

// Read-only witness. Never initializes, retries, or alters the vendor.
__attribute__((visibility("hidden"))) uint32_t fxfg_vendor_verified_abi(void);
__attribute__((visibility("hidden"))) uint32_t fxfg_vendor_verified_slots(void);

#endif
