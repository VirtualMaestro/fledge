"""std_time.py COMPILER [PART]: as time_growth.py, for functions of std/ on long and awkward inputs. s is rep(unit, n)."""
import sys,os
import time_growth as t, concurrent.futures as cf
R='fn rep(u: str, n: int) -> str = join(array(n, u), "")\nfn lenof(r: str!) -> int {\n\tif let x = r { return len(x) } else e { return len(e) }\n}\n'
Q={}
def add(m,name,e): Q[f'{m} {name}']=(m,e)
for u in ('a','"','\\"\\"','a,','\\n','\\"a','a\\r\\n','\\"\\n'): u2=u if u!='"' else '\\"'; add('csv',f'parse {u2!r}',f'len(csv.parse(rep("{u2}", n)) ?? [])'); 
add('csv','write','len(csv.write([array(n, "a,\\"b"), array(n, "")]))')
for u in ('[','{\\"a\\":','\\"\\\\u0041','[1,','1','\\\\','{\\"k\\":1,','  ','-','\\"','[[],','1e','\\"\\\\'): add('json',f'parse {u!r}',f'jk(json.parse(rep("{u}", n)))')
add('json','array','jk(json.parse("["+rep("1,", n)+"1]"))')
add('json','same keys','jk(json.parse("{"+rep("\\"a\\":1,", n)+"\\"b\\":1}"))')
add('json','keys','jk(json.parse("{"+join(map(range(0, n), i => $"\\"k{i}\\":{i}"), ",")+"}"))')
add('json','text','jk(json.parse("\\""+rep("\\\\n", n)+"\\""))')
add('json','quote','len(json.quote(rep("\\"", n)))')
for u in ('a = 1\\n','[a]\\n','[[a]]\\n','a.b.','[a.','\\"\\"\\"','#','\\\\','x = [\\n','{a=','\\"',"'''",'\\n','a = \\"\\"\\"\\n'): add('config',f'toml {u!r}',f'jk(config.parse_toml(rep("{u}", n)))')
add('config','toml keys','jk(config.parse_toml(join(map(range(0, n), i => $"k{i} = {i}\\n"), "")))')
add('config','toml tables','jk(config.parse_toml(join(map(range(0, n), i => $"[t{i}]\\na = {i}\\n"), "")))')
add('config','toml array tables','jk(config.parse_toml(join(map(range(0, n), i => $"[[t]]\\na = {i}\\n"), "")))')
add('config','toml dotted','jk(config.parse_toml(join(map(range(0, n), i => $"a.b.k{i} = {i}\\n"), "")))')
add('config','toml array','jk(config.parse_toml("a = ["+rep("1, ", n)+"]"))')
add('config','toml text','jk(config.parse_toml("a = \\"\\"\\""+rep("line \\\\\\\\\\n   ", n)+"\\"\\"\\""))')
for u in ('A=1\\n','A','=','A=\\"','A=\\"x\\\\','#\\n','\\n',"A='",'A=$'): add('config',f'env {u!r}',f'len(config.parse_env(rep("{u}", n)) ?? {{}})')
add('config','env keys','len(config.parse_env(join(map(range(0, n), i => $"K{i}={i}\\n"), "")) ?? {})')
for f in ('escape',): 
    for u in ('<','a'): add('html',f'{f} {u}',f'len(html.{f}(rep("{u}", n)))')
for u in ('{{a}}','{{','}}','{{{','{{#a}}','{{a','{','{{#a}}x{{/a}}','{{^a}}','{{!','\\n'): add('html',f'render {u!r}',f'lenof(html.render(rep("{u}", n), {{"a": "x"}}))')
for p,u in (('a*','a'),('a*b','a'),('(a|a)*b','a'),('(a*)*b','a'),('(a+)+$','a'),('.*.*x','a'),('^.*$','a\\n'),('\\\\s+$',' '),('a?a?a?a?b','a'),('(x+x+)+y','x'),('[a-z]+[0-9]','a'),('\\\\bfoo\\\\b','fo '),('','a'),('b|','a'),('(?i)A.*Z','a'),('a{2,50}b','a'),('(a)|b','ab')):
    for f in ('count("P", S)','is_match("P", S)','len(regex.replace("P", S, "-"))','len(regex.split("P", S))'):
        e=f.replace('P',p).replace('S',f'rep("{u}", n)'); add('regex',f'{f[:12]} {p} on {u!r}',('' if e.startswith('len') else 'regex.')+e+(' ? 1 : 0' if f.startswith('is_') else ''))
