"""pkg_time.py COMPILER PACKAGES [PART]: how the time of functions of packages/ grows on plain and on degenerate input."""
import sys,os,shutil,subprocess,tempfile,re,time,concurrent.futures as cf
C,PK=sys.argv[1],os.path.abspath(sys.argv[2]); PART=sys.argv[3] if len(sys.argv)>3 else ''
N0=int(os.environ.get('N0','2000')); LIM=float(os.environ.get('LIM','60')); Q={}
def add(p,name,uses,pre,body): Q[p+' '+name]=(p,uses,pre,body)
G=dict(line='G(i, 0)',same='G(5, 5)',diagonal='G(i, i)',curve='G(i, i*i/1000)',grid='G(i%100, i/100)',zigzag='G(i, i%2)',column='G(i%3, i)',scatter='G((i*7919)%100003, (i*104729)%99991)',circle='G(int(math.cos(f64(i)*6.283/f64(n))*100000.0), int(math.sin(f64(i)*6.283/f64(n))*100000.0))',spiral='G(int(math.cos(f64(i)/50.0)*f64(i+9)*20.0), int(math.sin(f64(i)/50.0)*f64(i+9)*20.0))',comb='G(i, i%2 == 0 ? 0 : 100000-i)')
for k,e in G.items():
    P=e.replace('G(','pt('); g='fn pt(x, y: int) -> geometry.Point = geometry.Point { x: x, y: y }\n'
    close='if n > 3 { push(p, pt(n/2, 0-200000)) }\n'
    for f,x in (('convex_hull',''),('triangulate',close),('simplify','')): add('geometry',f'{f} {k}',['geometry'],g,f'let p = map(range(0, n), i => {P})\n{x}k = len(geometry.{f}(p) ?? [])')
    v=e.replace('G(','pv('); gv='use geometry/plane\nfn pv(x, y: int) -> plane.Vec = plane.Vec { x: f64(x), y: f64(y) }\n'
    add('geometry',f'plane.delaunay {k}',[],gv,f'k = len(plane.delaunay(map(range(0, n), i => {v})) ?? [])')
    add('geometry',f'plane.simplify {k}',[],gv,f'k = len(plane.simplify(map(range(0, n), i => {v}), 0.5) ?? [])')
    add('geometry',f'plane.voronoi {k}',[],gv,f'k = len(plane.voronoi(map(range(0, n), i => {v}), pv(-200000, -200000), pv(200000, 200000)) ?? [])')
    h=e.replace('G(','ph('); add('geometry',f'hull {k}',[],'use geometry/hull\nfn ph(x, y: int) -> hull.Point = hull.Point { x: x, y: y, z: (x*31+y*17)%1000 }\n',f'if let h = hull.hull(map(range(0, n), i => {h})) {{ k = len(h.faces) }}')
    s=e.replace('G(','pb('); gs='fn pb(x, y: int) -> spatial.Box = spatial.box(x, y, 0, x+1, y+1, 1)\n'; I=f'let items = map(range(0, n), i => spatial.Item {{ id: i, box: {s} }})\n'
    add('spatial',f'bvh {k}',['spatial','spatial/bvh'],gs,I+'if let t = bvh.tree(items) { for i in 0..n { k = (k+len(bvh.nearest(t, spatial.Point { x: i, y: 0, z: 0 }, 3)))%1000 } }')
    add('spatial',f'rtree {k}',['spatial','spatial/rtree'],gs,I+'let t = rtree.tree()\nfor e in items { rtree.put(t, e.id, e.box) }\nfor e in items { if e.id%2 == 0 { rtree.erase(t, e.id) } }\nk = rtree.height(t)')
    add('spatial',f'cells {k}',['spatial','spatial/cells'],gs,I+'if let t = cells.cells(4) { for e in items { cells.put(t, e.id, e.box) }\nfor i in 0..n/10 { k = (k+len(cells.nearest(t, spatial.Point { x: i, y: 0, z: 0 }, 3)))%1000 }\nfor e in items { cells.erase(t, e.id) } }')
    add('spatial',f'moving {k}',['spatial','spatial/moving'],gs,I+'if let t = moving.tree(1) { for e in items { moving.put(t, e.id, e.box) }\nfor e in items { moving.put(t, e.id, spatial.box(e.id, 9, 0, e.id+1, 10, 1)) }\nfor e in items { moving.erase(t, e.id) }\nk = moving.height(t) }')
    add('spatial',f'kd {k}',['spatial/kd'],'fn pk(x, y: int) -> kd.Vec = kd.Vec { x: f64(x), y: f64(y), z: 0.0 }\n',f'if let t = kd.tree(map(range(0, n), i => {e.replace("G(","pk(")})) {{ for i in 0..n {{ k = (k+len(kd.nearest(t, pk(i, 0), 3)))%1000 }} }}')
