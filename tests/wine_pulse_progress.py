"""Exercise Wine's actual capture loop against a scripted PulseAudio stream."""
from pathlib import Path
import subprocess
import sys
import tempfile

source = Path(sys.argv[1]).read_text()
read = source[source.index("static void pulse_read("):source.index("static NTSTATUS pulse_timer_loop(")]
fixture = r"""
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned char BYTE;
typedef struct { long long QuadPart; } LARGE_INTEGER;
typedef int64_t INT64;
typedef struct { struct { void *next; } entry; int discont; long long qpcpos; BYTE data[4]; } ACPacket;
struct pulse_stream {
    int started, packet_free_head, packet_filled_head;
    struct { int format; } ss;
    void *stream;
    BYTE *peek_buffer;
    size_t peek_len, peek_ofs, peek_buffer_len, held_bytes, period_bytes;
};
static ACPacket packet;
static size_t available;
static int peeks, drops, mode;
static BYTE bytes[] = {1,2,3,4,5,6};
#define TRACE(...) ((void)0)
#define min(a,b) ((a)<(b)?(a):(b))
#define pa_stream_readable_size(s) available
#define list_head(x) (&packet)
#define list_tail(x) (&packet)
#define list_remove(x) ((void)0)
#define list_add_tail(x,y) ((void)0)
#define NtQueryPerformanceCounter(s,f) ((s)->QuadPart=1,(f)->QuadPart=1)
#define silence_buffer(fmt,b,n) memset(b,0,n)
#define pa_stream_drop(s) (++drops)
static int pa_stream_peek(void *s, const void **data, size_t *len) {
    assert(++peeks <= 2);
    *data = mode == 3 ? NULL : bytes;
    *len = mode == 4 ? 6 : mode == 3 ? 4 : mode == 2 && peeks == 1 ? 2 : 0;
    return mode == 1 ? -1 : 0;
}
"""
checks = r"""
int main(void) {
    struct pulse_stream s = {.period_bytes=4, .started=1};
    available=(size_t)-1;
    pulse_read(&s);
    assert(!peeks && !s.held_bytes);
    available=4;
    for (mode=0;mode<=4;mode++) {
        peeks=drops=0;
        memset(packet.data,0xcc,4);
        pulse_read(&s);
        assert(peeks == (mode==2 ? 2 : 1));
        assert(drops == (mode>=2));
        assert(packet.discont == (mode<3));
        assert(!memcmp(packet.data,mode==4 ? bytes :
                (const BYTE *)(mode==2 ? "\1\2\0\0" : "\0\0\0\0"),4));
    }
    assert(s.peek_len==2 && !memcmp(s.peek_buffer,bytes+4,2));
    free(s.peek_buffer);
    s.peek_buffer=NULL;
    s.peek_len=0; s.started=0; mode=0; peeks=0;
    pulse_read(&s);
    assert(peeks==1);
}
"""
with tempfile.TemporaryDirectory() as tmp:
    binary = Path(tmp) / "check"
    subprocess.run(["cc", "-std=c11", "-x", "c", "-", "-o", binary],
                   input=fixture + read + checks, text=True, check=True)
    subprocess.run([binary], timeout=3, check=True)