for f in ('len','width','upper','lower','nfc','chars','codes'):
    for u in ('a','e\u0301','\u0301','\u1100\u1161','\u200d','\U0001F1E6','\u0315\u0300','\u0130','\U0001F468\u200d'):
        add('unicode',f'{f} '+'+'.join(f'{ord(c):x}' for c in u),(f'unicode.{f}(rep("{u}", n))' if f in('len','width') else f'len(unicode.{f}(rep("{u}", n)))'))
for u in ('/..','/.','a/','%','%41','?','#',':','@','../','a=1&','&','/a/..'):
    add('url',f'parse {u}',f'up((url.parse("http://h/"+rep("{u}", n))))'); add('url',f'resolve {u}',f'lenof(url.resolve("http://h/a/b", rep("{u}", n)))'); add('url',f'query {u}',f'len(url.parse_query(rep("{u}", n)) ?? {{}})')
add('url','query keys','len(url.parse_query(join(map(range(0, n), i => $"k{i}=1"), "&")) ?? {})'); add('url','encode','len(url.encode(rep("%", n)))'); add('url','decode','lenof(url.decode(rep("%41", n)))')
for u in ('A','=','A=','\\n','AAAA'):
    for f in ('from_base64','from_hex','from_base64_url'): add('encoding',f'{f} {u!r}',f'lenof(encoding.{f}(rep("{u}", n)))')
for f in ('compress','decompress'): add('zip',f,f'lenof(zip.{f}(rep("ab", n)))')
add('zip','round','lenof(zip.decompress(zip.compress(rep("ab", n)) ?? ""))')
for u in ('a','ab','aab'): add('text',f'find {u}',f'find(rep("{u}", n), rep("{u}", n/2)+"c")'); add('text',f'count replace {u}',f'len(replace(rep("{u}", n), rep("{u}", n/8+1)+"c", "x"))'); add('text',f'split {u}',f'len(split(rep("{u}", n), rep("{u}", n/8+1)+"c"))'); add('text',f'contains {u}',f'(contains(rep("a", n), rep("a", n/2)+"b") ? 1 : 0)')
add('text','trim','len(trim(rep(" ", n)+"a"+rep(" ", n)))'); add('text','unique same','len(unique(array(n, "a")))')
for nme,f in (('sorted','i'),('reversed','n-i'),('same','7'),('organ','(i < n/2 ? i : n-i)'),('saw','i%17'),('median3','(i%2 == 0 ? i : n-i)'),('merge','(i*2 < n ? i*2 : i*2-n)')):
    P=f'let a = map(range(0, n), i => {f})\nsort(a)\nk = a[0]'; Q['sort '+nme]=('',P); Q['sort_by '+nme]=('',f'let a = map(range(0, n), i => {f})\nsort_by(a, x => -x)\nk = a[0]'); Q['sort text '+nme]=('',f'let a = map(range(0, n), i => str({f}))\nsort(a)\nk = len(a[0])')
def prog(name):
    m,e=Q[name]; b=e if m=='' else f'k = int({e})'
    mods={m} if m and m!='text' else set()
    if m=='config': mods.add('json')
    if 'jk(' in b: b=b.replace('?? json.Null',''); J='fn jk(v: json.Value!) -> int {\n\tif let _ = v { return 1 } else e { return len(e) }\n}\n'
    elif 'up(' in b: J='fn up(v: url.Url!) -> int {\n\tif let x = v { return len(x.path) } else e { return len(e) }\n}\n'
    else: J=''
    return ''.join(f'use {x}\n' for x in sorted(mods))+R+J+'fn main() {\n\tlet n = int(args()[0])\n\tvar k = 0\n'+b+'\n\tprint(k)\n}\n'
t.prog=lambda x:prog(x); t.P={k:k for k in Q}
if __name__=='__main__':
    n={}; part=sys.argv[2] if len(sys.argv)>2 else ''
    with cf.ThreadPoolExecutor(int(os.environ.get('J','3'))) as px:
        for r in px.map(t.one,[(m,k) for m in t.MODES for k in Q if k.startswith(part)]):
            n[r[2]]=n.get(r[2],0)+1
            if r[2]!='ok' or os.environ.get('SHOW'): print(*[str(x)[:230] for x in r],flush=True)
    print(n)