gr='fn ln(a, b: int) -> graphs.Link = graphs.Link { from: a, to: b, cost: 1 }\nfn ed(a, c: int) -> graphs.Edge = graphs.Edge { to: a, cost: c }\n'
SH=dict(chain='[[i+1]]',star='',ring='')
for k,l in dict(chain='range(0, n-1), i => ln(i, i+1)',back='range(0, n-1), i => ln(n-1-i, n-2-i)',star='range(1, n), i => ln(0, i)',instar='range(1, n), i => ln(i, 0)',double='range(0, n), i => ln(0, 1)',loops='range(0, n), i => ln(i, i)').items():
    L=f'let l = map({l})\nlet g: [[int]] = map(range(0, n), i => array(0, 0))\nlet w: [[graphs.Edge]] = map(range(0, n), i => array(0, ed(0, 0)))\nfor e in l {{ push(g[e.from], e.to)\npush(w[e.from], ed(e.to, 1)) }}\n'
    for f in ('dfs(g, 0)','topological(g)','weak_components(g)','strong_components(g)'): add('graphs',f'{f} {k}',['graphs'],gr,L+f'k = len(graphs.{f} ?? [])')
    for f in ('bfs(g, 0)','dijkstra(w, 0)','a_star(w, 0, n-1, v => long(0))','cuts(n, l)','spanning_forest(n, l)'): add('graphs',f'{f} {k}',['graphs'],gr,L+f'if let x = graphs.{f} {{ k = 1 }}')
    add('graphs',f'path {k}',['graphs'],gr,L+'if let x = graphs.bfs(g, 0) { k = len(graphs.path(x, 0, n-1) ?? []) }')
for k,m in dict(all='true',none='false',checks='(i+i/w)%2 == 0',rows='(i/w)%2 == 0 || i%w == ((i/w)%4 == 1 ? 0 : w-1)',one='i == 0').items():
    M=f'let w = int(sqrt(f64(n)))\nlet m = map(range(0, w*w), i => {m})\n'
    for f in ('components(w, w, m, grid.Four)','flood_fill(w, w, m, 0, grid.Four)','boundary(w, w, m, grid.Four)','squared_distance(w, w, m)','signed_squared_distance(w, w, m)','distance(w, w, m, [0])'): add('grid',f'{f[:14]} {k}',['grid'],'',M+f'k = len(grid.{f} ?? [])')
    N=f'let w = int(sqrt(f64(n)))\nlet c: [u8] = map(range(0, w*w), i => {m} ? 1 : 0)\nif let g = navigation.grid(w, w, c) {{ '
    for f in ('path','free_path','jump_path'): add('navigation',f'{f} {k}',['navigation'],'',N+f'if let p = navigation.{f}(g, 0, w*w-1) {{ k = 1 }} }}')
    add('navigation',f'regions {k}',['navigation','navigation/regions'],'',N+'let r = regions.regions(g)\nif let p = regions.path(r, 0, w*w-1) { k = 1 } }')
