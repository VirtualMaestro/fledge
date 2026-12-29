// reference for unicode and url: node u.js FLEDGE_BINARY SEED COUNT
const { execFileSync } = require('child_process'), fs = require('fs')
let [bin, seed, n] = [process.argv[2], +process.argv[3], +process.argv[4]]
let x = seed * 7919 + 1
const rnd = k => { x = (x * 1103515245 + 12345) % 2147483648; return Math.floor(x / 2147483648 * k) }
const pick = a => a[rnd(a.length)]
const hex = s => Buffer.from(s, 'utf8').toString('hex')
const q = []
if (seed == 0) for (let c = 0; c < 0x110000; c++) { if (c >= 0xd800 && c < 0xe000) continue; q.push(['c', String.fromCodePoint(c)]) }
const pool = ['a', 'Σ', 'σ', 'ς', 'ΑΣ', '\u0301', '\u0308', '\u0327', '\u0323', '\u0345', 'ß', 'ŉ', 'ΐ', 'ᾳ', 'ﬁ', 'İ', 'ı', 'i\u0307', 'e', 'é', '가', '\u1100', '\u1161', '\u11a8', '각', '\u3099', 'か', ' ', '.', "'", '1', '\u00ad', '\u0b47', '\u0b3e', '\u0340', '\u2126', '\u212b', '\ufb1d', '\u0958', '\u{1d15e}', '\u{1f600}', '\u200d', 'Ǆ', 'ǅ', '\u{10400}', '\u0315', '\u0300', '\u05b0', '\u094d', '\u{110ba}', '\u{11099}']
const words = ['a', 'b', '..', '.', '', 'c d', '%20', '%2e', 'x=1', 'é', ';p', ':', '@']
const path = () => { let o = ''; for (let i = rnd(5); i >= 0; i--) o += pick(['/', '/', '']) + pick(['a', 'b', '..', '.', '', 'c%20d', '...', 'x=1', ';p', '%2F', '~', 'a:b']); return o }
const link = abs => { let o = ''; const c = rnd(10); if (abs || c < 2) o = pick(['http://', 'https://']) + pick(['a.com', 'b.org:81', 'x.y.z', '1.2.3.4', 'u:p@h.com', 'EXAMPLE.com']); else if (c < 3) o = '//' + pick(['c.net', 'd:99']); o += (o && true ? pick(['/', '/']) : '') + path(); if (rnd(3) == 0) o += '?' + pick(['q', 'a=1&b=2', '', 'x/../y', 'a?b']); if (rnd(4) == 0) o += '#' + pick(['f', '', 'a/../b', '?']); return o }
for (let i = 0; i < n; i++) {
  if (rnd(2)) { let s = ''; for (let k = rnd(9); k >= 0; k--) s += rnd(20) ? pick(pool) : String.fromCodePoint([0x300, 0x400, 0x1f00, 0x1e00, 0xac00, 0x900, 0x3040][rnd(7)] + rnd(256)); q.push(['s', s]) }
  else q.push(['u', new URL(link(true)).href, link(false)])
}
fs.writeFileSync('u' + seed + '.in', q.map(a => a[0] + ' ' + a.slice(1).map(s => 'x' + hex(s)).join(' ')).join('\n') + '\n')
const out = execFileSync(bin, ['u' + seed + '.in'], { maxBuffer: 1 << 30 }).toString().split('\n')
let k = 0; const bad = {}
const no = (w, ...a) => { bad[w] = (bad[w] || 0) + 1; if (bad[w] < 7) console.log(w, ...a.map(v => typeof v == 'string' ? JSON.stringify(v).slice(0, 150) : v)) }
const code = s => [...s].map(c => c.codePointAt(0).toString(16)).join(' ')
for (const a of q) {
  if (a[0] == 'u') {
    const r = out[k++], p = out[k++], e = out[k++].split(' ')
    let w; try { w = new URL(a[2], a[1]).href } catch { w = null }
    // a browser writes the host in lower case and drops :80; an empty ? or # stays in both
    const norm = s => { try { return new URL(s).href } catch { return 'bad ' + s } }
    if (w === null ? r != 'err' : r == 'err' || norm(r.slice(3)) != w) no('resolve', a[1], a[2], r, w)
    if (e[1] != 'true') no('decode', a[2])
    if (e[0] != hex(encodeURIComponent(a[2]).replace(/[!'()*]/g, c => '%' + c.charCodeAt(0).toString(16).toUpperCase()))) no('encode', a[2], e[0])
    if (!/[?#]$|\?#/.test(a[2]) && p != 'err' && !p.startsWith('ok true') && a[2] == a[2].toLowerCase()) no('build', a[2], p)
    continue
  }
  const g = out[k++].split(' '), s = a[1]
  const w = [s.toUpperCase(), s.toLowerCase(), s.normalize('NFC')]
  for (let i = 0; i < 3; i++) if (g[i] != hex(w[i])) no(['upper', 'lower', 'nfc'][i], code(s), code(Buffer.from(g[i], 'hex').toString()), code(w[i]))
  if (a[0] == 'c') { const z = [/\p{L}/u.test(s), /\p{Nd}/u.test(s), /\p{White_Space}/u.test(s)]; for (let i = 0; i < 3; i++) if (g[3 + i] != String(z[i])) no(['letter', 'digit', 'space'][i], code(s), g[3 + i]) }
  else if (+g[3] != [...s].length || g[4] != [...s].map(c => c.codePointAt(0)).join(',')) no('codes', code(s))
}
console.log(q.length, bad)
