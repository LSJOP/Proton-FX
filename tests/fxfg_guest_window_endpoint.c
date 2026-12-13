#include "../fxfg/FXFGGuestWindowEndpoint.h"
#include <assert.h>
#include <stddef.h>

int main(void)
{
    const char *good = "0123456789abcdef0123456789abcdef";
    int pid = -1;
    assert(fxfg_guest_endpoint_request(good, "42", &pid) && pid == 42);
    assert(fxfg_guest_endpoint_request(good, "2147483647", &pid) && pid == 2147483647);
    assert(!fxfg_guest_endpoint_request(good, "2147483648", &pid));
    assert(!fxfg_guest_endpoint_request(good, "+42", &pid));
    assert(!fxfg_guest_endpoint_request(good, "042", &pid));
    assert(!fxfg_guest_endpoint_request(good, "1", &pid));
    assert(!fxfg_guest_endpoint_request(good, "", &pid));
    assert(!fxfg_guest_endpoint_request(good, "42\n", &pid));
    assert(!fxfg_guest_endpoint_request(good, "99999999999999999999", &pid));
    assert(!fxfg_guest_endpoint_request(NULL, "42", &pid));
    assert(!fxfg_guest_endpoint_request("", "42", &pid));
    assert(!fxfg_guest_endpoint_request("../0123456789abcdef0123456789abc", "42", &pid));
    assert(!fxfg_guest_endpoint_request("0123456789abcdef0123456789abcdeF", "42", &pid));
    assert(!fxfg_guest_endpoint_request("0123456789abcdef0123456789abcdef0", "42", &pid));
    assert(fxfg_runtime_parents(1000, 0, 0755, 0, 0755, false));
    assert(!fxfg_runtime_parents(1000, 0, 0775, 0, 0755, true));
    assert(fxfg_runtime_parents(1000, 1000, 0700, 1000, 0700, true));
    assert(!fxfg_runtime_parents(1000, 1000, 0700, 1000, 0700, false));
    assert(!fxfg_runtime_parents(1000, 1000, 0700, 1000, 0710, true));
    assert(!fxfg_runtime_parents(1000, 1000, 0700, 0, 0700, true));
    assert(!fxfg_runtime_parents(1000, 1001, 0700, 1001, 0700, true));
    assert(!fxfg_runtime_parents(0, 0, 0700, 0, 0700, true));
    return 0;
}
