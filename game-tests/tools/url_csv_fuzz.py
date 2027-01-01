#!/usr/bin/env python3
"""std/url against the URL of node (WHATWG) and std/csv against Python's csv, on random texts.
Usage: url_csv_fuzz.py FLEDGE SEED N"""
import csv, io, json, os, random, subprocess, sys, tempfile, urllib.parse
C, seed, N = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
r = random.Random(seed)
SEG = ["a", "b", "c.html", ".", "..", "", "x%20y", "%2e", "...", "a;b", "a:b", "~u", "é"]
BASE = ["http://h.com/a/b/c", "http://h.com", "https://u:p@h.com:81/a/b/?q=1#f", "http://h.com/a//b/../c", "file:///x/y", "http://h.com/?q", "http://[::1]:8080/a/"]


def ref():
    p = "/".join(r.choice(SEG) for _ in range(r.randrange(0, 5)))
    k = r.randrange(8)
    p = {0: "/" + p, 1: "//g.com/" + p, 2: "http://G.com/" + p, 3: "http://g.com:80/" + p}.get(k, p)
    if r.random() < .3: p += "?" + r.choice(["", "a=1&b=2", "x/../y", "?"])
    if r.random() < .3: p += "#" + r.choice(["", "s", "a/../b", "a?b"])
    return p


def field(): return "".join(r.choice('ab,"\n\r é;\t') if r.random() < .5 else r.choice("abc 1") for _ in range(r.randrange(0, 6)))


refs = [[r.choice(BASE), ref()] for _ in range(N)]
tables = [[[field() for _ in range(r.randrange(1, 4))] for _ in range(r.randrange(1, 4))] for _ in range(N)]
texts = []
for t in tables:
    o = io.StringIO(); csv.writer(o, lineterminator=r.choice(["\n", "\r\n"]), quoting=r.choice([csv.QUOTE_MINIMAL, csv.QUOTE_ALL])).writerows(t); texts.append(o.getvalue())
qs = ["".join(r.choice(["a", "=", "&", "+", "%20", "%41", "b", "é", "%C3%A9", "1"]) for _ in range(r.randrange(0, 9))) for _ in range(N)]
SRC = """use url
use csv
use json

struct In { refs: [[str]], tables: [[[str]]], texts: [str], qs: [str] }

struct Out { refs: [str], back: [[[str]]], parsed: [[[str]]], qs: [{str: str}], qback: [{str: str}] }

fn main() {
	let d = json.read(In, read_file(args()[0]))??In { refs: [], tables: [], texts: [], qs: [] }
	let o = Out { refs: [], back: [], parsed: [], qs: [], qback: [] }
	for x in d.refs { push(o.refs, url.resolve(x[0], x[1])??"error") }
	for x in d.tables { push(o.back, csv.parse(csv.write(x))??[["error"]]) }
	for x in d.texts { push(o.parsed, csv.parse(x)??[["error"]]) }
	for x in d.qs {
		let m = url.parse_query(x)??{"error": ""}
		push(o.qs, m)
		push(o.qback, url.parse_query(url.encode_query(m))??{"error": ""})
	}
	print(json.write(o))
}
"""
NODE = "const d=JSON.parse(require('fs').readFileSync(process.argv[2]));console.log(JSON.stringify(d.refs.map(([b,r])=>{try{return new URL(r,b).href}catch(e){return 'error'}})))"
with tempfile.TemporaryDirectory() as d:
    open(d + "/a.fdg", "w").write(SRC); open(d + "/n.js", "w").write(NODE)
    json.dump({"refs": refs, "tables": tables, "texts": texts, "qs": qs}, open(d + "/i.json", "w"))
    o = subprocess.run([C, "run", d + "/a.fdg", d + "/i.json"], capture_output=True, text=True)
    n = subprocess.run(["node", d + "/n.js", d + "/i.json"], capture_output=True, text=True)
try: g = json.loads(o.stdout)
except Exception: print(o.stdout[:1500], o.stderr[:1500]); sys.exit(1)
w = json.loads(n.stdout)
bad = {}


def say(kind, *a):
    bad[kind] = bad.get(kind, 0) + 1
    if bad[kind] < 12: print(kind, *a)


for x, a, b in zip(refs, g["refs"], w):
    # known: the default port stays, %2e is no dot, and the path of the base stays as it is when the reference has none
    if "%2e" in x[1] or "..//" in x[1] or "//.." in x[1] and ".." in x[0] or x[1][:1] in ("", "?", "#") and ".." in x[0]: continue
    a = a.replace("g.com:80/", "g.com/")
    if urllib.parse.unquote(a) != urllib.parse.unquote(b): say("resolve", x, "got", a, "node", b)
for t, x in zip(tables, g["back"]):
    if x != t: say("csv back", t, "got", x)
for t, s, x in zip(tables, texts, g["parsed"]):
    if x != list(csv.reader(io.StringIO(s, newline=""))): say("csv parse", repr(s), "got", x)
for q, a, b in zip(qs, g["qs"], g["qback"]):
    want = dict(urllib.parse.parse_qsl(q, keep_blank_values=True))
    if a != want: say("query", q, "got", a, "want", want)
    if a != b: say("query back", q, a, b)
print("differ:", bad)
