mk(){ cat > t/$1.fdg <<E
@compute(1)
fn go(@builtin(global_invocation_id) id: uvec3, xs: [int], fs: [float], iout: [int], fout: [float]) {
	let i = int(id.x)
$2
}
fn main() {}
E
$F shader t/$1.fdg --target hlsl50 -o t/$1.hlsl50 | grep -v '"ok":true'; echo "$1: $(./fxc.sh t/$1.hlsl50 | cut -c1-200 | head -3)"; }
mk vecw '	var v = vec3(1.0, 2.0, 3.0)
	v[xs[i]&1] = fs[i]
	fout[i] = v.x+v.y'
mk ivecw '	var v = ivec4(1, 2, 3, 4)
	v[xs[i]&1] += 3
	iout[i] = v.x+v.y'
mk matw '	var m = mat3(1.0)
	m[xs[i]&1] = vec3(fs[i], 1.0, 2.0)
	fout[i] = (m*vec3(1.0, 2.0, 3.0)).x'
mk matw2 '	var m = mat3(1.0)
	m[xs[i]&1].y = 7.0
	fout[i] = (m*vec3(1.0, 2.0, 3.0)).x'
mk matw3 '	var m = mat3(1.0)
	m[1][xs[i]&1] = 3.0
	fout[i] = (m*vec3(1.0, 2.0, 3.0)).x'
mk vecr '	var v = vec3(1.0, 2.0, fs[i])
	fout[i] = v[xs[i]&1]'
mk arrw '	var a = array(4, 3)
	a[xs[i]&3] = 1
	iout[i] = a[i&3]'
mk arrvec '	var a = array(4, vec3(1.0))
	a[xs[i]&3].y = 1.0
	fout[i] = a[i&3].x+a[2].y'
mk arrvec2 '	var a = array(4, vec3(1.0))
	a[xs[i]&3][i&1] = 2.0
	fout[i] = a[i&3].x+a[2].y'
mk vecloop '	var v = vec3(1.0, 2.0, 3.0)
	for k in 0..3 { v[k] = fs[i+k] }
	fout[i] = v.x+v.y'
mk vecloop2 '	var v = vec3(1.0, 2.0, 3.0)
	for k in 0..(xs[1]&3) { v[k] = fs[i+k] }
	fout[i] = v.x+v.y'
mk struct1 '	var a = array(3, vec4(1.0))
	a[i%3].zx = vec2(fs[i], 2.0)
	a[1][xs[i]&3] *= 2.0
	fout[i] = a[i%3].x+a[1].w'
mk mat44 '	var m = mat4(1.0)
	m[xs[i]&3][i&3] += 5.0
	m[i&3].yz = vec2(3.0, fs[i])
	fout[i] = (m*vec4(1.0, 2.0, 3.0, 4.0)).y'
mk shift '	var v = uvec3(u32(1), u32(2), u32(3))
	v[i%3] = v[i%3]<<2
	v[i%3] <<= 1
	iout[i] = int(v.x+v.y*u32(16)+v.z*u32(256))'
