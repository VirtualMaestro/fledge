#!/usr/bin/env python3
"""std/time against Python's datetime and zoneinfo: dates of the years 1 to 9999, in UTC and in zones with odd rules.
Usage: time_fuzz.py FLEDGE SEED N"""
import datetime as D, json, os, random, subprocess, sys, tempfile, zoneinfo
C, seed, N = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
ZONES = ["UTC", "Europe/Berlin", "America/New_York", "Australia/Lord_Howe", "Asia/Kathmandu", "America/St_Johns", "Pacific/Apia", "Africa/Casablanca", "Asia/Tehran", "Europe/Dublin"]
F = "%Y-%m-%d %H:%M:%S"
E = D.datetime(1970, 1, 1, tzinfo=D.timezone.utc)
SRC = """use time
use json

fn floor(t: long) -> long {
	let r = t%1000
	return r<0 ? t-r-1000 : t-r
}

fn main() {
	let all = json.read([long], read_file(args()[0]))??[]
	for t in all {
		let u = time.utc(t)
		let l = time.local(t)
		let back = time.make(u.year, u.month, u.day, u.hour, u.minute, u.second)
		let s = time.format(t, "%Y-%m-%d %H:%M:%S")
		let p = time.parse(s, "%Y-%m-%d %H:%M:%S")??-1
		let z = time.parse(time.format_local(t, "%Y-%m-%d %H:%M:%S %z"), "%Y-%m-%d %H:%M:%S %z")??-1
		print($"{s}|{time.format_local(t, "%Y-%m-%d %H:%M:%S %z")}|{u.year} {u.month} {u.day} {u.hour} {u.minute} {u.second}|{back==floor(t)} {p==floor(t)} {z==floor(t)}|{time.format(t, "%j %a %b %f")}|{l.hour}")
	}
}
"""
def zone_text(d):
    m = int(d.utcoffset().total_seconds() / 60) if d.utcoffset().total_seconds() >= 0 else -int(-d.utcoffset().total_seconds() / 60)
    return ('-' if m < 0 else '+') + '%02d%02d' % divmod(abs(m), 60)


r = random.Random(seed)
bad = 0
for zone in ZONES:
    z = zoneinfo.ZoneInfo(zone)
    ts = [r.randrange(-62130000000, 253400000000) for _ in range(N)] + [r.randrange(0, 4102444800) for _ in range(N)]
    # around the changes of the clock
    t = 0
    while t < 2145916800:
        a, b = [E + D.timedelta(seconds=x) for x in (t, t + 86400 * 7)]
        if a.astimezone(z).utcoffset() != b.astimezone(z).utcoffset():
            lo, hi = t, t + 86400 * 7
            o = a.astimezone(z).utcoffset()
            while hi - lo > 1:
                m = (lo + hi) // 2
                if (E + D.timedelta(seconds=m)).astimezone(z).utcoffset() == o: lo = m
                else: hi = m
            ts += [hi - 3601, hi - 1, hi, hi + 1, hi + 1799, hi + 3599, hi + 3600]
        t += 86400 * 7
    ts = [t * 1000 + r.choice([0, 0, 1, 999, r.randrange(1000)]) for t in ts]
    with tempfile.TemporaryDirectory() as d:
        open(d + "/a.fdg", "w").write(SRC); json.dump(ts, open(d + "/t.json", "w"))
        o = subprocess.run([C, "run", d + "/a.fdg", d + "/t.json"], capture_output=True, text=True, env={**os.environ, "TZ": zone})
    if o.returncode or not o.stdout: print(o.stdout[:800], o.stderr[:800]); break
    k = 0
    for t, l in zip(ts, o.stdout.split("\n")):
        u = E + D.timedelta(seconds=t // 1000); lo = u.astimezone(z)
        w = f"{u.year:04d}-{u:%m-%d %H:%M:%S}|{lo.year:04d}-{lo:%m-%d %H:%M:%S} {zone_text(lo)}|{u.year} {u.month} {u.day} {u.hour} {u.minute} {u.second}|true true {'true' if lo.utcoffset().seconds % 60 == 0 else '?'}|{u:%j %a %b} {t % 1000:03d}000|{lo.hour}"
        if '?' in w: continue  # local mean time with seconds: std/time keeps whole minutes of it
        if l != w:
            bad += 1; k += 1
            if k < 6: print(zone, t, "\n  got ", l, "\n  want", w)
    print(zone, len(ts), k)
print("differ:", bad)
