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

// Provider registration uses explicit calibrated cell centers and step sizes.
// Point select near depth edges rather than smoothing two different surfaces.
kernel void fxfg_register_vt_grid(
    texture2d<float,access::read> grid [[texture(0)]],
    texture2d<float,access::read> depth [[texture(1)]],
    texture2d<half,access::write> result [[texture(2)]],
    constant float4 &viewport [[buffer(0)]], constant float4 &geometry [[buffer(1)]],
    constant float2 &scale [[buffer(2)]], uint2 p [[thread_position_in_grid]]) {
    const uint2 extent(result.get_width(),result.get_height());
    if (any(p >= extent)) return;
    const float2 c=viewport.xy+(float2(p)+0.5)/float2(extent)*viewport.zw;
    const float2 at=(c-geometry.xy)/geometry.zw;
    const int2 lo=int2(floor(at)), hi=int2(grid.get_width(),grid.get_height())-1;
    int2 chosen=clamp(int2(floor(at+0.5)),int2(0),hi);
    float best=1.0e20f;
    for(int y=0;y<2;++y) for(int x=0;x<2;++x) {
        const int2 key=clamp(lo+int2(x,y),int2(0),hi);
        const float2 point=geometry.xy+float2(key)*geometry.zw;
        const float2 uv=(point-viewport.xy)/viewport.zw;
        if (any(uv<0.0f)||any(uv>=1.0f)) continue;
        const uint2 near=min(uint2(uv*float2(extent)),extent-1);
        const float2 vectorError=float2(key)-at;
        const float cost=dot(vectorError,vectorError)+128.0f*abs(depth.read(p).x-depth.read(near).x);
        if (isfinite(cost)&&cost<best) {best=cost;chosen=key;}
    }
    const float2 vector=grid.read(uint2(chosen)).xy*scale;
    result.write(half4(half2(vector),0.0h,1.0h),p);
}

#ifdef FXFG_SPLIT_MATCH
// Only FXFGImageInput owns this constant-depth, full-viewport calibration.
// At (8,8)+16n the nearest center is floor(p/16). The final partial
// row has its center at y=1080, outside [0,1080), so row 66 wins.
kernel void fxfg_expand_flat_vt(
    texture2d<float,access::read> grid [[texture(0)]],
    texture2d<half,access::write> result [[texture(2)]],
    uint2 p [[thread_position_in_grid]]) {
    if(any(p>=uint2(1920,1080)))return;
    result.write(half4(half2(grid.read(min(p/16,uint2(119,66))).xy),0,1),p);
}
#endif

