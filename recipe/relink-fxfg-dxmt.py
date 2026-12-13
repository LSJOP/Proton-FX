import shlex,subprocess as sp,sys,pathlib,os
w,b,d,g=map(pathlib.Path,sys.argv[1:])
os.chdir(w/'build/dxmt-pe')
commands=sp.check_output(['ninja','-t','commands','src/d3d11/d3d11.dll'],text=True).splitlines()
for line in commands:
 if 'd3d11_swapchain.cpp.obj' not in line: continue
 cmd=shlex.split(line)
 cmd[0]=str(b/cmd[0])
 for i,arg in enumerate(cmd):
  if arg.startswith('src/d3d11/d3d11.dll.p/d3d11_swapchain.cpp.obj') or arg=='src/d3d11/d3d11.dll':
   cmd[i]=str(d/pathlib.Path(arg).name)
  if arg.startswith('-Wl,--out-implib='):cmd[i]='-Wl,--out-implib='+str(d/'d3d11.dll.a')
 if '-c' in cmd:
  cmd[-1]=str(d/'d3d11_swapchain.cpp')
 sp.run(cmd,check=True)
p=d/'d3d11.dll'
buf=p.read_bytes()
orig=(w/'build/dxmt-pe/src/d3d11/d3d11.dll').read_bytes()
gt=(g/'x86_64-windows/d3d11.dll').read_bytes()
print(buf[64:80],orig[64:80],gt[64:80],len(buf),len(gt),buf==gt)
assert orig[:64]+bytes(16)+orig[80:]==gt
assert buf[64:96]==b'\x0e\x1f\xba\x0e\x00\xb4\t\xcd!\xb8\x01L\xcd!This program canno'
p.write_bytes(buf[:64]+bytes(32)+buf[96:])
