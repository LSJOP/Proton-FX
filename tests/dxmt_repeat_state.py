"""Exercise the pinned DXMT setters with a minimal context and counted invalidations.

Pass the control and patched d3d11_context_impl.cpp paths, in that order.
This isolates setter semantics from GPU execution and COM lifetime testing.
"""
from pathlib import Path
import subprocess
import sys
import tempfile


def setter(source, name):
    start = source.index("  " + name + "(")
    end = source.index("\n  }", start)
    return "void " + source[start:end + 4].replace(" override {", " {")


fixture = r"""
#include <cassert>
#include <cstdio>
#include <mutex>
#include <utility>
using UINT = unsigned;
using mutex_t = std::mutex;
struct Object { bool valid; };
using ID3D11InputLayout = Object;
using ID3D11DepthStencilState = Object;
using IMTLD3D11InputLayout = Object;
using IMTLD3D11DepthStencilState = Object;
struct Ref {
  Object *p;
  Object *ptr() const { return p; }
  operator Object *() const { return p; }
};
template<class T> Ref com_cast(Object *p) { return {p && p->valid ? p : nullptr}; }
enum class DirtyState { DepthStencilState };
struct Context {
  mutex_t mutex;
  struct {
    struct { Object *InputLayout; } InputAssembler;
    struct { Object *DepthStencilState; UINT StencilRef; } OutputMerger;
  } state_{};
  unsigned invalidations = 0;
  void InvalidateRenderPipeline() { ++invalidations; }
  struct { unsigned marks = 0; void set(DirtyState) { ++marks; } } dirty_state;
  SETTERS
};
int main(int argc, char **) {
  Context c;
  Object a{true}, b{true}, invalid{false};
  for (int i = 0; i < 1000; ++i) {
    c.IASetInputLayout(&a);
    c.OMSetDepthStencilState(&a, 7);
  }
  assert(c.invalidations == (argc == 1 ? 1000 : 1));
  assert(c.dirty_state.marks == c.invalidations);
  printf("1000 repeated binds: %u invalidations, %u depth marks\n",
         c.invalidations, c.dirty_state.marks);
  c.OMSetDepthStencilState(&a, 8);
  assert(c.state_.OutputMerger.StencilRef == 8);
  assert(c.dirty_state.marks == c.invalidations + 1);
  for (Object *p : {&b, &invalid, static_cast<Object *>(nullptr), &a}) {
    c.IASetInputLayout(p);
    c.OMSetDepthStencilState(p, 8);
    Object *expected = p == &invalid ? nullptr : p;
    assert(c.state_.InputAssembler.InputLayout == expected);
    assert(c.state_.OutputMerger.DepthStencilState == expected);
  }
  assert(c.invalidations == (argc == 1 ? 1004 : 4));
  assert(c.dirty_state.marks == c.invalidations + 1);
}
"""

if __name__ == "__main__":
    control, candidate = sys.argv[1:]
    with tempfile.TemporaryDirectory() as directory:
        exe = Path(directory) / "probe"
        for path, args in [(control, []), (candidate, ["patched"])]:
            source = Path(path).read_text()
            methods = "\n".join(setter(source, name) for name in
                                ("IASetInputLayout", "OMSetDepthStencilState"))
            subprocess.run(["c++", "-std=c++17", "-x", "c++", "-", "-o", exe],
                           input=fixture.replace("SETTERS", methods), text=True, check=True)
            subprocess.run([exe, *args], check=True)
