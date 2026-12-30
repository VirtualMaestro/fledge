"""An int next to a u32 in a shader, one form at a time: the CPU and the GPU must agree.

  int_u32_forms.py FLEDGE VKRUN REPO

REPO is a checkout of Fledge, for tests/shaders/gpu.py. "ok" for each form that agrees.
"""
import os, subprocess, sys, tempfile

F, VK, REPO = map(os.path.abspath, sys.argv[1:4])
os.chdir(tempfile.mkdtemp())
os.mkdir("sg")
forms='''us2[i] = k>>1 ;; us2[i]
us2[i] += k>>1 ;; us2[i]
us2[i] /= k ;; us2[i]
us2[i] %= k-1 ;; us2[i]
us2[i] ^= k ;; us2[i]>>1
us2[i] |= k/3 ;; us2[i]%7
us2[i] <<= k ;; us2[i]
us2[i] >>= k ;; us2[i]
us2[i] -= abs(k) ;; us2[i]
var v = uvec2(u, u) @ v.x += k>>1 ;; v.x
var v = uvec2(u, u) @ v.x = k>>1 ;; v.x>>1
var v = uvec2(u, u) @ v[i&1] = k>>1 ;; v.x>>1
var v = uvec2(u, u) @ v[i&1] ^= k ;; (v.x+v.y)>>1
var v = uvec2(u, u) @ v.y /= k|1 ;; v.y
var v = uvec3(u, k>>1, k/2) ;; (v.x^v.y^v.z)>>1
let v = uvec3(u, 7, 9)*(k>>1) ;; v.y>>1
let v = uvec3(u, 7, 9)/(k|1) ;; v.y
let v = uvec3(u, 7, 9)+k ;; v.y>>3
let v = uvec2(ivec2(k>>1, k)) ;; v.x>>1
let v = ivec2(uvec2(u, u)) ;; v.x+(k>>1)
var a = array(4, u32(0)) @ a[i&3] = k>>1 ;; a[i&3]/3
var a = array(4, u32(0)) @ a[i&3] -= k>>1 ;; a[i&3]/3
var a = array(4, u32(0)) @ a[i&3] = k ;; a[i&3]>>1
var a = array(4, u) @ a[u+(k>>1)&3] = 5 ;; a[1]
atomic_add(us2[i], k>>1) ;; us2[i]>>1
atomic_max(us2[i], u32(k>>1)) ;; us2[i]>>1
var t = u @ if u>(k>>1) { t = 3 } ;; t
var t = u32(0) @ for j in 0..3 { t += (k>>1)*j } ;; t>>1
var t = u32(0) @ for j in 0..int(u&3) { t ^= k-j } ;; t>>1
var t = u @ while t>(k>>1) { t = 0 } ;; t
let f = float(u+(k>>1)) ;; u32(f>1000.0)
let f = float(k/u32(3)) ;; u32(f>1000.0)
let s = It { a: u, b: k } @ let r = s.a+(s.b>>1) ;; r
var s = It { a: u, b: k } @ s.a += s.b>>1 @ s.a ^= s.b ;; s.a>>1
var s = It { a: u, b: k } @ s.a = -k ;; s.a>>1
let r = fu(k>>1)+fi(int(u&15)-9) ;; r>>1
let r = u-(k>u32(5) ? 1 : 0) ;; r
let r = select(u, u32(k), k>>1<u) ;; r
let r = min(u, u32(k))+max(k>>1, k/3) ;; r
let r = u+int(u)/2 ;; r
let r = u+(k>>1>>1) ;; r
let r = u+(i-k)/2*3 ;; r
let r = (u+1)*(k-(k>>1)) ;; r
let r = u+(k&~3)/4 ;; r
let r = -(k>>1)+u ;; r
let r = ~(k>>1)&u ;; r
let r = u+sign(k) ;; r
let r = u+clamp(k, -5, 5) ;; r
let r = u+int(float(k)/2.0) ;; r
let r = u+countb(k) ;; r
let r = u+count_leading_zeros(k>>1) ;; r
let r = u*xs[i&7]/2 ;; r
let r = u+xs[i&7]/2 ;; r
let r = u+ivec2(k, k).x/2 ;; r
let r = u+(ivec2(k, k)/2).y ;; r
let r = u+dot2(k) ;; r
let r = (k>>1)+(k>>2)+u ;; r
let r = u32((k>>1)+(k>>2)) ;; r>>1
let r = u<<(k>>1) ;; r
let r = u>>(k/2) ;; r
let r = (u+(k>>1))/(k>>1|1) ;; r
var t = u32(0) @ for j in (k&3)-2..u32(2) { t += 1 } ;; t
var t = u32(0) @ for j in (k&3)-2..u32(2) { t += j } ;; t
var t = u32(0) @ for j in u32(1)..(k>>1&7) { t += j } ;; t
var t = u32(0) @ for j in u&3..(k&7)-3 { if j>99 { break } @ t += j } ;; t
var t = u32(0) @ for j in (k&7)-3..5 { t += j*u } ;; t>>1
var v = uvec2(u, u) @ v[i&1] = -1 ;; (v.x^v.y)>>1
var v = uvec2(u, u) @ v[i&1] = k ;; (v.x^v.y)>>1
var v = ivec2(k, 5) @ v[i&1] /= 2 ;; u+v.x+v.y
var v = ivec2(k, 5) @ v[i&1] += int(u&3) ;; u+v.x/2
var v = vec2(1.0, 2.0) @ v[i&1] = float(k>>1) ;; u+int(v.x)/2
let r = u32(k)+u32(k>>1)/2 ;; r
let r = u+(k>i ? k : 0) ;; r
let r = -u+(k>>1) ;; r
let r = u+int(k<0)/2+int(k<0) ;; r
let r = (k>>1)-u ;; r>>3
let r = (k%5)*u-u*(k%3) ;; r>>3
let r = reverse_bits(k>>1)+u ;; r
let r = reverse_bits(u+(k>>1)) ;; r
let r = count_ones(u|k) ;; r
let r = bitcast_u32(k>>1)+u ;; r
let r = bitcast_int(u+(k>>1))/2+u ;; r
let r = u+bitcast_int(u)/2 ;; r
let r = int(k>u)+int(u<=k)*2+int(k!=u)*4 ;; r
let r = int(k>>1>u)+int(u<=k/2)*2+int(k/2!=u)*4 ;; r
var r = u @ r -= k>>1 @ r *= k%3 @ r = r+k/7 ;; r
var r = u @ r = max(r, 5)+(-k)/3 ;; r'''.split('\n')
xs=[7,-7,0,-1,-1000,268435455,-268435455,65536]; us=[0,1,4294967295,2147483648,77,4294967292,65535,9]
for t in forms:
    pre,e=t.split(' ;; ') if ' ;; ' in t else ('',t)
    body='\n'.join('\t'+x for x in pre.split(' @ '))
    src=f'''value struct It {{
	a: u32
	b: int
}}

fn fu(x: u32) -> u32 = x>>1

fn fi(x: int) -> u32 = x/2

fn dot2(x: int) -> int = x/3

fn countb(x: int) -> int = count_ones(x)

@compute(1)
fn cs(@builtin(global_invocation_id) id: uvec3, xs: [int], us: [u32], us2: [u32], out: [u32]) {{
	let i = int(id.x)
	let k = xs[i]
	let u = us[i]
{body}
	out[i] = {e}
}}

fn main() {{
	let xs = {xs}
	let us: [u32] = {us}
	let us2: [u32] = {us}
	let out: [u32] = array(8, 0)
	for i in 0..8 {{
		cs(uvec3(u32(i), 0, 0), xs, us, us2, out)
	}}
	for x in out {{
		print(x)
	}}
}}
'''
    open('sg/m.fdg','w').write(src)
    open('sg/m.gpu','w').write("compute cs 8 1 1\nbuf xs i32 "+' '.join(map(str,xs))+"\nbuf us u32 "+' '.join(map(str,us))+"\nbuf us2 u32 "+' '.join(map(str,us))+"\nbuf out u32 zeros 8\ncompare out tol=0\n")
    c=subprocess.run([F,'run','sg/m.fdg'],capture_output=True,text=True)
    i=subprocess.run([F,'run','--interpret','sg/m.fdg'],capture_output=True,text=True)
    if c.returncode: print('CPU ',t,'|',(c.stdout+c.stderr)[:260].replace('\n',' ')); continue
    if c.stdout!=i.stdout: print('INTERP',t)
    g=subprocess.run(['python3',REPO+'/tests/shaders/gpu.py',F,VK,'sg/m.fdg','sg'],capture_output=True,text=True)
    o=g.stdout+g.stderr
    if 'agree' not in o or g.returncode: print('GPU ',t,'|',o[:400].replace('\n',' '),'CPU',c.stdout.split())
    else: print('ok  ',t)