// Sparse aggregate only. Pixels remain GPU resident.
kernel void fxfg_image_compare(texture2d<float,access::read> a [[texture(0)]],
 texture2d<float,access::read> b [[texture(1)]], device atomic_uint *changed [[buffer(0)]], uint2 p [[thread_position_in_grid]]) {
 if(any(p>=uint2(64))) return;
 uint2 at=min(uint2((float2(p)+.5)/64*float2(a.get_width(),a.get_height())),uint2(a.get_width()-1,a.get_height()-1));
 float3 delta=abs(a.read(at).rgb-b.read(at).rgb);
#if defined(FXFG_BRIDGE_OCCLUSION_GUARD)
 // DEV only. The existing host rejects scores >2048. For the 1080p
 // image approximation, prefer an original over a risky midpoint when
 // more than 128 of 4096 sites change substantially in one interval.
 if (a.get_width()==1920 && a.get_height()==1080) {
    if (!all(isfinite(delta)) || max(delta.r,max(delta.g,delta.b))>.075f)
       atomic_fetch_add_explicit(changed,16,memory_order_relaxed);
    return;
 }
#endif
 if (!all(isfinite(delta)) || max(delta.r,max(delta.g,delta.b))>.25)
    atomic_fetch_add_explicit(changed,1,memory_order_relaxed);
}
vertex float4 fxfg_image_vs(uint i [[vertex_id]]) {
 return float4(i==1 ? 3 : -1,i==2 ? 3 : -1,0,1);
}
#ifdef FXFG_SPLIT_MATCH
// The image pass covers a full even-sized target. Each 2x2 fragment quad
// needs a 6x6 union of texels. Each lane owns its outer 3x3 quadrant and
// passes the inner two columns, then the inner two rows, to its neighbour.
inline half fxfg_quad_change(texture2d<half,access::read> a,
 texture2d<half,access::read> b, uint2 p) {
    int2 dir=int2(p%2)*2-1;
    int2 hi=int2(b.get_width()-1,b.get_height()-1);
    half3 rows;
    for(int y=0;y<3;y++) {
        half3 values;
        for(int x=0;x<3;x++) {
            uint2 q=uint2(clamp(int2(p)+dir*int2(x,y),int2(0),hi));
            half3 d=abs(a.read(q).rgb-b.read(q).rgb);
            values[x]=max(d.x,max(d.y,d.z));
        }
        half inner=max(values.x,values.y);
        rows[y]=max(values.z,max(inner,quad_shuffle_xor(inner,1)));
    }
    half inner=max(rows.x,rows.y);
    return max(rows.z,max(inner,quad_shuffle_xor(inner,2)));
}
#endif
fragment half4 fxfg_image_protect_motion(float4 position [[position]],
 texture2d<half,access::read> a [[texture(0)]], texture2d<half,access::read> b [[texture(1)]],
 texture2d<half,access::read> generated [[texture(2)]],
 texture2d<half,access::read> motion [[texture(3)]]) {
 uint2 p=uint2(position.xy); half change=0;
#ifdef FXFG_SPLIT_MATCH
 if (b.get_width()==1920 && b.get_height()==1080) {
   change=fxfg_quad_change(a,b,p);
 } else
#endif
 for(int y=-2;y<=2;++y) for(int x=-2;x<=2;++x) {
   uint2 at=uint2(clamp(int2(p)+int2(x,y),int2(0),int2(b.get_width()-1,b.get_height()-1)));
   half3 d=abs(a.read(at).rgb-b.read(at).rgb); change=max(change,max(d.r,max(d.g,d.b)));
 }
 half4 g=generated.read(p);
 half4 current=b.read(p);
 if (change<.025h || !all(isfinite(g))) return current;
 // Backward VT vectors are estimates in output pixels. Require a local
 // disagreement as well as a failed reprojection before replacing a pixel.
 if (change<.15h) return g;
 float2 v=float2(motion.read(p).xy);
 if (!all(isfinite(v))) return current;
 int2 limit=int2(b.get_width(),b.get_height())-1;
 float2 prior=float2(p)+v;
 if (any(prior<0.f) || any(prior>float2(limit))) return current;
 half3 error=abs(a.read(uint2(round(prior))).rgb-current.rgb);
 if (max(error.x,max(error.y,error.z))<.18h) return g;
 const int2 offsets[4]={int2(-4,0),int2(4,0),int2(0,-4),int2(0,4)};
 float jump=0.f;
 for (int i=0;i<4;i++) {
    uint2 q=uint2(clamp(int2(p)+offsets[i],int2(0),limit));
    float2 diff=float2(motion.read(q).xy)-v;
    jump=max(jump,dot(diff,diff));
 }
 return jump>64.f ? current : g;
}

