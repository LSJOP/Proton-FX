#include <metal_stdlib>
using namespace metal;

// Pick among the closest four block centers using depth similarity rather
// than interpolating opposing vectors through a depth discontinuity.
// This is a local edge heuristic, not temporal visibility reconstruction.
kernel void fxfg_motion_to_depth(
    texture2d<half, access::read> blocks [[texture(0)]],
    texture2d<half, access::write> motion [[texture(1)]],
    texture2d<float, access::read> depth [[texture(2)]],
    constant float4 &viewport [[buffer(0)]],
    uint2 p [[thread_position_in_grid]]) {
    const uint2 extent(motion.get_width(), motion.get_height());
    if (any(p >= extent)) return;
    const float2 inside = (float2(p) + 0.5f) / float2(extent);
    const float2 color = viewport.xy + inside * viewport.zw;
    const int2 hi = int2(blocks.get_width(), blocks.get_height()) - 1;
    const int2 lo = int2(floor(color / 8.0f - 0.5f));
    int2 chosen = clamp(int2(color / 8.0f), int2(0), hi);
    const float targetDepth = depth.read(p).x;
    float best = 1.0e20f;
    for (int y = 0; y < 2; ++y) {
        for (int x = 0; x < 2; ++x) {
            const int2 b = clamp(lo + int2(x,y), int2(0), hi);
            const float2 center = (float2(b) + 0.5f) * 8.0f;
            const float2 uv = (center - viewport.xy) / viewport.zw;
            if (any(uv < 0.0f) || any(uv >= 1.0f)) continue;
            const uint2 at = min(uint2(uv * float2(extent)), extent - 1);
            const float dz = abs(depth.read(at).x - targetDepth);
            const float2 delta = (center - color) / 8.0f;
            const float cost = dot(delta, delta) + 128.0f * dz;
            if (isfinite(cost) && cost < best) { best = cost; chosen = b; }
        }
    }
    const float2 pixels = float2(blocks.read(uint2(chosen)).xy) * float2(extent) / viewport.zw;
    motion.write(half4(half2(pixels), 0.0h, 0.0h), p);
}

kernel void fxfg_color_luma(
    texture2d<half, access::read> color [[texture(0)]],
    texture2d<half, access::write> luma [[texture(1)]],
    uint2 p [[thread_position_in_grid]]) {
    if (p.x >= luma.get_width() || p.y >= luma.get_height()) return;
    const half value = dot(color.read(p).rgb, half3(0.2126h, 0.7152h, 0.0722h));
    luma.write(half4(value, 0.0h, 0.0h, 1.0h), p);
}

// The explicitly verified single-sample depth aspect; no stencil reads and
// no normalized-to-linear or reversed-Z transformation at this stage.
kernel void fxfg_snapshot_depth32(
    depth2d<float, access::read> source [[texture(0)]],
    texture2d<float, access::write> destination [[texture(1)]],
    uint2 p [[thread_position_in_grid]]) {
    if (p.x >= destination.get_width() || p.y >= destination.get_height()) return;
    destination.write(float4(source.read(p, 0), 0.0f, 0.0f, 1.0f), p);
}