for k,s in dict(same='5, 5',thin='1, i%200+1',wide='i%200+1, 1',mixed='(i*7)%60+1, (i*13)%60+1',grow='i%97+1, i%97+1').items():
    a,b=re.match(r'(.*), ([^,]*)$',s).groups()
    add('atlas',k,['atlas'],'fn sp(w, h: int) -> atlas.Sprite = atlas.Sprite { w: w, h: h, rotate: 0, first: 0, last: 0 }\n',f'let o = atlas.Order {{ sprites: map(range(0, n), i => sp({a}, {b})), rows: [], names: [], groups: [], settings: atlas.plain() }}\nif let p = atlas.pack(o) {{ k = 1 }} else e {{ print(e) }}')
for k,z in dict(flat='0.0',wave='math.sin(f64(x))*3.0',steps='f64(x%2)').items():
    B=f'let w = int(sqrt(f64(n)))\nlet pts: [decimate.Point] = []\nlet tri: [int] = []\nfor y in 0..w {{ for x in 0..w {{ push(pts, decimate.Point {{ x: f32(f64(x)), y: f32(f64(y)), z: f32({z}) }})\nif x < w-1 && y < w-1 {{ let a = y*w+x\npush(tri, a)\npush(tri, a+1)\npush(tri, a+w)\npush(tri, a+1)\npush(tri, a+w+1)\npush(tri, a+w) }} }} }}\n'
    add('decimate',k,['decimate'],'',B+'let r = decimate.reduce(pts, tri, 30, f32(1.0), decimate.plain())\nk = 1')
add('decimate','fan',['decimate'],'fn dp(a: f64) -> decimate.Point = decimate.Point { x: f32(math.cos(a)), y: f32(math.sin(a)), z: f32(0.1) }\n','let pts = map(range(0, n), i => dp(f64(i)*6.283/f64(n)))\npush(pts, decimate.Point { x: f32(0.0), y: f32(0.0), z: f32(0.0) })\nlet tri: [int] = []\nfor i in 0..n { push(tri, n)\npush(tri, i)\npush(tri, (i+1)%n) }\nlet r = decimate.reduce(pts, tri, 30, f32(1.0), decimate.plain())\nk = 1')
def one(q):
    p,uses,pre,body=Q[q]; U=uses+(['math'] if 'math.' in pre+body else [])+re.findall(r'^use (\S+)$',pre,re.M); pre=re.sub(r'^use .*\n','',pre,flags=re.M)
    src=''.join(f'use {u}\n' for u in sorted(set(U)))+'\n'+pre+'\nfn main() {\nlet n = int(args()[0])\nvar k = 0\n'+body+'\nprint(k)\n}\n'
    with tempfile.TemporaryDirectory() as d:
        shutil.rmtree(d); shutil.copytree(f'{PK}/{p}',d); src=re.sub(rf'^use {p}/',r'use ',src,flags=re.M) if os.environ.get('FLAT') else src; open(d+'/m.fdg','w').write(src)
        b=subprocess.run([C,'build','--release','m.fdg','-o','m'],cwd=d,capture_output=True,text=True)
        if b.returncode: return q,'refused '+(b.stdout+b.stderr)[:420]
        t=[];o=[]
        for n in (N0,N0*4,N0*16):
            a=time.time()
            try: r=subprocess.run([d+'/m',str(n)],cwd=d,capture_output=True,text=True,timeout=LIM)
            except subprocess.TimeoutExpired: t.append(LIM); o.append('slow'); break
            t.append(round(time.time()-a,3)); o.append((r.stdout.strip() or r.stderr[:120])[:60])
        bad=o[-1]=='slow' or (len(t)==3 and t[2]>.25 and t[2]>7.5*max(t[1],.02))
        return q,('SQUARE ' if bad else 'ok ')+str(t)+' '+str(o)
n={}
with cf.ThreadPoolExecutor(int(os.environ.get('J','3'))) as px:
    for q,r in px.map(one,[q for q in Q if q.startswith(PART)]):
        k=r.split()[0]; n[k]=n.get(k,0)+1
        if k!='ok' or os.environ.get('SHOW'): print(q,'|',r,flush=True)
print(n)