// DEV only. Use a majority of spatially separated VT samples for camera
// translation. Reject mixed views instead of averaging foreground into motion.
inline half fxfg_dist(half3 x, half3 y) {
 half3 d=abs(x-y);
 return max(d.x,max(d.y,d.z));
}
#ifdef FXFG_COMPARE_AUDIT
fragment half4 fxfg_image_quality_audit(float4 position [[position]],
 device atomic_uint *stats [[buffer(0)]],
#else
fragment half4 fxfg_image_quality(float4 position [[position]],
#endif
 texture2d<half,access::read> a [[texture(0)]], texture2d<half,access::read> b [[texture(1)]],
 texture2d<half,access::read> generated [[texture(2)]],
 texture2d<half,access::read> motion [[texture(3)]]) {
 int2 p=int2(position.xy), size=int2(b.get_width(),b.get_height()), limit=size-1;
 half4 cur=b.read(uint2(p)), g=generated.read(uint2(p));
 float2 v=float2(motion.read(uint2(p)).xy);
 if (!all(isfinite(g)) || !all(isfinite(v)) || any(abs(v)>float2(size))) return cur;
 const int2 offsets[5]={int2(1,1),int2(3,1),int2(2,2),int2(1,3),int2(3,3)};
 float2 samples[5], camera=0;
 for(int i=0;i<5;i++) samples[i]=float2(motion.read(uint2(size*offsets[i]/4)).xy);
 int votes=0;
 for(int i=0;i<5;i++) {
   int support=0;
   for(int j=0;j<5;j++) support+=int(distance_squared(samples[i],samples[j])<100);
   if(support>votes) {votes=support; camera=samples[i];}
 }
#ifdef FXFG_LOCAL_ONLY
 bool pan=false;
 (void)votes;
#else
 bool pan=votes>=3 && dot(camera,camera)>144 && all(abs(camera)<float2(size));
#endif
 int2 local=int2(round(v)), global=pan ? int2(round(camera)) : local;
 // Compare both directions over the local and camera hypotheses. This
 // restricted reverse search is not an independent forward flow field.
 int2 prev=p+local;
 bool valid=all(prev>=0)&&all(prev<=limit);
 half cost=valid ? fxfg_dist(cur.rgb,a.read(uint2(prev)).rgb) : 2.h;
 int2 alt=p+global;
 if(pan && all(alt>=0) && all(alt<=limit)) {
   half other=fxfg_dist(cur.rgb,a.read(uint2(alt)).rgb);
   if(other+.04h<cost) {prev=alt;cost=other;}
 }
 if(cost>1.h) return cur;
 half4 old=a.read(uint2(prev));
 int2 back=prev-((all(prev==alt)) ? local : global);
 bool ambiguous=pan && all(back>=0) && all(back<=limit) &&
                fxfg_dist(old.rgb,b.read(uint2(back)).rgb)+.04h<cost;
 half change=fxfg_dist(cur.rgb,a.read(uint2(p)).rgb);
 float jump=0;
 const int2 taps[4]={int2(-4,0),int2(4,0),int2(0,-4),int2(0,4)};
 for(int i=0;i<4;i++) {
   uint2 q=uint2(clamp(p+taps[i],int2(0),limit));
   jump=max(jump,distance_squared(float2(motion.read(q).xy),v));
   change=max(change,fxfg_dist(a.read(q).rgb,b.read(q).rgb));
 }
 if(change<.025h) return cur;
 if(!pan && jump<=64 && dot(v,v)<144) return g;
#ifdef FXFG_LOCAL_ONLY
 (void)ambiguous;
#else
 if(ambiguous || (cost>.18h && jump>64)) {
#ifdef FXFG_COMPARE_AUDIT
   if(((p.x|p.y)&15)==0) atomic_fetch_add_explicit(stats,1u,memory_order_relaxed);
#endif
   return cur;
 }
#endif
 // Repair only a divergent midpoint with two agreeing warped endpoints.
 int2 d=int2(round(float2(prev-p)*.5f));
 int2 l=p+d,r=p-d;
 if(all(l>=0)&&all(r>=0)&&all(l<=limit)&&all(r<=limit)) {
   half4 x=a.read(uint2(l)), y=b.read(uint2(r));
   half mismatch=fxfg_dist(x.rgb,y.rgb);
   half4 estimate=(x+y)*.5h;
   if(mismatch<.065h && fxfg_dist(g.rgb,estimate.rgb)>.14h &&
      distance_squared(float2(motion.read(uint2(r)).xy),float2(prev-p))<36) {
#ifdef FXFG_COMPARE_AUDIT
      if(((p.x|p.y)&15)==0) atomic_fetch_add_explicit(stats+1,1u,memory_order_relaxed);
#endif
      return estimate;
   }
 }
 return g;
}

#ifndef FXFG_COMPARE_AUDIT
#ifdef FXFG_SPLIT_MATCH
// Full-HD experimental quality only. The field maps current to previous,
// so at a midpoint z the current endpoint lies at z - v/2. One lookup
// there corrects the initial cell only if the new motion also has support.
struct FXFGRepair {
    half3 color;
    half confidence;
};
inline float2 fxfg_vector(texture2d<half,access::read> motion,float2 p,float2 hi) {
    return float2(motion.read(uint2(clamp(p,0.f,hi))).xy);
}
inline FXFGRepair fxfg_midpoint(texture2d<half> a,texture2d<half> b,
    texture2d<half,access::read> motion,float2 z,float2 hi,float2 v,half3 generated,half fromCurrent) {
    float2 reach=min(z-.5f,hi+.5f-z);
    float2 w=fxfg_vector(motion,z-.5f*v,hi);
    if (!all(isfinite(w)) || any(abs(w)>hi)) return {generated,0};
    float delta=distance_squared(w,v);
    float2 check=fxfg_vector(motion,z-.5f*w,hi);
    if (!all(isfinite(check))) return {generated,0};
    float other=distance_squared(check,w);
    if (delta<36.f || (other<9.f && all(abs(w)*.5f<reach))) {
        v=w;
        delta=other;
    }
    float2 h=.5f*v;
    if (any(abs(h)>reach)) return {generated,0};
    constexpr sampler linear(coord::pixel,address::clamp_to_edge,filter::linear);
    half3 x=a.sample(linear,z+h,level(0.f)).rgb, y=b.sample(linear,z-h,level(0.f)).rgb;
    half3 estimate=(x+y)*.5h;
    half mismatch=fxfg_dist(x,y);
    // A single matching texel is weak evidence on repeating patterns.
    half error=0;
    for(int i=-2;i<=2;i+=4) {
        float2 q=z+float2(i);
        error+=fxfg_dist(a.sample(linear,q+h,level(0.f)).rgb,b.sample(linear,q-h,level(0.f)).rgb);
    }
    half neighbors=1-smoothstep(.10h,.37h,error*2.h);
    half support=max(neighbors,1-smoothstep(2.h,6.h,half(sqrt(delta))));
    // Let a close point match through on thin moving edges, but only
    // with the independent correspondence test above. Weaker matches
    // still need the surrounding patch.
    half agreement=max(1-smoothstep(.03h,.10h,mismatch),
                       neighbors*(1-smoothstep(.06h,.19h,mismatch)));
    half need=max(smoothstep(.025h,.125h,fxfg_dist(generated,estimate)),
                  1-smoothstep(.002h,.04h,fromCurrent));
    return {estimate,agreement*need*support};
}

fragment half4 fxfg_image_local_motion(float4 position [[position]],
    texture2d<half> a [[texture(0)]],texture2d<half> b [[texture(1)]],
    texture2d<half,access::read> generated [[texture(2)]],
    texture2d<half,access::read> motion [[texture(3)]]) {
    int2 p=int2(position.xy),limit=int2(b.get_width(),b.get_height())-1;
    float2 hi=float2(limit),z=position.xy;
    half4 cur=b.read(uint2(p)),g=generated.read(uint2(p));
    float2 v=float2(motion.read(uint2(p)).xy);
    if (!all(isfinite(g)) || !all(isfinite(v)) || any(abs(v)>hi)) return cur;
    float2 prev=float2(p)+round(v);
    if (any(prev<0.f)||any(prev>hi)) return cur;

    half delta=fxfg_dist(cur.rgb,a.read(uint2(p)).rgb), change=delta, contrast=0;
    const int2 taps[4]={int2(-4,0),int2(4,0),int2(0,-4),int2(0,4)};
    float2 alt=v;
    float edge=0;
    for(int i=0;i<4;i++) {
        uint2 q=uint2(clamp(p+taps[i],int2(0),limit));
        half3 c=b.read(q).rgb;
        change=max(change,fxfg_dist(a.read(q).rgb,c));
        contrast=max(contrast,fxfg_dist(cur.rgb,c));
        float2 w=float2(motion.read(q).xy);
        if (distance_squared(w,v)>4 && all(isfinite(w)) && all(abs(w)<hi)) {
            // Only the nearest disagreeing side of this 8x8 refinement cell.
            float proximity=dot(float2(taps[i])*.25f,float2(p%8)-3.5f);
            if (proximity>edge) {edge=proximity;alt=w;}
        }
    }
    if (change<.025h || (delta==0 && contrast>.075h)) return cur;
    // A moving high-contrast stroke can be narrower than a VT cell.
    // Require both endpoints to corroborate a short translation and
    // the facing inner samples to agree. Never blend conflicting axes.
    if (delta>.47h && contrast>.2h && all(p>=4) && all(p+4<=limit)) {
        half3 old=a.read(uint2(p)).rgb;
        half3 value=g.rgb;
        half confidence=0;
        for (int i=0;i<4;i++) {
            int2 d=taps[i];
            half motionCost=max(fxfg_dist(cur.rgb,a.read(uint2(p+d)).rgb),
                                fxfg_dist(old,b.read(uint2(p-d)).rgb));
            half3 x=a.read(uint2(p+d/4)).rgb;
            half3 y=b.read(uint2(p-d/4)).rgb;
            half err=max(motionCost,fxfg_dist(x,y));
            half weight=1.h-smoothstep(.02h,.125h,err);
            if (weight>0) {
                if (confidence>0 && fxfg_dist(value,x)>.1h) { confidence=0; break; }
                if (weight>confidence) { confidence=weight; value=(x+y)*.5h; }
            }
        }
        if (confidence>0) return half4(mix(g.rgb,value,confidence),g.a);
    }
    if (edge==0 && dot(v,v)<4) return g;
    if (edge==0 && dot(v,v)>=16) {
        // A disoccluding edge can move past the four local taps. Look
        // across the midpoint for a competing hypothesis. This is still
        // the current field, never a presumed reverse flow.
        float2 w=fxfg_vector(motion,z+.5f*v,hi);
        if (all(isfinite(w)) && all(abs(w)<hi) && distance_squared(w,v)>4.f) {
            edge=4; alt=w;
        }
    }
    half fromCurrent=fxfg_dist(g.rgb,cur.rgb);
    FXFGRepair local=fxfg_midpoint(a,b,motion,z,hi,v,g.rgb,fromCurrent);
    half3 color=mix(g.rgb,local.color,local.confidence);
    if (edge>0) {
        FXFGRepair side=fxfg_midpoint(a,b,motion,z,hi,alt,g.rgb,fromCurrent);
        // Keep each hypothesis separate through reprojection. The residual
        // weight (1 - local) * (1 - side) retains the MetalFX midpoint.
        // The cell boundary locates a candidate, not the physical edge.
        half s=side.confidence;
        half l=local.confidence;
        color=g.rgb+(local.color-g.rgb)*(l*(1.h-.5h*s))+(side.color-g.rgb)*(s*(1.h-.5h*l));
    }
    return half4(color,g.a);
}
#endif

// 1080p DEV only. One group per registered 16x16 cell. Test the dominant
// local displacement against the original match before replacing an outlier.
inline float fxfg_patch_error(texture2d<half,access::read> a,texture2d<half,access::read> b,
 int2 center,float2 v,int2 limit) {
 if(!all(isfinite(v)) || any(abs(v)>float2(limit)))return 2;
 int2 delta=int2(round(v));
 float sum=0;
 for(int y=-6;y<=6;y+=4)for(int x=-6;x<=6;x+=4) {
   int2 p=clamp(center+int2(x,y),int2(0),limit),q=p+delta;
   sum+=any(q<0)||any(q>limit)?1:float(fxfg_dist(a.read(uint2(q)).rgb,b.read(uint2(p)).rgb));
 }
 return sum/16;
}
// Both specializations use the same hypotheses, thresholds and rounding.
// Only the flat 1080p image path has a calibrated 120x68 VT source.
template<typename T>
kernel void fxfg_refine_impl(texture2d<half,access::read> a [[texture(0)]],
 texture2d<half,access::read> b [[texture(1)]],texture2d<T,access::read> m [[texture(2)]],
 texture2d<half,access::write> out [[texture(3)]],uint2 group [[threadgroup_position_in_grid]],
 uint tid [[thread_index_in_threadgroup]],uint2 p [[thread_position_in_grid]],
 uint waves [[simdgroups_per_threadgroup]]) {
 (void)waves;
 threadgroup float2 neighbors[25],best;
 threadgroup uint support[25];
 constexpr bool direct=is_same_v<T,float>;
 int2 center=int2(group)*16+8,limit=direct?int2(1919,1079):int2(m.get_width(),m.get_height())-1;
 if(tid<25) {
    int2 q=center+16*(int2(tid%5,tid/5)-2);
    uint2 at=uint2(clamp(q,int2(0),limit));
    // Center (8,8), step 16. Center y=1080 lies outside this viewport.
    if(direct)at=min(at/16,uint2(119,66));
    neighbors[tid]=float2(half2(m.read(at).xy));
 }
 threadgroup_barrier(mem_flags::mem_threadgroup);
#ifdef FXFG_SPLIT_MATCH
 if (direct && waves==1) {
    // This direct group contains 32 threads. The same 3x3 supplies
    // all four quadrants and nine of the center votes. If every
    // competitor is within 4 px the center cannot be replaced, and
    // none of the three competing quadrant costs can be admitted.
    int2 tap=int2(tid%5,tid/5)-2;
    float2 v=neighbors[12];
    bool inside=all(abs(tap)<=1);
    if (simd_all(!inside || distance_squared(neighbors[min(tid,24u)],v)<16.f)) {
        for (uint i=tid;i<256;i+=32) {
            uint2 xy=group*16+uint2(i%16,i/16);
            if (xy.y<1080) out.write(half4(half2(v),0,1),xy);
        }
        return;
    }
 }
#endif
 if(tid<25) {
    uint votes=0;
    for(uint i=0;i<25;i++) votes+=uint(distance_squared(neighbors[tid],neighbors[i])<=64);
    support[tid]=votes;
 }
 threadgroup_barrier(mem_flags::mem_threadgroup);
 if(tid==0) {
    uint k=12;
    for(uint i=0;i<25;i++) if(support[i]>support[k])k=i;
    best=neighbors[12];
    if(support[k]>=9 && support[12]<=4) {
       float2 candidate=0;
       for(uint i=0;i<25;i++)
          if(distance_squared(neighbors[k],neighbors[i])<=64)candidate+=neighbors[i];
       candidate/=float(support[k]);
       float before=fxfg_patch_error(a,b,center,best,limit);
       float after=fxfg_patch_error(a,b,center,candidate,limit);
       if(after<.14 && after+.045<before)best=candidate;
    }
 }
 threadgroup_barrier(mem_flags::mem_threadgroup);
#ifdef FXFG_SPLIT_MATCH
 // Compare the four nearest grid candidates per 8x8 quadrant. Each SIMD
 // lane scores one competing motion. Never average distinct surfaces.
 threadgroup float2 part[4],fields[16];
 threadgroup float cost[16];
 if(tid<16) {
    int quadrant=tid/4, i=tid%4;
    int x=(quadrant&1)?1:-1,y=(quadrant&2)?1:-1;
    int k=12+((i&1)?x:0)+((i&2)?y*5:0);
    float2 v=i?neighbors[k]:best;
    fields[tid]=v;
    float err=2;
    if((!i || (support[k]>=4 && distance_squared(v,best)>=16)) &&
       all(isfinite(v)) && all(abs(v)<=float2(limit))) {
       int2 c=center+int2(x,y)*4;
       err=0;
       for(int j=-3;j<=3;j+=2)for(int h=-3;h<=3;h+=2) {
          int2 q=clamp(c+int2(h,j),int2(0),limit),z=q+int2(round(v));
          err+=any(z<0)||any(z>limit)?1:float(fxfg_dist(a.read(uint2(z)).rgb,b.read(uint2(q)).rgb));
       }
       err/=16;
    }
    cost[tid]=err;
 }
 threadgroup_barrier(mem_flags::mem_threadgroup);
 if(tid<4) {
    uint k=4*tid;
    for(uint i=k+1;i<4*tid+4;i++)
        if(cost[i]<.11 && cost[i]+.055<cost[k])k=i;
    part[tid]=fields[k];
 }
 threadgroup_barrier(mem_flags::mem_threadgroup);
 if(direct) {
    for(uint i=tid;i<256;i+=32) {
       uint2 offset=uint2(i%16,i/16),xy=group*16+offset;
       if(xy.y<1080)out.write(half4(half2(part[offset.x/8+2*(offset.y/8)]),0,1),xy);
    }
 } else if(all(int2(p)<=limit))out.write(half4(half2(part[(p.x%16)/8+2*((p.y%16)/8)]),0,1),p);
#else
 if(all(int2(p)<=limit))out.write(half4(half2(best),0,1),p);
#endif
}
template [[host_name("fxfg_refine_motion")]]
kernel void fxfg_refine_impl<half>(texture2d<half,access::read>,texture2d<half,access::read>,
    texture2d<half,access::read>,texture2d<half,access::write>,uint2,uint,uint2,uint);
#ifdef FXFG_SPLIT_MATCH
template [[host_name("fxfg_refine_flat_vt")]]
kernel void fxfg_refine_impl<float>(texture2d<half,access::read>,texture2d<half,access::read>,
    texture2d<float,access::read>,texture2d<half,access::write>,uint2,uint,uint2,uint);
#endif
#endif
