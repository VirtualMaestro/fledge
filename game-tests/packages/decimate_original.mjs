// node decimate_original.mjs DIR_OF_meshoptimizer CASES: what the original gives
import fs from 'fs'
const {MeshoptSimplifier:M}=await import(process.argv[2]+'/meshopt_simplifier.js'); await M.ready; M.useExperimentalFeatures=true
const nums=s=>s.split(' ').filter(x=>x).map(Number)
for (const line of fs.readFileSync(process.argv[3],'utf8').trim().split('\n')) {
  const p=line.split(';'), pos=new Float32Array(nums(p[0])), w=nums(p[2]), lock=nums(p[3]), n=pos.length/3
  const flags=[]; if (p[7]=='1') flags.push('LockBorder'); if (p[8]=='1') flags.push('ErrorAbsolute')
  const at=w.length?new Float32Array(nums(p[1])):new Float32Array(n)
  const [i,e]=M.simplifyWithAttributes(new Uint32Array(nums(p[4])),pos,3,at,w.length||1,w.length?w:[],lock.length?new Uint8Array(lock):null,+p[5]*3,+p[6],flags)
  console.log([...i].join(' ')+' '+new Uint32Array(new Float32Array([e]).buffer)[0])
}
