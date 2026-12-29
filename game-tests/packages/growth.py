"""growth.py FLEDGE PACKAGES [NAME..]: calls of the packages that a game makes again and again, each in a loop of its own: peak memory after
400 and 20,000 rounds. What grows by more than 9 bytes a round is listed. MODE=run for `fledge run` (needs peak.c beside the README)."""
import sys,os,subprocess,tempfile,shutil,concurrent.futures as cf
here=os.path.dirname(os.path.abspath(__file__)); V='space.vec'
def cube(x): return '['+', '.join(f'space.vec({x+i%2}.0, {i//2%2}.0, {i//4}.0)' for i in range(8))+']'
T=[ # package, uses, before the loop, in the loop (i is the round, sum an f64)
('atlas','atlas','','let o = atlas.Order { settings: atlas.plain(), sprites: map(range(0, 9), k => atlas.Sprite { w: 5+k, h: 9-k, rotate: 0, first: 0, last: 0 }), rows: [], names: [], groups: [] }\nmatch atlas.pack(o) {\n ok(p) => { sum += 1.0 }\n err(e) => { sum += 2.0 }\n}'),
('bignum','bignum','let a = bignum.of(123456789012)','if let b = bignum.times(a, bignum.of(u64(i+1))) { sum += f64(len(bignum.text(b))) }'),
('bignum/huge','huge','let a = huge.of(1234567)','if let b = huge.times(a, huge.of(long(i+1))) { sum += f64(len(huge.text(b))) }'),
('bignum/huge power','huge','let a = huge.of(3)','if let b = huge.power(a, u64(i%100)) { sum += huge.approx(b)*0.0 }'),
('bignum/huge log10','huge','','if let b = huge.log10(huge.of(long(i+5))) { sum += huge.approx(b) }'),
('bignum/format','bignum format','','sum += f64(len(format.big(bignum.of(u64(i)*977), format.of("en", format.Notation.Suffix))))'),
('decimate','decimate','let p: [decimate.Point] = []\nlet t: [int] = []\nfor y in 0..9 {\n for x in 0..9 { push(p, decimate.Point { x: f32(x), y: f32(y), z: f32(x*y%5)*0.1 }) }\n}\nfor y in 0..8 {\n for x in 0..8 {\n  let k = y*9+x\n  for c in [k, k+1, k+10, k, k+10, k+9] { push(t, c) }\n }\n}','sum += f64(len(decimate.reduce(p, t, 60, 1.0, decimate.plain()).triangles))'),
('geometry/convex relation','convex space',f'let a = {cube(0)}\nlet b = {cube(3)}','if let r = convex.relation(a, b, 0.0001, 50) { sum += 1.0 }'),
('geometry/convex distance','convex space',f'let a = {cube(0)}\nlet b = {cube(3)}','if let r = convex.distance(a, b, 0.0001, 50) { sum += 1.0 }'),
('geometry/convex contact','convex space',f'let a = {cube(0)}\nlet b = [space.vec(0.5, 0.2, 0.1), space.vec(2.0, 0.1, 0.3), space.vec(1.0, 2.0, 0.2), space.vec(1.0, 1.0, 3.0)]','if let r = convex.contact(a, b, 0.0001, 50) { sum += 1.0 }'),
('geometry/convex sweep','convex space',f'let a = {cube(0)}\nlet b = {cube(3)}\nlet axes = [space.vec(1.0, 0.0, 0.0), space.vec(0.0, 1.0, 0.0), space.vec(0.0, 0.0, 1.0)]','if let r = convex.sweep(a, b, axes, space.vec(1.0, 0.0, 0.0), 9.0) { sum += 1.0 }'),
('geometry hull','geometry','let p: [geometry.Point] = []\nfor i in 0..40 { push(p, geometry.Point { x: i*37%101, y: i*53%97 }) }','if let h = geometry.convex_hull(p) {\n sum += f64(len(h))\n if let t = geometry.triangulate(h) { sum += f64(len(t)) }\n if let t = geometry.simplify(h) { sum += f64(len(t)) }\n}'),
('geometry/mesh cut','mesh space',f'let m = mesh.mesh({cube(0)}, [0, 2, 3, 0, 3, 1, 4, 5, 7, 4, 7, 6, 0, 1, 5, 0, 5, 4, 2, 6, 7, 2, 7, 3, 0, 4, 6, 0, 6, 2, 1, 3, 7, 1, 7, 5])','if let c = mesh.front(m, space.Plane { point: space.vec(0.5, 0.0, 0.0), normal: space.vec(1.0, 0.0, 0.0) }, 1) { sum += f64(len(c.points)) }'),
('geometry/mesh mass','mesh space',f'let m = mesh.mesh({cube(0)}, [0, 2, 3, 0, 3, 1, 4, 5, 7, 4, 7, 6, 0, 1, 5, 0, 5, 4, 2, 6, 7, 2, 7, 3, 0, 4, 6, 0, 6, 2, 1, 3, 7, 1, 7, 5])','if let c = mesh.mass(m) { sum += 1.0 }\nif let p = mesh.parts(m) { sum += f64(len(p)) }\nif let f = mesh.faults(m) { sum += 1.0 }'),
('geometry/mesh shatter','mesh space',f'let m = mesh.mesh({cube(0)}, [0, 2, 3, 0, 3, 1, 4, 5, 7, 4, 7, 6, 0, 1, 5, 0, 5, 4, 2, 6, 7, 2, 7, 3, 0, 4, 6, 0, 6, 2, 1, 3, 7, 1, 7, 5])','if let c = mesh.shatter(m, [space.vec(0.2, 0.3, 0.4), space.vec(0.8, 0.6, 0.5), space.vec(0.4, 0.9, 0.2)], 1) { sum += f64(len(c)) }'),
('geometry/plane','plane','let p: [plane.Vec] = []\nfor i in 0..30 { push(p, plane.Vec { x: f64(i*37%101), y: f64(i*53%97) }) }','if let t = plane.delaunay(p) { sum += f64(len(t)) }\nif let v = plane.voronoi(p, plane.Vec { x: 0.0, y: 0.0 }, plane.Vec { x: 100.0, y: 100.0 }) { sum += f64(len(v)) }\nif let s = plane.simplify(p, 3.0) { sum += f64(len(s)) }'),
('graphs dijkstra','graphs','let g: [[graphs.Edge]] = []\nfor i in 0..30 { push(g, [graphs.Edge { to: (i+1)%30, cost: 3 }, graphs.Edge { to: i*7%30, cost: 9 }]) }','if let p = graphs.dijkstra(g, i%30) {\n if let w = graphs.path(p, i%30, 7) { sum += f64(len(w)) }\n}\nif let p = graphs.a_star(g, i%30, 5, x => 0) { sum += 1.0 }'),
('graphs parts','graphs','let g: [[int]] = []\nfor i in 0..30 { push(g, [(i+1)%30, i*7%30]) }','if let p = graphs.strong_components(g) { sum += f64(p[0]) }\nif let p = graphs.dfs(g, 0) { sum += f64(p[0]) }\nif let p = graphs.bfs(g, 0) { sum += 1.0 }\nif let p = graphs.weak_components(g) { sum += f64(p[0]) }'),
('graphs flow','graphs','let g: [graphs.Pipe] = []\nfor i in 0..30 { push(g, graphs.Pipe { from: i%10, to: (i*7+1)%10==i%10 ? (i+1)%10 : (i*7+1)%10, capacity: 5, cost: 1 }) }','if let f = graphs.max_flow(10, g, 0, 9) { sum += 1.0 }\nif let f = graphs.min_cost_flow(10, g, 0, 9) { sum += 1.0 }'),
('grid distance','grid','let g: [bool] = array(400, true)','if let d = grid.distance(20, 20, g, [i%400]) { sum += f64(d[0]) }\nif let d = grid.flood_fill(20, 20, g, 3, grid.Connectivity.Four) { sum += f64(len(d)) }\nif let d = grid.components(20, 20, g, grid.Connectivity.Four) { sum += f64(d[0]) }'),
('grid shapes','grid','let g: [bool] = array(400, false)\nfor i in 0..400 { g[i] = i%7<4 }','if let d = grid.squared_distance(20, 20, g) { sum += f64(d[0]) }\nif let d = grid.morphology(20, 20, g, grid.Morph.Dilate, 1, grid.Connectivity.Four) { sum += f64(len(d)) }\nif let d = grid.boundary(20, 20, g, grid.Connectivity.Four) { sum += f64(len(d)) }'),
('noise','noise','let f = noise.fbm(4)','let p = noise.Vec { x: long(i)*777, y: long(i)*313, z: 0 }\nif let s = noise.fractal(p, 7, noise.plane(0, 0), f) { sum += f64(s.value) }\nif let s = noise.curl(p, 7, noise.plane(0, 0), f) { sum += f64(s.x) }\nif let s = noise.vector(p, 7, noise.plane(0, 0), f) { sum += 1.0 }\nif let s = noise.cellular(p, 7, noise.plane(0, 0)) { sum += f64(s.first)*0.0 }'),
('planning plan','planning','let a = [planning.Action { cost: 8, needs: planning.always(), set: 2, clear: 0 }, planning.Action { cost: 2, needs: planning.always(), set: 1, clear: 0 }, planning.Action { cost: 3, needs: planning.Condition { yes: 1, no: 0 }, set: 2, clear: 0 }]','if let p = planning.plan(0, planning.Condition { yes: 2, no: 0 }, a, 1000, 10000) { sum += f64(p.cost) }'),
('planning tasks','planning','let a = [planning.Action { cost: 8, needs: planning.always(), set: 2, clear: 0 }, planning.Action { cost: 2, needs: planning.always(), set: 1, clear: 0 }]\nlet m = [planning.Method { task: 9, needs: planning.always(), parts: [0, 1, 0] }]','if let p = planning.split_task(0, 9, a, m, 1000) { sum += f64(p.cost) }'),
('planning tick','planning','let t = [planning.selector([1, 4]), planning.sequence([2, 3]), planning.check(planning.Condition { yes: 1, no: 0 }), planning.act(7), planning.act(8)]','if let s = planning.tick(t, u64(i%2), 99, a => planning.State.Running) { sum += f64(s.act) }'),
('sampling','sampling random','let g = random.pcg(1, 1)','if let d = sampling.disk(g, sampling.Place { x: 1000, y: 1000, z: 0 }, 100, 1000, 10000, 30) { sum += f64(len(d.places)) }\nif let d = sampling.darts(g, sampling.Place { x: 1000, y: 1000, z: 0 }, 100, 1000, 300) { sum += f64(len(d.places)) }\nif let d = sampling.latin(g, 20, 3) { sum += f64(len(d)) }\nif let d = sampling.stratified(g, 5, 5) { sum += f64(len(d)) }'),
('unwrap','unwrap','let m = unwrap.Mesh { points: [unwrap.Vec { x: 0.0, y: 0.0, z: 0.0 }, unwrap.Vec { x: 2.0, y: 0.0, z: 0.0 }, unwrap.Vec { x: 2.0, y: 1.0, z: 2.0 }, unwrap.Vec { x: 0.0, y: 0.0, z: 2.0 }], normals: [], corners: [0, 2, 1, 0, 3, 2] }\nlet o = unwrap.plain()\no.scale = 16.0','match unwrap.unfold([m], o) {\n ok(r) => { sum += f64(r.charts) }\n err(e) => { sum += 1.0 }\n}'),
('gametree best','gametree','let r = rules()','if let f = gametree.best_move(r, Heap { left: 9, side: i%2 }, 5, 10000) { sum += f64(f.move) }'),
('gametree sampled','gametree random','let r = rules()\nlet g = random.pcg(1, 2)','if let f = gametree.sampled_move(r, Heap { left: 9, side: i%2 }, g, gametree.Limits { games: 50, length: 20, scale: 1000, explore: 1414 }) { sum += f64(f.move) }'),
('spatial bvh tree','bvh spatial','let items: [spatial.Item] = []\nfor i in 0..60 { push(items, spatial.Item { id: long(i), box: spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5) }) }','if let b = bvh.tree(items) { sum += 1.0 }'),
('spatial bvh query','bvh spatial','let items: [spatial.Item] = []\nfor i in 0..60 { push(items, spatial.Item { id: long(i), box: spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5) }) }\nlet t = bvh.tree(items)','if let b = t { sum += f64(len(bvh.query(b, spatial.box(10, 10, 0, 90, 90, 9)))) }'),
('spatial bvh pairs','bvh spatial','let items: [spatial.Item] = []\nfor i in 0..60 { push(items, spatial.Item { id: long(i), box: spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5) }) }\nlet t = bvh.tree(items)','if let b = t { sum += f64(len(bvh.pairs(b))) }'),
('spatial bvh nearest','bvh spatial','let items: [spatial.Item] = []\nfor i in 0..60 { push(items, spatial.Item { id: long(i), box: spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5) }) }\nlet t = bvh.tree(items)','if let b = t { sum += f64(len(bvh.nearest(b, spatial.Point { x: 5, y: 5, z: 0 }, 4))) }'),
('spatial bvh visible','bvh spatial','let items: [spatial.Item] = []\nfor i in 0..60 { push(items, spatial.Item { id: long(i), box: spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5) }) }\nlet t = bvh.tree(items)','if let b = t { sum += f64(len(bvh.visible(b, x => bvh.Side.Partly))) }'),
('spatial bvh refit','bvh spatial','let items: [spatial.Item] = []\nfor i in 0..60 { push(items, spatial.Item { id: long(i), box: spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5) }) }\nlet t = bvh.tree(items)','if let b = t { sum += f64(int(bvh.refit(b, items))) }'),
('spatial bvh rebuild','bvh spatial','let items: [spatial.Item] = []\nfor i in 0..60 { push(items, spatial.Item { id: long(i), box: spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5) }) }\nlet t = bvh.tree(items)','if let b = t { sum += f64(int(bvh.rebuild(b, 1))) }'),
('spatial cells put','cells spatial','let c = cells.cells(20)\nif let b = c {\n for i in 0..50 { sum += f64(int(cells.put(b, long(i%50), spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5)))) }\n}','if let b = c {\n sum += f64(int(cells.put(b, long(i%50), spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5))))\n}'),
('spatial cells put erase','cells spatial','let c = cells.cells(20)\nif let b = c {\n for i in 0..50 { sum += f64(int(cells.put(b, long(i%50), spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5)))) }\n}','if let b = c {\n sum += f64(int(cells.put(b, long(i%50), spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5))))\n sum += f64(int(cells.erase(b, long(i%50))))\n}'),
('spatial cells query','cells spatial','let c = cells.cells(20)\nif let b = c {\n for i in 0..50 { sum += f64(int(cells.put(b, long(i%50), spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5)))) }\n}','if let b = c {\n sum += f64(len(cells.query(b, spatial.box(10, 10, 0, 90, 90, 9))))\n}'),
('spatial cells within','cells spatial','let c = cells.cells(20)\nif let b = c {\n for i in 0..50 { sum += f64(int(cells.put(b, long(i%50), spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5)))) }\n}','if let b = c {\n sum += f64(len(cells.within(b, spatial.Point { x: 5, y: 5, z: 0 }, 50)))\n}'),
('spatial cells nearest','cells spatial','let c = cells.cells(20)\nif let b = c {\n for i in 0..50 { sum += f64(int(cells.put(b, long(i%50), spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5)))) }\n}','if let b = c {\n sum += f64(len(cells.nearest(b, spatial.Point { x: 5, y: 5, z: 0 }, 4)))\n}'),
('spatial cells segment','cells spatial','let c = cells.cells(20)\nif let b = c {\n for i in 0..50 { sum += f64(int(cells.put(b, long(i%50), spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5)))) }\n}','if let b = c {\n sum += f64(len(cells.segment(b, spatial.Point { x: 5, y: 5, z: 0 }, spatial.Point { x: 250, y: 99, z: 0 })))\n}'),
('spatial moving','moving spatial','let c = moving.tree(5)','if let b = c {\n if moving.put(b, long(i%50), spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5)) { sum += 1.0 }\n sum += f64(len(moving.query(b, spatial.box(10, 10, 0, 90, 90, 9))))\n if i%3==0 {\n  if moving.erase(b, long(i%50)) { sum += 1.0 }\n }\n}'),
('spatial rtree put','rtree spatial','let b = rtree.tree()','sum += f64(int(rtree.put(b, long(i%50), spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5))))'),
('spatial rtree put erase','rtree spatial','let b = rtree.tree()\nfor i in 0..50 { sum += f64(int(rtree.put(b, long(i%50), spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5)))) }','sum += f64(int(rtree.put(b, long(i%50), spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5))))\nsum += f64(int(rtree.erase(b, long(i%50))))'),
('spatial rtree query','rtree spatial','let b = rtree.tree()\nfor i in 0..50 { sum += f64(int(rtree.put(b, long(i%50), spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5)))) }','sum += f64(len(rtree.query(b, spatial.box(10, 10, 0, 90, 90, 9))))'),
('spatial sweep','sweep spatial','let items: [spatial.Item] = []\nfor i in 0..60 { push(items, spatial.Item { id: long(i), box: spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5) }) }\nlet w = sweep.sweep()','items[i%60] = spatial.Item { id: long(i%60), box: spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5) }\nsum += f64(int(sweep.update(w, items)))'),
('spatial sweep pairs','sweep spatial','let items: [spatial.Item] = []\nfor i in 0..60 { push(items, spatial.Item { id: long(i), box: spatial.box(i*37%300, i*53%300, 0, i*37%300+9, i*53%300+9, 5) }) }\nlet w = sweep.sweep()\nsum += f64(int(sweep.update(w, items)))','sum += f64(len(sweep.pairs(w)))'),
('spatial kd','kd','let p: [kd.Vec] = []\nfor i in 0..60 { push(p, kd.Vec { x: f64(i*37%101), y: f64(i*53%97), z: 0.0 }) }','if let t = kd.tree(p) { sum += f64(len(kd.within(t, p[3], 20.0))+len(kd.nearest(t, p[4], 5))) }'),
('navigation path','navigation','let g: [u8] = array(400, 1)\nfor i in 0..400 { if i%7==3&&i%20!=5 { g[i] = 0 } }\nlet w = navigation.grid(20, 20, g)','if let n = w {\n if let p = navigation.path(n, 0, 399) { sum += f64(len(p.cells)+len(navigation.pull(n, p.cells, 9))) }\n if let p = navigation.free_path(n, 0, 399) { sum += f64(len(p.cells)) }\n if let p = navigation.jump_path(n, 0, 399) { sum += f64(len(p.cells)) }\n let d = navigation.distances(n, [i%400])\n if let x = navigation.next(n, d) { sum += f64(x[0]) }\n}'),
('navigation regions','navigation regions','let g: [u8] = array(400, 1)\nfor i in 0..400 { if i%7==3&&i%20!=5 { g[i] = 0 } }\nlet w = navigation.grid(20, 20, g)','if let n = w {\n let r = regions.regions(n)\n if let p = regions.path(r, 0, 399) { sum += f64(len(p.cells)) }\n}'),
('navigation regions kept','navigation regions','let g: [u8] = array(400, 1)\nfor i in 0..400 { if i%7==3&&i%20!=5 { g[i] = 0 } }\nlet w = navigation.grid(20, 20, g)\nlet all: [regions.Regions] = []\nif let n = w { push(all, regions.regions(n)) }','if let n = w {\n let r = all[0]\n n.cost[i%400] = i%3\n regions.changed(r, i%400)\n sum += f64(regions.refresh(r))\n if let p = regions.path(r, 0, 399) { sum += f64(len(p.cells)) }\n}'),
('navigation agents','navigation agents','let g: [u8] = array(400, 1)\nfor i in 0..400 { if i%7==3&&i%20!=5 { g[i] = 0 } }\nlet w = navigation.grid(20, 20, g)','if let n = w {\n if let p = agents.in_turn(n, [agents.Agent { start: 0, goal: 399 }, agents.Agent { start: 19, goal: 380 }], agents.limits()) { sum += 1.0 }\n if let p = agents.best(n, [agents.Agent { start: 0, goal: 19 }, agents.Agent { start: 19, goal: 0 }], agents.limits()) { sum += 1.0 }\n}'),
('navigation crowd','crowd','let a: [crowd.Agent] = []\nfor i in 0..30 { push(a, crowd.Agent { place: crowd.vec(f64(i%6), f64(i/6)), velocity: crowd.vec(0.1, 0.2), radius: 0.4, speed: 2.0, acceleration: 5.0 }) }','let near = crowd.neighbours(a, 2.0)\nfor k in 0..30 {\n let wish = crowd.spread(a, k, near[k], crowd.vec(1.0, 0.0), 2.0, 1.0)\n let v = crowd.avoid(a, k, near[k], wish, 2.0, 0.02)\n a[k] = crowd.moved(a[k], v, 0.0001)\n sum += v.x*0.0\n}'),
('navigation sphere_route','sphere sphere_route flock','let s = sphere.sphere(12)','if let p = s {\n if let w = sphere.path(p, 3, 700, 1000000) {\n  let r = sphere_route.route(p, w, 100.0)\n  let q = sphere_route.at(r, 50.0)\n  sum += 1.0\n }\n}'),
('navigation volume','volume','let s = volume.space(32, 32, 32, false)','if let v = s {\n if let p = volume.path(v, volume.cell(1, 1, 1), volume.cell(20, 14, 9), 10000) { sum += f64(len(p.cells)) }\n}'),
('zstd','zstd','let t = join(map(range(0, 40), i => "frame of a game "), "")','let z = zstd.encode(t, i%5+1)\nmatch zstd.decode(z, 100000) {\n ok(x) => { sum += f64(len(x)) }\n err(e) => { sum += 0.5 }\n}'),
]
HEAP='''
struct Heap {
	left, side: int
}

fn over(s: Heap) -> long? {
	if s.left>0 { return none }
	return s.side==0 ? -gametree.WIN : gametree.WIN
}

fn rules() -> gametree.Rules[Heap, int] {
	return gametree.Rules { moves: s => range(1, min(s.left, 3)+1), play: (s, m) => Heap { left: s.left-m, side: 1-s.side }, side: s => s.side, over: over, value: s => 0 }
}
'''
def one(t):
    name,uses,pre,body=t; fl,pk=sys.argv[1:3]; d=tempfile.mkdtemp()
    for f in os.listdir(f'{pk}/{name.split("/")[0].split()[0]}'):
        if f.endswith('.fdg'): shutil.copy(f'{pk}/{name.split("/")[0].split()[0]}/{f}',d)
    I=lambda s,k:''.join('\t'*k+l+'\n' for l in s.split('\n')) if s else ''
    open(d+'/zz_main.fdg','w').write(''.join(f'use {u}\n' for u in uses.split())+(HEAP if name.startswith('gametree') else '')+'\nfn main() {\n\tvar sum = 0.0\n'+I(pre,1)+'\tfor i in 0..int(args()[0]) {\n'+I(body,2)+'\t}\n\tprint(sum)\n}\n')
    if os.environ.get('MODE')!='run':
        p=subprocess.run([fl,'build','--release',d+'/zz_main.fdg','-o',d+'/x'],capture_output=True,text=True)
        if p.returncode: return name,'does not build '+p.stdout[:900]
    R=[]
    for n in(400,20000):
        cmd=[fl,'run',d+'/zz_main.fdg',str(n)] if os.environ.get('MODE')=='run' else [d+'/x',str(n)]
        p=subprocess.run([PEAK,*cmd],capture_output=True,text=True,env={**os.environ,'PEAK':d+'/p'})
        if p.returncode: return name,'fails '+p.stdout[:500]
        R.append(int(open(d+'/p').read())); out=p.stdout.strip()
    shutil.rmtree(d); return name,R[0],R[1],round((R[1]-R[0])*1024/19600),out
PEAK=tempfile.mkdtemp()+'/peak'; subprocess.run(['cc','-O1',here+'/../peak.c','-o',PEAK],check=True)
L=[t for t in T if not sys.argv[3:] or any(a in t[0] for a in sys.argv[3:])]
with cf.ThreadPoolExecutor(4) as e:
    for r in e.map(one,L):
        if len(r)==2: print(*r)
        elif os.environ.get('SHOW') or r[3]>9: print(f'{r[0]:28}{r[1]:8} KB{r[2]:9} KB{r[3]:8} bytes a round','GROWS' if r[3]>9 else '',r[4])
print(len(L),'calls')
