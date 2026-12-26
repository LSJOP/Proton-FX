// Offline only. All scene coordinates are pixel indices; t=0 and 1
// are input instants and t=0.5 is the independently rendered reference.
#include <metal_stdlib>
using namespace metal;
float2 turn(float2 p,float a) {
 float2 q=p-float2(960,540);
 return float2(cos(a)*q.x-sin(a)*q.y,sin(a)*q.x+cos(a)*q.y)+float2(960,540);
}
float hashTile(float2 xy) {
 uint2 k=uint2(int2(floor(xy)));
 uint x=k.x*1597334677u+k.y*3812015801u;
 x=(x^(x>>16))*2246822519u;
 return float(x&255u)/255;
}
int surface(float2 p,float t,int scene) {
 if(scene<2)return 0;
 if(p.y<112 && p.x<680)return 2;
 float2 q=p-float2(925+112*t,440);
 return (length(q/float2(162,201))<1 || (q.y>158 && abs(q.x)<min(344.f,142+1.2f*(q.y-158)))) ? 1 : 0;
}
float2 world(float2 p,float t,int s,int obj) {
 if(obj==2)return p;
 if(obj==1)return p-float2(112*t,0);
 if(s==1)return turn(p,-.095*t);
 return p-float2((s==0?96:-80)*t,0);
}
float luminance(float2 p,float t,int s) {
 int obj=surface(p,t,s);
 float2 w=world(p,t,s,obj);
 if(obj==2) {
  // 3x5 bitmap digits, doubled, on a fixed high contrast strip.
  const uint glyphs[4]={0x7b6f,0x2492,0x73e7,0x73cf};
  uint2 u=uint2(p);
  return ((u.y%16)<10 && (u.x%10)<6 &&
   ((glyphs[(u.x/10)%4]>>((u.y%16)/2*3+(u.x%10)/2))&1))?.96:.02;
 }
 if(obj==1)return abs(w.y-412)<14?.88:.08+.14*hashTile(w/15);
 float base=.4*hashTile(w/64)+.26*hashTile(w/15)+.16*hashTile(w/5);
 return fract(w.x/97)<.06 || fract(w.y/149)<.04 ? .98:base;
}
kernel void scene(texture2d<float,access::write> color [[texture(0)]],
 texture2d<float,access::write> truth [[texture(1)]],texture2d<float,access::write> depth [[texture(2)]],
 constant float4 &opt [[buffer(0)]],uint2 p [[thread_position_in_grid]]) {
 int s=int(opt.x);float t=opt.y;
 int obj=surface(float2(p),t,s);
 float2 w=world(float2(p),t,s,obj);
 float2 prior=s==1 ? turn(w,.095*(t-1)):float2(p)+w-world(float2(p),t-1,s,obj);
 float v=luminance(float2(p),t,s);
 color.write(float4(v,v,v,1),p);
 truth.write(float4(prior-float2(p),0,1),p);
 depth.write(float4(opt.z==0?.5:obj==0?.95:.25),p);
}
// Counters: all, edge, flat-region outliers, visibility change, HUD,
// large errors on either side of a 16px boundary, copy mismatch.
kernel void errors(texture2d<float,access::read> ref [[texture(0)]],
 texture2d<float,access::read> img [[texture(1)]],texture2d<float,access::read> prev [[texture(2)]],
 texture2d<float,access::read> cur [[texture(3)]],device atomic_uint *v [[buffer(0)]],
 constant int &s [[buffer(1)]],uint2 p [[thread_position_in_grid]]) {
 if(p.x<2||p.y<2||p.x>=1918||p.y>=1078)return;
 float a=ref.read(p).x,b=img.read(p).x,e=abs(a-b);
 float edge=max(abs(a-ref.read(p+uint2(2,0)).x),abs(a-ref.read(p+uint2(0,2)).x));
 bool flags[7]={true,edge>.2,edge<.04 && min(abs(a-prev.read(p).x),abs(a-cur.read(p).x))<.03,
 surface(float2(p),0,s)!=surface(float2(p),1,s),surface(float2(p),.5,s)==2,
 ((p.x%16)==0 || (p.y%16)==0),((p.x%16)==8 || (p.y%16)==8)};
 for(uint i=0;i<7;i++) if(flags[i]) {
  atomic_fetch_add_explicit(v+i*3,1u,memory_order_relaxed);
  atomic_fetch_add_explicit(v+i*3+1,uint(round(e*255)),memory_order_relaxed);
  if(e>.2)atomic_fetch_add_explicit(v+i*3+2,1u,memory_order_relaxed);
 }
}
kernel void checkMotion(texture2d<float,access::read> ref [[texture(0)]],
 texture2d<float,access::read> vt [[texture(1)]],texture2d<float,access::read> reg [[texture(2)]],
 device atomic_uint *v [[buffer(0)]],uint2 p [[thread_position_in_grid]]) {
 float2 exact=ref.read(p).xy, raw=vt.read(p/16).xy, m=reg.read(p).xy;
 bool center=all(p%16==8);
 float vals[6]={length(m-exact),length(m+exact),length(.5*m-exact),length(m-raw),length(raw-exact),length(2*m-exact)};
 for(uint i=0;i<6;i++)if(i!=4||center) {
  atomic_fetch_add_explicit(v+i*3,1u,memory_order_relaxed);
  atomic_fetch_add_explicit(v+i*3+1,uint(round(min(512.f,vals[i])*2)),memory_order_relaxed);
  if(vals[i]>4) atomic_fetch_add_explicit(v+i*3+2,1u,memory_order_relaxed);
 }
}
